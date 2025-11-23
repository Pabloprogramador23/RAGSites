# path: rag/pipeline_otimista.py
import os
import sys
import asyncio
import re
from pathlib import Path
import django
from datetime import datetime
from django.utils import timezone
from playwright.async_api import async_playwright, Error as PlaywrightError
from asgiref.sync import sync_to_async
from PIL import Image
import base64
import io

# --- Django Setup ---
project_root = Path(__file__).resolve().parent.parent
sys.path.append(str(project_root))

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'clipping_jornal.settings')
django.setup()
# --- End Django Setup ---

# Now we can import Django models
from app.models import Article
from rag.web2chroma import build_collection_from_articles
from rag.utils import extract_body_text, extract_body_text_with_retries

# --- Configurações ---
BASE_URLS = [
    "https://ootimista.com.br/noticias?category=economy&title=economia&page=1",
    "https://ootimista.com.br/noticias?category=panorama&title=panorama&page=1",
    "https://ootimista.com.br/noticias?category=politic&title=política&page=1"
]
RUN_INTERVAL_HOURS = 2
MAX_PAGES          = 2  # Máximo de páginas por categoria

def parse_iso_date(date_str):
    """Converte uma string de data ISO 8601 para um objeto datetime ciente do fuso horário."""
    if not date_str:
        return None
    try:
        dt = datetime.fromisoformat(date_str)
        if dt.tzinfo is not None and dt.tzinfo.utcoffset(dt) is not None:
            return dt
        return timezone.make_aware(dt)
    except (ValueError, TypeError):
        print(f"[AVISO] Não foi possível converter a data ISO '{date_str}'.")
        return None

async def get_article_links(page, base_url, max_pages=MAX_PAGES):
    """
    Coleta links de artigos em até `max_pages` páginas de uma categoria,
    navegando via parâmetro &page=
    Mantém os parâmetros da URL para que funcionem quando acessados
    """
    links = []
    
    # Extrair categoria da base_url
    import re
    category_match = re.search(r'category=([^&]+)', base_url)
    category = category_match.group(1) if category_match else 'politic'
    
    for i in range(1, max_pages + 1):
        url = base_url if i == 1 else re.sub(r"page=\d+", f"page={i}", base_url)
        try:
            await page.goto(url, wait_until='domcontentloaded', timeout=60000)
            
            try:
                await page.locator("button:has-text('Aceitar')").click(timeout=5000)
                print("Banner de cookies aceito.")
            except PlaywrightError:
                print("Banner de cookies não encontrado, continuando...")

            await page.evaluate("() => document.querySelectorAll('iframe, .ads, .ad, .banner, .modal, .popup').forEach(el => el.remove())")
            
            # Usar raw string para evitar warning de escape sequence
            anchors = await page.query_selector_all('a[href]')
            for a in anchors:
                href = await a.get_attribute('href')
                if not href:
                    continue
                # Normalize relative links to full URLs
                if not href.startswith('http'):
                    href = 'https://ootimista.com.br/' + href.lstrip('/')
                # Filter by domain and path heuristics - only article-like links
                from urllib.parse import urlparse
                parsed = urlparse(href)
                if parsed.netloc not in ('ootimista.com.br', 'www.ootimista.com.br'):
                    continue
                path_parts = [p for p in parsed.path.split('/') if p]
                # Consider article links with at least 2 path components or .html ending
                if len(path_parts) >= 2 or parsed.path.endswith('.html'):
                    # Adicionar parâmetros necessários se não tiver
                    if '?' not in href:
                        href = f"{href}?category={category}&page=1"
                    links.append(href)
        except PlaywrightError as e:
            print(f"[ERRO] Falha ao acessar {url}: {e}")
            continue
    
    return list(dict.fromkeys(links))

async def extract_article(page, url):
    try:
        await page.goto(url, wait_until='domcontentloaded', timeout=60000)
        try:
            await page.locator("button:has-text('Aceitar')").click(timeout=5000)
            print("Banner de cookies aceito na página do artigo.")
        except PlaywrightError:
            print("Banner de cookies não encontrado na página do artigo, continuando...")

        await page.evaluate("() => document.querySelectorAll('iframe, .ads, .ad, .banner, .modal, .popup').forEach(el => el.remove())")
    except PlaywrightError as e:
        print(f"[ERRO] Falha ao abrir a página do artigo {url}: {e}")
        return None

    try:
        title = await page.locator("h1").first.text_content()
    except PlaywrightError:
        title = await page.title()

    title = title.strip() if title else ""

    try:
        pub_date_str = await page.locator("time").first.get_attribute("datetime") or ""
    except PlaywrightError:
        pub_date_str = ""

    author = ""
    try:
        author = await page.locator(".author, .byline").first.text_content()
        author = author.strip()
    except PlaywrightError:
        p_elements = await page.query_selector_all("p")
        for p in p_elements:
            text_content = await p.text_content()
            if text_content and text_content.strip().startswith("Por "):
                author = text_content.strip().replace("Por ", "")
                break

    paragraph_selectors = ["article p", "div.article-body p", "div.content p"]
    container_selectors = ["article", "div.article-body", "div.content"]
    body = await extract_body_text_with_retries(page, paragraph_selectors, container_selectors, fallback_paragraphs=["div.post p", "div.entry p", "p"], fallback_containers=["div.post", "div.entry-content"], wait_for="article")

    try:
        article_element = page.locator("article").first
        bounding_box = await article_element.bounding_box()
        if not bounding_box:
            print(f"[AVISO] Não foi possível obter as dimensões do <article> em {url}. Screenshot completo.")
            screenshot_bytes = await page.screenshot(full_page=True)
        else:
            screenshot_bytes = await page.screenshot(clip=bounding_box)
    except PlaywrightError:
        print(f"[AVISO] Article não encontrado em {url}, usando screenshot completo.")
        screenshot_bytes = await page.screenshot(full_page=True)

    screenshot_base64 = base64.b64encode(screenshot_bytes).decode('utf-8')

    return {
        "url":        url,
        "title":      title,
        "pub_date":   parse_iso_date(pub_date_str),
        "author":     author,
        "body":       body,
        "screenshot": screenshot_base64,
        "fetched_at": timezone.now()
    }

async def run_pipeline():
    """Versão sequencial (original)."""
    existing_urls = set(
        await sync_to_async(list)(Article.objects.values_list('url', flat=True))
    )
    print(f"[{timezone.now().isoformat()}] {len(existing_urls)} URLs já existem no banco.")

    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True)
        page = await browser.new_page()

        all_links = []
        for base in BASE_URLS:
            print(f"[{timezone.now().isoformat()}] Coletando links de {base}")
            all_links.extend(await get_article_links(page, base))
        
        links = list(dict.fromkeys(all_links))
        print(f"[{timezone.now().isoformat()}] Total de links únicos coletados: {len(links)}")
        
        recs = []
        new_count = 0
        for link in links:
            if link in existing_urls:
                continue
            
            print(f"  extraindo → {link}")
            try:
                rec = await extract_article(page, link)
                if rec:
                    recs.append(rec)
                    _, created = await sync_to_async(Article.objects.update_or_create)(
                        url=rec['url'],
                        defaults={
                            'title': rec['title'],
                            'pub_date': rec['pub_date'],
                            'author': rec['author'],
                            'body': rec['body'],
                            'screenshot': rec['screenshot'],
                            'fetched_at': rec['fetched_at'],
                        }
                    )
                    if created:
                        new_count += 1
                        existing_urls.add(link)
            except Exception as e:
                print(f"[ERRO] Falha ao extrair {link}: {e}")

        if new_count == 0:
            print("Nenhum novo artigo encontrado.")
        else:
            print(f"{new_count} novos artigos salvos no banco.")

        await browser.close()
    total_articles = await Article.objects.acount()
    print(f"[{timezone.now().isoformat()}] Total de artigos no banco: {total_articles}")

    try:
        if recs:
            collection_name = f"otimista_{timezone.now().date().strftime('%Y%m%d')}"
            print(f"Criando coleção Chroma: {collection_name} com {len(recs)} artigos")
            result = build_collection_from_articles(recs, collection_name, reset_collection=True)
            print(f"Resultado da build collection: {result.get('chunks_saved', 0)} chunks salvos")
            # Analysis generation has been removed from the scraping flow; only build collections here.
        else:
            print("Nenhum rec para criar coleção Chroma.")
    except Exception as e:
        print(f"[ERRO] Falha ao criar coleção Chroma: {e}")

def run_pipeline_parallel(batch_size=5, schema_name='public'):
    """
    Versão paralela usando Celery para extrair múltiplos artigos simultaneamente.
    
    Args:
        batch_size: Número de artigos a processar ao mesmo tempo (padrão: 5)
        schema_name: Schema do tenant (padrão: 'public')
    """
    import asyncio
    from app.tasks.parallel_scraping import extract_articles_parallel
    
    print(f"[{timezone.now().isoformat()}] 🚀 Iniciando pipeline PARALELA do Otimista (batch_size={batch_size})")
    
    # Fase 1: Coletar links (sequencial, rápido)
    async def collect_links():
        async with async_playwright() as p:
            browser = await p.chromium.launch(headless=True)
            page = await browser.new_page()
            
            all_links = []
            for base in BASE_URLS:
                print(f"[{timezone.now().isoformat()}] Coletando links de {base}")
                all_links.extend(await get_article_links(page, base))
            
            await browser.close()
            return list(dict.fromkeys(all_links))
    
    links = asyncio.run(collect_links())
    print(f"[{timezone.now().isoformat()}] Total de links coletados: {len(links)}")
    
    # Filtrar apenas URLs novas
    existing_urls = set(Article.objects.values_list('url', flat=True))
    new_links = [link for link in links if link not in existing_urls]
    print(f"[{timezone.now().isoformat()}] URLs novas para extrair: {len(new_links)}")
    
    if not new_links:
        print("Nenhum novo artigo para processar.")
        return
    
    # Fase 2: Extrair artigos em paralelo (usando Celery)
    result = extract_articles_parallel.delay(
        urls=new_links,
        pipeline_name='otimista',
        schema_name=schema_name,
        batch_size=batch_size
    ).get()
    
    # Verificar se houve erro na extração paralela
    if not result.get('total_urls'):
        print(f"\n[{timezone.now().isoformat()}] ❌ Erro na pipeline paralela:")
        print(f"  ✗ Erro: {result.get('error', 'Erro desconhecido')}")
        return
    
    print(f"\n[{timezone.now().isoformat()}] ✅ Pipeline paralela concluída:")
    print(f"  ✓ Total processado: {result['total_urls']}")
    print(f"  ✓ Sucesso: {result['successful']}")
    print(f"  ✓ Falhas: {result['failed']}")
    print(f"  ✓ Novos: {result['created']}")
    print(f"  ✓ Atualizados: {result['updated']}")
    
    # Fase 3: Criar coleção Chroma
    if result.get('created', 0) > 0:
        try:
            # Buscar artigos recém-criados
            from datetime import timedelta
            recent_articles = Article.objects.filter(
                fetched_at__gte=timezone.now() - timedelta(minutes=10)
            ).values('url', 'title', 'pub_date', 'author', 'body', 'screenshot', 'fetched_at')
            
            recs = list(recent_articles)
            
            if recs:
                collection_name = f"otimista_{timezone.now().date().strftime('%Y%m%d')}"
                print(f"Criando coleção Chroma: {collection_name} com {len(recs)} artigos")
                chroma_result = build_collection_from_articles(recs, collection_name, reset_collection=True)
                print(f"Resultado: {chroma_result.get('chunks_saved', 0)} chunks salvos")
        except Exception as e:
            print(f"[ERRO] Falha ao criar coleção Chroma: {e}")

class PipelineOtimista:
    """Pipeline for scraping O Otimista."""
    
    def __init__(self, parallel=False, batch_size=5):
        """
        Args:
            parallel: Se True, usa Celery para processar artigos em paralelo
            batch_size: Número de artigos simultâneos (apenas se parallel=True)
        """
        self.parallel = parallel
        self.batch_size = batch_size
    
    def run(self, schema_name='public'):
        """Run the scraping pipeline."""
        if self.parallel:
            print("🚀 Rodando em modo PARALELO")
            run_pipeline_parallel(batch_size=self.batch_size, schema_name=schema_name)
        else:
            print("📝 Rodando em modo SEQUENCIAL")
            asyncio.run(run_pipeline())

if __name__ == "__main__":
    import sys
    
    # Permitir rodar com --parallel via linha de comando
    parallel = '--parallel' in sys.argv
    batch_size = 5
    
    # Verificar se passou batch_size personalizado
    for arg in sys.argv:
        if arg.startswith('--batch='):
            batch_size = int(arg.split('=')[1])
    
    pipeline = PipelineOtimista(parallel=parallel, batch_size=batch_size)
    pipeline.run()
