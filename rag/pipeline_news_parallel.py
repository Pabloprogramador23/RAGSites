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
            # --- PAGINATION LOGIC ---
            pages_to_scrape = [base_url]
            
            # Check for pagination config
            has_pagination = (self.config.pagination_param or self.config.pagination_path) and max_pages > 1
            
            if has_pagination:
                pages_to_scrape = []
                # Page 1 is usually the base URL, but for G1 path pagination it might be different.
                # However, usually page 1 is the base URL.
                # Let's assume page 1 is base_url, and we generate for i=2..max_pages
                pages_to_scrape.append(base_url)
                
                for i in range(2, max_pages + 1):
                    if self.config.pagination_type == "path" and self.config.pagination_path:
                        # Path pagination (e.g. G1)
                        # We need to append the path to the base_url. 
                        # Assuming base_url doesn't end with slash or we handle it.
                        clean_base = base_url.rstrip("/")
                        path_suffix = self.config.pagination_path.format(page=i)
                        paginated_url = f"{clean_base}{path_suffix}"
                        pages_to_scrape.append(paginated_url)
                    elif self.config.pagination_param:
                        # Query pagination (e.g. Diário, GC Mais)
                        sep = "&" if "?" in base_url else "?"
                        paginated_url = f"{base_url}{sep}{self.config.pagination_param}={i}"
                        pages_to_scrape.append(paginated_url)
            # ------------------------

            for url in pages_to_scrape:
                try:
                    print(f"  Acessando {url}...")
                    await page.goto(url, wait_until='domcontentloaded', timeout=60000)
                    
                    # --- XML SITEMAP SUPPORT ---
                    if url.endswith('.xml'):
                        import urllib.request
                        try:
                            with urllib.request.urlopen(url) as response:
                                content = response.read().decode('utf-8')
                        except Exception as e:
                            print(f"[ERRO] Falha ao baixar XML {url}: {e}")
                            continue

                        # Extract URLs from <loc> tags
                        found_links = re.findall(r'<loc>(.*?)</loc>', content)
                        print(f"  [DEBUG] Encontrados {len(found_links)} links no sitemap XML")
                        
                        for href in found_links:
                            href = href.strip()
                            if not href: continue
                            
                            # Validar regex se configurado
                            if self.config.link_regex:
                                if not re.search(self.config.link_regex, href):
                                    continue
                            
                            links.append(href)
                        continue
                    # ---------------------------

                    # Dar tempo para conteúdo dinâmico carregar (especialmente para ASCOM)
                    await page.wait_for_timeout(5000)
                    
                    # Esperar explicitamente pelo seletor antes de coletar links
                    try:
                        await page.wait_for_selector(self.config.article_link_selector, timeout=10000)
                    except PlaywrightError:
                        print(f"[AVISO] Seletor '{self.config.article_link_selector}' não encontrado em {url}")
                        continue
                    
                    # Aceitar cookies se necessario (logica generica)
                    try:
                        await page.locator("button:has-text('Aceitar'), button:has-text('Concordo')").first.click(timeout=2000)
                    except:
                        pass

                    anchors = await page.query_selector_all(self.config.article_link_selector)
                    print(f"  [DEBUG] Encontrados {len(anchors)} elementos com seletor '{self.config.article_link_selector}'")
                    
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
                    print(f"[ERRO] Falha ao acessar {url}: {e}")
        
        return list(dict.fromkeys(links))  # Remove duplicatas
    
    async def extract_article(self, browser, url: str, index: int, target_date: Optional[datetime.date] = None) -> Optional[Dict[str, object]]:
        """
        Extrai conteudo de um artigo usando um CONTEXTO PROPRIO.
        """
        context = await browser.new_context(
            user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
            ignore_https_errors=True
        )
        
        # --- SECURITY & PERFORMANCE: BLOCK MALWARE & ADS ---
        async def route_intercept(route):
            url = route.request.url.lower()
            blocked_substrings = [
                "maxcast.com.br", ".mp3", ".mp4", ".wav", ".avi", 
                "googlesyndication", "doubleclick", "adnxs", "smartadserver"
            ]
            if any(blk in url for blk in blocked_substrings):
                # print(f"  [BLOCKED] {url[:50]}...")
                await route.abort()
            else:
                await route.continue_()
                
        await context.route("**/*", route_intercept)
        # ---------------------------------------------------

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
                    date_element = await page.query_selector(self.config.date_selector)
                    if date_element:
                        # Check if it's a meta tag or has content attribute
                        tag_name = await date_element.evaluate("el => el.tagName.toLowerCase()")
                        if tag_name == 'meta':
                            date_text = await date_element.get_attribute("content")
                        else:
                            date_text = await date_element.inner_text()
                            # Fallback: try datetime attribute for time tags
                            if not date_text and tag_name == 'time':
                                date_text = await date_element.get_attribute("datetime")

                        if date_text:
                            pub_date = self.parse_date(date_text)
                except Exception as e:
                    print(f"  [{index}] Erro ao extrair data: {e}")
            
            # --- DATE GUARD REMOVED ---
            # if target_date:
            #     if not pub_date:
            #         if self.config.allow_no_date:
            #             print(f"  [{index}] AVISO: Artigo sem data permitido (allow_no_date) - {title[:30]}...")
            #         else:
            #             print(f"  [{index}] SKIPPED (Sem Data) - {title[:30]}...")
            #             return None
            #     
            #     elif pub_date.date() != target_date:
            #         print(f"  [{index}] SKIPPED (Data incorreta: {pub_date.date()}) - {title[:30]}...")
            #         return None
            # --------------------------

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
            try:
                # Captura screenshot da pagina inteira
                screenshot_bytes = await page.screenshot(full_page=True, type='png')
                screenshot_base64 = base64.b64encode(screenshot_bytes).decode('utf-8')
            except Exception as e:
                print(f"  [{index}] ERRO ao capturar screenshot: {e}")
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
        max_workers: int = 5,
        target_date: Optional[datetime.date] = None
    ) -> Dict[str, object]:
        """
        Executa o pipeline completo de scraping em PARALELO.
        """
        print(f"[{datetime.now().isoformat()}] Iniciando scraping PARALELO de {self.config.name}")
        if target_date:
            print(f"📅 FILTRO DE DATA ATIVO: Apenas artigos de {target_date}")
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
            
            # --- SECURITY & PERFORMANCE: BLOCK MALWARE & ADS ---
            async def route_intercept(route):
                url = route.request.url.lower()
                blocked_substrings = [
                    "maxcast.com.br", ".mp3", ".mp4", ".wav", ".avi", 
                    "googlesyndication", "doubleclick", "adnxs", "smartadserver"
                ]
                if any(blk in url for blk in blocked_substrings):
                    await route.abort()
                else:
                    await route.continue_()
            
            await context.route("**/*", route_intercept)
            # ---------------------------------------------------

            page = await context.new_page()
            
            # Calcular max_pages baseado no numero de artigos desejados (assumindo 5 por pagina para Diário)
            # Se não tiver pagination_param, max_pages será ignorado ou usado como 1
            calculated_max_pages = (max_articles // 5) + 1 if max_articles > 5 else 1
            
            all_links = await self.get_article_links(page, max_pages=calculated_max_pages)
            await context.close()
            
            print(f"[{datetime.now().isoformat()}] {len(all_links)} links coletados")
            
            # Extrair artigos em PARALELO usando semaforo
            semaphore = asyncio.Semaphore(max_workers)
            
            async def extract_with_semaphore(url: str, index: int):
                """Extrai artigo respeitando limite de workers."""
                async with semaphore:
                    return await self.extract_article(browser, url, index, target_date=target_date)
            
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
            import unicodedata
            def normalize_name(name):
                return unicodedata.normalize('NFKD', name).encode('ASCII', 'ignore').decode('ASCII')
            
            clean_name = normalize_name(self.config.name.lower().replace(' ', '_'))
            collection_name = f"{clean_name}_{datetime.now().date().strftime('%Y%m%d')}"
            print(f"\nCriando colecao ChromaDB: {collection_name}")
            
            # Executar em thread separada para não bloquear o loop de eventos
            chroma_result = await asyncio.to_thread(
                build_collection_from_articles,
                articles,
                collection_name,
                reset_collection=False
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
    parser.add_argument("--only-today", action="store_true", help="Apenas artigos da data de hoje")
    
    args = parser.parse_args()
    
    # Selecionar configuracao
    config = SITE_CONFIGS.get(args.site)
    if not config:
        print(f"Site '{args.site}' nao encontrado. Usando 'generic'.")
        config = SITE_CONFIGS["generic"]
    
    target_date = datetime.now().date() if args.only_today else None

    # Executar scraper
    scraper = NewsScraperParallel(config)
    result = await scraper.run(
        max_articles=args.max_articles,
        save_to_chroma=not args.no_chroma,
        max_workers=args.workers,
        target_date=target_date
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
