# path: rag/pipeline_ascom_fortaleza.py
import os
import sys
import asyncio
from pathlib import Path
import django
from datetime import datetime
import locale
import base64
from django.utils import timezone
from playwright.async_api import async_playwright, Error as PlaywrightError
from asgiref.sync import sync_to_async

# --- Django Setup ---
project_root = Path(__file__).resolve().parent.parent
sys.path.append(str(project_root))

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'clipping_jornal.settings')
django.setup()
# --- End Django Setup ---

from app.models import Article
from rag.web2chroma import build_collection_from_articles
from rag.utils import extract_body_text, extract_body_text_with_retries

BASE_URL = "https://ascom.fortaleza.ce.gov.br/noticias"
MAX_PAGES = 2

def parse_date(date_str):
    if not date_str:
        return None
    try:
        locale.setlocale(locale.LC_TIME, 'pt_BR.UTF-8')
        # Formato: "Publicado em 28/09/2025 às 10:00"
        date_part = date_str.replace("Publicado em ", "").strip()
        naive_dt = datetime.strptime(date_part, "%d/%m/%Y às %H:%M")
        return timezone.make_aware(naive_dt)
    except (ValueError, locale.Error) as e:
        print(f"[AVISO] Não foi possível converter a data '{date_str}'. Erro: {e}")
        return None

async def get_article_links(page, base_url, max_pages=MAX_PAGES):
    links = []
    for i in range(1, max_pages + 1):
        url = f"{base_url}?page={i}"
        try:
            await page.goto(url, wait_until='domcontentloaded')
            anchors = await page.query_selector_all("a.card-link")
            for a in anchors:
                href = await a.get_attribute("href")
                if href:
                    full_url = f"https://ascom.fortaleza.ce.gov.br{href}"
                    links.append(full_url)
        except PlaywrightError as e:
            print(f"[ERRO] Falha ao acessar {url}: {e}")
            continue
    return list(dict.fromkeys(links))

async def extract_article(page, url):
    try:
        await page.goto(url, wait_until='domcontentloaded')
    except PlaywrightError as e:
        print(f"[ERRO] Falha ao abrir a página do artigo {url}: {e}")
        return None

    try:
        title = await page.locator("h1.first-title").first.text_content()
    except PlaywrightError:
        title = await page.title()
    title = title.strip() if title else ""

    try:
        pub_date_str = await page.locator("span.date").first.text_content()
    except PlaywrightError:
        pub_date_str = ""
    pub_date_str = pub_date_str.strip() if pub_date_str else ""

    paragraph_selectors = ["div.text p", "div.article-body p", "article p"]
    container_selectors = ["div.text", "div.article-body", "article"]
    body = await extract_body_text_with_retries(page, paragraph_selectors, container_selectors, fallback_paragraphs=["div.post p", "div.entry p", "p"], fallback_containers=["div.post", "div.entry-content"], wait_for="div.text")

    # Capturar screenshot do artigo
    try:
        article_element = page.locator("div.text, article").first
        bounding_box = await article_element.bounding_box()
        if not bounding_box:
            print(f"[AVISO] Não foi possível obter as dimensões do artigo em {url}. Screenshot completo.")
            screenshot_bytes = await page.screenshot(full_page=True)
        else:
            screenshot_bytes = await page.screenshot(clip=bounding_box)
    except PlaywrightError:
        print(f"[AVISO] Elemento não encontrado em {url}, usando screenshot completo.")
        screenshot_bytes = await page.screenshot(full_page=True)
    
    screenshot_base64 = base64.b64encode(screenshot_bytes).decode('utf-8')

    return {
        "url":        url,
        "title":      title,
        "pub_date":   parse_date(pub_date_str),
        "author":     "ASCOM Fortaleza",
        "body":       body,
        "screenshot": screenshot_base64,
        "fetched_at": timezone.now()
    }

async def run_pipeline():
    existing_urls = set(
        await sync_to_async(list)(Article.objects.values_list('url', flat=True))
    )
    print(f"[{timezone.now().isoformat()}] {len(existing_urls)} URLs já existem no banco.")

    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True)
        page = await browser.new_page()

        all_links = await get_article_links(page, BASE_URL)
        
        print(f"[{timezone.now().isoformat()}] Total de links únicos coletados: {len(all_links)}")
        
        recs = []
        new_count = 0
        for link in all_links:
            if link in existing_urls:
                continue
            
            print(f"  extraindo → {link}")
            try:
                rec = await extract_article(page, link)
                if rec:
                    # collect recs for RAG ingestion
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

    # Build a collection from the scraped articles and optionally generate analysis
    try:
        if recs:
            collection_name = f"ascom_fortaleza_{timezone.now().date().strftime('%Y%m%d')}"
            print(f"Criando coleção Chroma: {collection_name} com {len(recs)} artigos")
            result = build_collection_from_articles(recs, collection_name, reset_collection=True)
            print(f"Resultado da build collection: {result.get('chunks_saved', 0)} chunks salvos")
            # Only build the Chroma collection here. Analysis is optional and run separately.
        else:
            print("Nenhum rec para criar coleção Chroma.")
    except Exception as e:
        print(f"[ERRO] Falha ao criar coleção Chroma: {e}")

def run_pipeline_parallel(batch_size=5, schema_name='public'):
    import asyncio
    from app.tasks.parallel_scraping import extract_articles_parallel
    print(f"🚀 Pipeline PARALELA ASCOM (batch={batch_size})")
    async def collect_links():
        async with async_playwright() as p:
            browser = await p.chromium.launch(headless=True)
            page = await browser.new_page()
            links = await get_article_links(page, BASE_URL)
            await browser.close()
            return links
    links = asyncio.run(collect_links())
    existing_urls = set(Article.objects.values_list('url', flat=True))
    new_links = [l for l in links if l not in existing_urls]
    if not new_links:
        return
    result = extract_articles_parallel.delay(urls=new_links, pipeline_name='ascom_fortaleza', schema_name=schema_name, batch_size=batch_size).get()
    print(f"✅ {result['successful']} sucesso, {result['created']} novos")
    if result['created'] > 0:
        from datetime import timedelta
        recent = Article.objects.filter(fetched_at__gte=timezone.now() - timedelta(minutes=10)).values('url', 'title', 'pub_date', 'author', 'body', 'screenshot', 'fetched_at')
        if recent:
            build_collection_from_articles(list(recent), f"ascom_fortaleza_{timezone.now().date().strftime('%Y%m%d')}", reset_collection=True)

class PipelineAscomFortaleza:
    def __init__(self, parallel=False, batch_size=5):
        self.parallel = parallel
        self.batch_size = batch_size
    def run(self, schema_name='public'):
        if self.parallel:
            run_pipeline_parallel(batch_size=self.batch_size, schema_name=schema_name)
        else:
            asyncio.run(run_pipeline())

if __name__ == "__main__":
    import sys
    parallel = '--parallel' in sys.argv
    batch_size = 5
    for arg in sys.argv:
        if arg.startswith('--batch='):
            batch_size = int(arg.split('=')[1])
    PipelineAscomFortaleza(parallel=parallel, batch_size=batch_size).run()