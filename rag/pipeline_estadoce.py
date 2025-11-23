# path: rag/pipeline_estadoce.py
import os
import sys
import asyncio
from pathlib import Path
import django
from datetime import datetime
import locale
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
    "https://oestadoce.com.br/category/politica/",
    "https://oestadoce.com.br/category/economia/",
    "https://oestadoce.com.br/category/esportes/"
]
RUN_INTERVAL_HOURS = 2
MAX_PAGES          = 2  # lê no máximo 1 página por categoria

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
    """
    Coleta links de artigos em até `max_pages` páginas de uma categoria,
    navegando via URL /page/2/, /page/3/… e filtrando URLs com '/ultimas/'.
    """
    links = []
    for i in range(1, max_pages + 1):
        url = base_url if i == 1 else f"{base_url}page/{i}/"
        try:
            await page.goto(url, wait_until='domcontentloaded')
            await page.evaluate("() => document.querySelectorAll('iframe, .ads, .ad, .banner, .modal, .popup').forEach(el => el.remove())")
            
            anchors = await page.query_selector_all("a[href*='/ultimas/']")
            for a in anchors:
                href = await a.get_attribute("href")
                if href and "/ultimas/" in href and not href.rstrip("/").endswith("ultimas"):
                    links.append(href)
        except PlaywrightError as e:
            print(f"[ERRO] Falha ao acessar {url}: {e}")
            continue
    return list(dict.fromkeys(links))

async def extract_article(page, url):
    """
    - Abre o artigo, extrai dados, faz screenshot em Base64 e retorna um dict.
    """
    try:
        await page.goto(url, wait_until='domcontentloaded')
        await page.evaluate("() => document.querySelectorAll('iframe, .ads, .ad, .banner, .modal, .popup').forEach(el => el.remove())")
    except PlaywrightError as e:
        print(f"[ERRO] Falha ao abrir a página do artigo {url}: {e}")
        return None

    try:
        title_el = page.locator("h1").first
        title = await title_el.text_content()
    except PlaywrightError:
        try:
            title_el = page.locator("h2").first
            title = await title_el.text_content()
        except PlaywrightError:
            print(f"[AVISO] Não foi encontrado <h1> ou <h2> em {url}. Pulando...")
            return None
    
    title = title.strip() if title else ""

    try:
        time_el = page.locator("time").first
        pub_date_str = await time_el.text_content()
    except PlaywrightError:
        pub_date_str = ""
        
    pub_date_str = pub_date_str.strip() if pub_date_str else ""

    author = ""
    p_elements = await page.query_selector_all("p")
    for p in p_elements:
        txt = await p.text_content()
        txt = txt.strip() if txt else ""
        if txt.startswith("Por "):
            author = txt.replace("Por ", "")
            break

    paragraph_selectors = ["article p", "div.entry-content p", "div.article-body p"]
    container_selectors = ["article", "div.entry-content", "div.article-body"]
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
        print(f"[AVISO] Não foi encontrado <article> em {url}. Screenshot completo.")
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
    """Orquestra todo o scraping e salvamento incremental usando Django ORM."""
    
    existing_urls = set(
        await sync_to_async(list)(Article.objects.values_list('url', flat=True))
    )
    print(f"[{timezone.now().isoformat()}] {len(existing_urls)} URLs já existem no banco de dados.")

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
            rec = await extract_article(page, link)
            if not rec:
                continue
            recs.append(rec)
            # Save to DB incrementally like other pipelines (if present)
            try:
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
                print(f"[ERRO] Falha ao salvar artigo no DB: {e}")

        if new_count == 0:
            print(f"[{timezone.now().isoformat()}] Nenhum novo artigo encontrado.")
        else:
            print(f"[{timezone.now().isoformat()}] {new_count} novos artigos foram salvos no banco de dados.")

        await browser.close()
    
    total_articles = await Article.objects.acount()
    print(f"[{timezone.now().isoformat()}] Total de artigos no banco: {total_articles}")

    try:
        if recs:
            collection_name = f"oestadoce_{timezone.now().date().strftime('%Y%m%d')}"
            print(f"Criando coleção Chroma: {collection_name} com {len(recs)} artigos")
            result = build_collection_from_articles(recs, collection_name, reset_collection=True)
            print(f"Resultado da build collection: {result.get('chunks_saved', 0)} chunks salvos")
            # Only build the collection here; analysis is done separately.
        else:
            print("Nenhum rec para criar coleção Chroma.")
    except Exception as e:
        print(f"[ERRO] Falha ao criar coleção Chroma: {e}")


class PipelineEstadoCe:
    """Pipeline for scraping O Estado CE."""
    def run(self):
        """Run the scraping pipeline."""
        asyncio.run(run_pipeline())

def run_pipeline_parallel(batch_size=5, schema_name='public'):
    import asyncio
    from app.tasks.parallel_scraping import extract_articles_parallel
    print(f"[{timezone.now().isoformat()}] 🚀 Iniciando pipeline PARALELA do Estado CE (batch_size={batch_size})")
    async def collect_links():
        async with async_playwright() as p:
            browser = await p.chromium.launch(headless=True)
            page = await browser.new_page()
            all_links = []
            for base in BASE_URLS:
                all_links.extend(await get_article_links(page, base))
            await browser.close()
            return list(dict.fromkeys(all_links))
    links = asyncio.run(collect_links())
    existing_urls = set(Article.objects.values_list('url', flat=True))
    new_links = [link for link in links if link not in existing_urls]
    if not new_links:
        print("Nenhum novo artigo para processar.")
        return
    result = extract_articles_parallel.delay(urls=new_links, pipeline_name='estadoce', schema_name=schema_name, batch_size=batch_size).get()
    print(f"\n✅ Pipeline paralela concluída: {result['successful']} sucesso, {result['created']} novos")
    if result['created'] > 0:
        try:
            from datetime import timedelta
            recent = Article.objects.filter(fetched_at__gte=timezone.now() - timedelta(minutes=10)).values('url', 'title', 'pub_date', 'author', 'body', 'screenshot', 'fetched_at')
            if recent:
                collection_name = f"oestadoce_{timezone.now().date().strftime('%Y%m%d')}"
                build_collection_from_articles(list(recent), collection_name, reset_collection=True)
        except Exception as e:
            print(f"[ERRO] Chroma: {e}")

class PipelineEstadoCE:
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
    PipelineEstadoCE(parallel=parallel, batch_size=batch_size).run()