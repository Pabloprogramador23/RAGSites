# path: rag/pipeline_news_parallel.py
"""
Pipeline PARALELO para scraping de noticias - MUITO MAIS RAPIDO!

Uso:
    python -m rag.pipeline_news_parallel --site opovo --max-articles 10 --workers 5

Diferenca:
- pipeline_news_standalone.py: SEQUENCIAL (1 artigo por vez)
- pipeline_news_parallel.py: PARALELO (5-10 artigos simultaneos)

Ganho de performance: 5-10x mais rapido!
"""
from __future__ import annotations

import asyncio
import base64
import re
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional, Union
from urllib.parse import urljoin, urlparse

from playwright.async_api import async_playwright, Error as PlaywrightError

from rag.web2chroma import build_collection_from_articles
from rag.utils import extract_body_text_with_retries


from rag.news_config import NewsScraperConfig


class NewsScraperParallel:
    """Scraper PARALELO de noticias - Muito mais rapido!"""
    
    def __init__(self, config: NewsScraperConfig):
        self.config = config
    
    def parse_date(self, date_str: str) -> Optional[datetime]:
        """Converte datas em portugues para datetime."""
        if not date_str:
            return None
        
        # Mapeamento de meses em portugues
        meses_pt = {
            'janeiro': 1, 'fevereiro': 2, 'marco': 3, 'abril': 4,
            'maio': 5, 'junho': 6, 'julho': 7, 'agosto': 8,
            'setembro': 9, 'outubro': 10, 'novembro': 11, 'dezembro': 12,
            'março': 3  # com cedilha
        }
        
        date_str_lower = date_str.lower().strip()

        # Formato: "19:45 | 17/11/2025"
        try:
            match = re.search(r'(\d{2}):(\d{2})\s*\|\s*(\d{2})/(\d{2})/(\d{4})', date_str)
            if match:
                hora, minuto, dia, mes, ano = match.groups()
                return datetime(int(ano), int(mes), int(dia), int(hora), int(minuto))
        except Exception:
            pass

        # Formato: "28/09/2025 às 10:00" (ASCOM)
        try:
            match = re.search(r'(\d{2})/(\d{2})/(\d{4})\s+às\s+(\d{2}):(\d{2})', date_str_lower)
            if match:
                dia, mes, ano, hora, minuto = match.groups()
                return datetime(int(ano), int(mes), int(dia), int(hora), int(minuto))
        except Exception:
            pass
        
        # Formato: "28 de setembro de 2025, 18:30"
        try:
            match = re.search(r'(\d{1,2})\s+de\s+(\w+)\s+de\s+(\d{4})', date_str_lower)
            if match:
                dia = int(match.group(1))
                mes_nome = match.group(2)
                ano = int(match.group(3))
                mes = meses_pt.get(mes_nome)
                if mes:
                    # Tentar achar hora
                    hora, minuto = 0, 0
                    time_match = re.search(r'(\d{2}):(\d{2})', date_str)
                    if time_match:
                        hora, minuto = map(int, time_match.groups())
                    return datetime(ano, mes, dia, hora, minuto)
        except Exception:
            pass
        
        # Formato ISO
        try:
            return datetime.fromisoformat(date_str)
        except Exception:
            pass
        
        return None
    
    async def get_article_links(self, page, max_pages: int = None) -> List[str]:
        """Coleta links de artigos da pagina principal (ou lista de paginas)."""
        max_pages = max_pages or self.config.max_pages
        links = []
        
        urls_to_visit = []
        if isinstance(self.config.base_url, list):
            urls_to_visit = self.config.base_url
        else:
            urls_to_visit = [self.config.base_url]
            
        for base_url in urls_to_visit:
            try:
                print(f"  Acessando {base_url}...")
                await page.goto(base_url, wait_until='domcontentloaded', timeout=60000)
                
                # Dar tempo para conteúdo dinâmico carregar (especialmente para ASCOM)
                await page.wait_for_timeout(5000)
                
                # Esperar explicitamente pelo seletor antes de coletar links
                try:
                    await page.wait_for_selector(self.config.article_link_selector, timeout=10000)
                except PlaywrightError:
                    print(f"[AVISO] Seletor '{self.config.article_link_selector}' não encontrado em {base_url}")
                    continue
                
                # Aceitar cookies se necessario (logica generica)
                try:
                    await page.locator("button:has-text('Aceitar'), button:has-text('Concordo')").first.click(timeout=2000)
                except:
                    pass

                anchors = await page.query_selector_all(self.config.article_link_selector)
                
                for a in anchors:
                    href = await a.get_attribute("href")
                    if not href:
                        continue
                    
                    # Normalizar URL
                    if not href.startswith('http'):
                        href = urljoin(base_url, href)
                    
                    # Validar regex se configurado
                    if self.config.link_regex:
                        if not re.search(self.config.link_regex, href):
                            continue

                    links.append(href)
            except PlaywrightError as e:
                print(f"[ERRO] Falha ao acessar {base_url}: {e}")
        
        return list(dict.fromkeys(links))  # Remove duplicatas
    
    async def extract_article(self, browser, url: str, index: int) -> Optional[Dict[str, object]]:
        """
        Extrai conteudo de um artigo usando um CONTEXTO PROPRIO.
        """
        context = await browser.new_context(
            user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
            ignore_https_errors=True
        )
        page = await context.new_page()
        
        try:
            await page.goto(url, wait_until='domcontentloaded', timeout=45000)
            
            # Remover ads/popups
            try:
                await page.evaluate("() => document.querySelectorAll('iframe, .ads, .ad, .banner, .modal, .popup').forEach(el => el.remove())")
            except:
                pass

        except PlaywrightError as e:
            print(f"  [{index}] ERRO ao abrir {url}: {e}")
            await context.close()
            return None
        
        try:
            # Titulo
            try:
                title = await page.locator(self.config.title_selector).first.text_content()
                title = title.strip() if title else ""
            except PlaywrightError:
                title = await page.title()
            
            # Data de publicacao
            pub_date = None
            if self.config.date_selector:
                try:
                    # Tenta pegar atributo datetime primeiro (comum em <time>)
                    date_str = await page.locator(self.config.date_selector).first.get_attribute("datetime")
                    if not date_str:
                        date_str = await page.locator(self.config.date_selector).first.text_content()
                    
                    pub_date = self.parse_date(date_str.strip() if date_str else "")
                except PlaywrightError:
                    # Tenta meta tags como fallback
                    try:
                        meta_date = await page.locator('meta[property="article:published_time"]').get_attribute("content")
                        if meta_date:
                            pub_date = self.parse_date(meta_date)
                    except:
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
                fallback_containers=["div.post", "div.entry-content", "article"],
            )
            
            # Screenshot (opcional - desabilitado para velocidade)
            screenshot_base64 = None
            
            result = {
                "url": url,
                "title": title,
                "pub_date": pub_date,
                "author": author,
                "body": body,
                "screenshot": screenshot_base64,
                "fetched_at": datetime.now()
            }
            
            print(f"  [{index}] OK - {title[:50]}...")
            
        except Exception as e:
            print(f"  [{index}] ERRO ao extrair {url}: {e}")
            result = None
        finally:
            await context.close()
        
        return result
    
    async def run(
        self,
        max_articles: int = 10,
        save_to_chroma: bool = True,
        max_workers: int = 5
    ) -> Dict[str, object]:
        """
        Executa o pipeline completo de scraping em PARALELO.
        """
        print(f"[{datetime.now().isoformat()}] Iniciando scraping PARALELO de {self.config.name}")
        print(f"Workers: {max_workers} artigos simultaneos")
        
        start_time = datetime.now()
        articles = []
        
        async with async_playwright() as p:
            # Launch com User-Agent e ignore SSL
            browser = await p.chromium.launch(headless=True, args=['--no-sandbox', '--disable-setuid-sandbox'])
            
            # Criar uma pagina temporaria para coletar links
            context = await browser.new_context(
                user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
                ignore_https_errors=True
            )
            page = await context.new_page()
            all_links = await self.get_article_links(page)
            await context.close()
            
            print(f"[{datetime.now().isoformat()}] {len(all_links)} links coletados")
            
            # Extrair artigos em PARALELO usando semaforo
            semaphore = asyncio.Semaphore(max_workers)
            
            async def extract_with_semaphore(url: str, index: int):
                """Extrai artigo respeitando limite de workers."""
                async with semaphore:
                    return await self.extract_article(browser, url, index)
            
            # Criar tasks para todos os artigos
            tasks = [
                extract_with_semaphore(link, i+1)
                for i, link in enumerate(all_links[:max_articles])
            ]
            
            # Executar TODAS as tasks em paralelo
            if tasks:
                print(f"\nExtraindo {len(tasks)} artigos ({max_workers} simultaneos)...")
                results = await asyncio.gather(*tasks, return_exceptions=True)
                # Filtrar resultados validos
                articles = [r for r in results if r and not isinstance(r, Exception)]
            else:
                print("Nenhum link encontrado para extrair.")
            
            await browser.close()
        
        elapsed = (datetime.now() - start_time).total_seconds()
        print(f"\n[{datetime.now().isoformat()}] {len(articles)} artigos extraidos em {elapsed:.1f}s")
        
        # Salvar no ChromaDB
        result = {
            "articles_extracted": len(articles), 
            "elapsed_seconds": elapsed,
            "articles": articles  # Retornando artigos para uso externo
        }
        
        if save_to_chroma and articles:
            collection_name = f"{self.config.name.lower().replace(' ', '_')}_{datetime.now().date().strftime('%Y%m%d')}"
            print(f"\nCriando colecao ChromaDB: {collection_name}")
            
            chroma_result = build_collection_from_articles(
                articles,
                collection_name,
                reset_collection=True
            )
            result.update(chroma_result)
            print(f"OK - {chroma_result.get('chunks_saved', 0)} chunks salvos no ChromaDB")
        
        return result


# Importar configurações de sites do módulo configs
from rag.configs import SITE_CONFIGS


async def main():
    """Funcao principal para execucao via CLI."""
    import argparse
    
    parser = argparse.ArgumentParser(description="Scraper PARALELO de noticias (RAPIDO!)")
    parser.add_argument("--site", default="opovo", help="Site a fazer scraping (opovo, estadoce, otimista, ascom, blog_eliomar, etc)")
    parser.add_argument("--max-articles", type=int, default=10, help="Numero maximo de artigos")
    parser.add_argument("--workers", type=int, default=5, help="Artigos simultaneos (default: 5)")
    parser.add_argument("--no-chroma", action="store_true", help="Nao salvar no ChromaDB")
    
    args = parser.parse_args()
    
    # Selecionar configuracao
    config = SITE_CONFIGS.get(args.site)
    if not config:
        print(f"Site '{args.site}' nao encontrado. Usando 'generic'.")
        config = SITE_CONFIGS["generic"]
    
    # Executar scraper
    scraper = NewsScraperParallel(config)
    result = await scraper.run(
        max_articles=args.max_articles,
        save_to_chroma=not args.no_chroma,
        max_workers=args.workers
    )
    
    print("\n" + "="*60)
    print("RESULTADO FINAL:")
    print(f"  Artigos extraidos: {result.get('articles_extracted', 0)}")
    print(f"  Tempo total: {result.get('elapsed_seconds', 0):.1f}s")
    if 'chunks_saved' in result:
        print(f"  Chunks salvos: {result['chunks_saved']}")
        print(f"  Colecao: {result['collection_name']}")
    print("="*60)


if __name__ == "__main__":
    asyncio.run(main())
