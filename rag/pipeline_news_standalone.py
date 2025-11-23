# path: rag/pipeline_news_standalone.py
"""
Pipeline standalone para scraping de notícias sem dependências Django.

Uso:
    python rag/pipeline_news_standalone.py --site opovo --max-articles 10
"""
from __future__ import annotations

import asyncio
import base64
import re
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional
from urllib.parse import urljoin, urlparse

from playwright.async_api import async_playwright, Error as PlaywrightError

from rag.web2chroma import build_collection_from_articles
from rag.utils import extract_body_text_with_retries


class NewsScraperConfig:
    """Configuração base para scrapers de notícias."""
    
    def __init__(
        self,
        name: str,
        base_url: str,
        article_link_selector: str,
        title_selector: str = "h1",
        date_selector: str = "time",
        author_selector: str = "",
        paragraph_selectors: List[str] = None,
        container_selectors: List[str] = None,
        max_pages: int = 1,
    ):
        self.name = name
        self.base_url = base_url
        self.article_link_selector = article_link_selector
        self.title_selector = title_selector
        self.date_selector = date_selector
        self.author_selector = author_selector
        self.paragraph_selectors = paragraph_selectors or ["article p", "div.content p"]
        self.container_selectors = container_selectors or ["article", "div.content"]
        self.max_pages = max_pages


class NewsScraper:
    """Scraper genérico de notícias."""
    
    def __init__(self, config: NewsScraperConfig):
        self.config = config
    
    def parse_date(self, date_str: str) -> Optional[datetime]:
        """Converte datas em português para datetime."""
        if not date_str:
            return None
        
        # Mapeamento de meses em português
        meses_pt = {
            'janeiro': 1, 'fevereiro': 2, 'março': 3, 'abril': 4,
            'maio': 5, 'junho': 6, 'julho': 7, 'agosto': 8,
            'setembro': 9, 'outubro': 10, 'novembro': 11, 'dezembro': 12
        }
        
        # Formato: "19:45 | 17/11/2025"
        try:
            match = re.match(r'(\d{2}):(\d{2})\s*\|\s*(\d{2})/(\d{2})/(\d{4})', date_str.strip())
            if match:
                hora, minuto, dia, mes, ano = match.groups()
                return datetime(int(ano), int(mes), int(dia), int(hora), int(minuto))
        except Exception:
            pass
        
        # Formato: "28 de setembro de 2025, 18:30"
        try:
            match = re.match(r'(\d{1,2})\s+de\s+(\w+)\s+de\s+(\d{4}),?\s*(\d{2}:\d{2})?', date_str.lower())
            if match:
                dia, mes_nome, ano, hora_min = match.groups()
                mes = meses_pt.get(mes_nome)
                if mes:
                    hora_min = hora_min or '00:00'
                    hora, minuto = map(int, hora_min.split(':'))
                    return datetime(int(ano), mes, int(dia), hora, minuto)
        except Exception:
            pass
        
        # Formato ISO
        try:
            return datetime.fromisoformat(date_str)
        except Exception:
            pass
        
        return None
    
    async def get_article_links(self, page, max_pages: int = None) -> List[str]:
        """Coleta links de artigos da página principal."""
        max_pages = max_pages or self.config.max_pages
        links = []
        
        try:
            await page.goto(self.config.base_url, wait_until='domcontentloaded')
            anchors = await page.query_selector_all(self.config.article_link_selector)
            
            for a in anchors:
                href = await a.get_attribute("href")
                if not href:
                    continue
                
                # Normalizar URL
                if not href.startswith('http'):
                    href = urljoin(self.config.base_url, href)
                
                links.append(href)
        except PlaywrightError as e:
            print(f"[ERRO] Falha ao acessar {self.config.base_url}: {e}")
        
        return list(dict.fromkeys(links))  # Remove duplicatas
    
    async def extract_article(self, page, url: str) -> Optional[Dict[str, object]]:
        """Extrai conteúdo de um artigo."""
        try:
            await page.goto(url, wait_until='domcontentloaded')
        except PlaywrightError as e:
            print(f"[ERRO] Falha ao abrir {url}: {e}")
            return None
        
        # Título
        try:
            title = await page.locator(self.config.title_selector).first.text_content()
            title = title.strip() if title else ""
        except PlaywrightError:
            title = await page.title()
        
        # Data de publicação
        pub_date = None
        if self.config.date_selector:
            try:
                date_str = await page.locator(self.config.date_selector).first.text_content()
                pub_date = self.parse_date(date_str.strip() if date_str else "")
            except PlaywrightError:
                pass
        
        # Autor
        author = self.config.name  # Default
        if self.config.author_selector:
            try:
                author_text = await page.locator(self.config.author_selector).first.text_content()
                author = author_text.strip() if author_text else self.config.name
            except PlaywrightError:
                pass
        
        # Corpo do texto
        body = await extract_body_text_with_retries(
            page,
            self.config.paragraph_selectors,
            self.config.container_selectors,
            fallback_paragraphs=["div.post p", "div.entry p", "p"],
            fallback_containers=["div.post", "div.entry-content"],
        )
        
        # Screenshot (opcional)
        screenshot_base64 = None
        try:
            screenshot_bytes = await page.screenshot(full_page=True)
            screenshot_base64 = base64.b64encode(screenshot_bytes).decode('utf-8')
        except Exception:
            pass
        
        return {
            "url": url,
            "title": title,
            "pub_date": pub_date,
            "author": author,
            "body": body,
            "screenshot": screenshot_base64,
            "fetched_at": datetime.now()
        }
    
    async def run(self, max_articles: int = 10, save_to_chroma: bool = True) -> Dict[str, object]:
        """Executa o pipeline completo de scraping."""
        print(f"[{datetime.now().isoformat()}] Iniciando scraping de {self.config.name}")
        
        async with async_playwright() as p:
            browser = await p.chromium.launch(headless=True)
            page = await browser.new_page()
            
            # Coletar links
            all_links = await self.get_article_links(page)
            print(f"[{datetime.now().isoformat()}] {len(all_links)} links coletados")
            
            # Extrair artigos
            articles = []
            for i, link in enumerate(all_links[:max_articles]):
                print(f"  [{i+1}/{min(max_articles, len(all_links))}] Extraindo → {link}")
                article = await self.extract_article(page, link)
                if article:
                    articles.append(article)
            
            await browser.close()
        
        print(f"[{datetime.now().isoformat()}] {len(articles)} artigos extraídos")
        
        # Salvar no ChromaDB
        result = {"articles_extracted": len(articles)}
        if save_to_chroma and articles:
            collection_name = f"{self.config.name.lower().replace(' ', '_')}_{datetime.now().date().strftime('%Y%m%d')}"
            print(f"Criando coleção ChromaDB: {collection_name}")
            
            chroma_result = build_collection_from_articles(
                articles,
                collection_name,
                reset_collection=True
            )
            result.update(chroma_result)
            print(f"✅ {chroma_result.get('chunks_saved', 0)} chunks salvos no ChromaDB")
        
        return result


# Configurações pré-definidas para sites conhecidos
SITE_CONFIGS = {
    "opovo": NewsScraperConfig(
        name="O Povo",
        base_url="https://www.opovo.com.br/noticias/",
        article_link_selector="a[href*='/noticias/']",
        title_selector="h1",
        date_selector="time",
        author_selector="div.author a",
        paragraph_selectors=["div.text-container p", "article p"],
        container_selectors=["div.text-container", "article"],
    ),
    "generic": NewsScraperConfig(
        name="Generic News",
        base_url="",
        article_link_selector="a",
        title_selector="h1",
        date_selector="time",
        paragraph_selectors=["article p", "div.content p", "p"],
        container_selectors=["article", "div.content", "main"],
    ),
}


async def main():
    """Função principal para execução via CLI."""
    import argparse
    
    parser = argparse.ArgumentParser(description="Scraper standalone de notícias")
    parser.add_argument("--site", default="opovo", help="Site a fazer scraping (opovo, generic)")
    parser.add_argument("--max-articles", type=int, default=10, help="Número máximo de artigos")
    parser.add_argument("--no-chroma", action="store_true", help="Não salvar no ChromaDB")
    parser.add_argument("--base-url", help="URL base customizada (para site generic)")
    
    args = parser.parse_args()
    
    # Selecionar configuração
    config = SITE_CONFIGS.get(args.site)
    if not config:
        print(f"Site '{args.site}' não encontrado. Usando 'generic'.")
        config = SITE_CONFIGS["generic"]
    
    # Customizar URL se fornecida
    if args.base_url:
        config.base_url = args.base_url
    
    # Executar scraper
    scraper = NewsScraper(config)
    result = await scraper.run(
        max_articles=args.max_articles,
        save_to_chroma=not args.no_chroma
    )
    
    print("\n" + "="*60)
    print("RESULTADO FINAL:")
    print(f"  Artigos extraídos: {result.get('articles_extracted', 0)}")
    if 'chunks_saved' in result:
        print(f"  Chunks salvos: {result['chunks_saved']}")
        print(f"  Coleção: {result['collection_name']}")
    print("="*60)


if __name__ == "__main__":
    asyncio.run(main())
