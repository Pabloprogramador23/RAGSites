# path: rag/pipeline_blog_eliomar.py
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

BASE_URL = "https://blogdoeliomar.com/"
MAX_PAGES = 2

def parse_date(date_str):
    """Converte datas em português sem depender de locale do sistema."""
    if not date_str:
        return None
    
    # Mapeamento de meses em português
    meses_pt = {
        'janeiro': 1, 'fevereiro': 2, 'março': 3, 'abril': 4,
        'maio': 5, 'junho': 6, 'julho': 7, 'agosto': 8,
        'setembro': 9, 'outubro': 10, 'novembro': 11, 'dezembro': 12
    }
    
    # Tenta formato: "14 de novembro de 2025"
    try:
        import re
        match = re.match(r'(\d{1,2})\s+de\s+(\w+)\s+de\s+(\d{4})', date_str.lower())
        if match:
            dia = int(match.group(1))
            mes_nome = match.group(2)
            ano = int(match.group(3))
            mes = meses_pt.get(mes_nome)
            if mes:
                naive_dt = datetime(ano, mes, dia)
                return timezone.make_aware(naive_dt)
    except Exception as e:
        print(f"[AVISO] Erro ao parsear data '{date_str}': {e}")
    
    # Tenta formato ISO: 2025-11-15T07:42:56-03:00
    try:
        iso_dt = datetime.fromisoformat(date_str)
        if iso_dt.tzinfo is None:
            return timezone.make_aware(iso_dt)
        return iso_dt
    except Exception:
        pass
    
    print(f"[ERRO] Falha final na conversão de data: time data '{date_str}' does not match format '%d de %B de %Y'")
    return None

async def get_article_links(page, base_url, max_pages=MAX_PAGES):
    links = []
    for i in range(1, max_pages + 1):
        url = f"{base_url}page/{i}/"
        try:
            await page.goto(url, wait_until='domcontentloaded')
            # Try several patterns to find article links on listing pages.
            anchors = []
            anchors += await page.query_selector_all("h2.entry-title a")
            anchors += await page.query_selector_all("article a[href]")
            anchors += await page.query_selector_all(".elementor-post__title a")
            for a in anchors:
                try:
                    href = await a.get_attribute("href")
                except PlaywrightError:
                    href = None
                if not href:
                    continue
                # normalize and filter out category/list pages and anchors
                if href.startswith("#"):
                    continue
                if any(x in href for x in ["/tag/", "/categoria/", "/categoria-", "/feed", "/page/"]):
                    continue
                links.append(href)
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
        title = await page.locator("h1.entry-title, h1.elementor-heading-title").first.text_content()
    except PlaywrightError:
        title = await page.title()
    title = title.strip() if title else ""

    try:
        # Try meta tag first
        pub_date_str = ""
        meta_pub = await page.query_selector('meta[property="article:published_time"]')
        if meta_pub:
            pub_date_str = await meta_pub.get_attribute('content') or ""
        if not pub_date_str:
            pub_date_str = await page.locator("time.entry-date, time.published").first.text_content()
    except PlaywrightError:
        pub_date_str = ""
    pub_date_str = pub_date_str.strip() if pub_date_str else ""

    try:
        # Try a few locations for author name
        author = ""
        meta_author = await page.query_selector('meta[name="twitter:data1"]')
        if meta_author:
            author = await meta_author.get_attribute('content') or ""
        if not author:
            author = await page.locator("span.author a, .author a, .byline a").first.text_content()
    except PlaywrightError:
        author = "Blog do Eliomar"
    author = author.strip() if author else "Blog do Eliomar"
    paragraph_selectors = [
        "div.entry-content p",
        "article p",
        "div.elementor-widget-theme-post-content p",
        "div.elementor-widget-container > p",
    ]
    container_selectors = ["div.entry-content", "article", "div.elementor-widget-container"]
    # Wait for the article container to appear for JS-heavy pages. If result is short try retries.
    body = await extract_body_text_with_retries(page, paragraph_selectors, container_selectors, fallback_paragraphs=["div.post p", "div.entry p", "p"], fallback_containers=["div.post", "div.entry-content"], wait_for="article")

    # Capturar screenshot do artigo
    try:
        article_element = page.locator("article, div.entry-content").first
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
        "author":     author,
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
            collection_name = f"blog_eliomar_{timezone.now().date().strftime('%Y%m%d')}"
            print(f"Criando coleção Chroma: {collection_name} com {len(recs)} artigos")
            result = build_collection_from_articles(recs, collection_name, reset_collection=True)
            print(f"Resultado da build collection: {result.get('chunks_saved', 0)} chunks salvos")
            # We only build the Chroma collection here; analysis is disabled from the scraping
            # pipeline and should be run separately when needed.
        else:
            print("Nenhum rec para criar coleção Chroma.")
    except Exception as e:
        print(f"[ERRO] Falha ao criar coleção Chroma: {e}")

class PipelineBlogEliomar:
    def run(self):
        asyncio.run(run_pipeline())

def run_pipeline_parallel(batch_size=5, schema_name='public'):
    import asyncio
    from app.tasks.parallel_scraping import extract_articles_parallel
    print(f"🚀 Pipeline PARALELA Blog Eliomar (batch={batch_size})")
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
    result = extract_articles_parallel.delay(urls=new_links, pipeline_name='blog_eliomar', schema_name=schema_name, batch_size=batch_size).get()
    
    # Verificar se houve erro na extração paralela
    if not result.get('total_urls'):
        print(f"❌ Erro na pipeline paralela: {result.get('error', 'Erro desconhecido')}")
        return
    
    print(f"✅ {result['successful']} sucesso, {result['created']} novos")
    if result.get('created', 0) > 0:
        from datetime import timedelta
        recent = Article.objects.filter(fetched_at__gte=timezone.now() - timedelta(minutes=10)).values('url', 'title', 'pub_date', 'author', 'body', 'screenshot', 'fetched_at')
        if recent:
            build_collection_from_articles(list(recent), f"blog_eliomar_{timezone.now().date().strftime('%Y%m%d')}", reset_collection=True)

class PipelineBlogEliomar:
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
    PipelineBlogEliomar(parallel=parallel, batch_size=batch_size).run()