# path: rag/pipeline_povo.py
import os
import sys
import asyncio
from pathlib import Path
import django
from datetime import datetime
import base64
from django.utils import timezone
from playwright.async_api import async_playwright, Error as PlaywrightError

# --- Django Setup ---
project_root = Path(__file__).resolve().parent.parent
sys.path.append(str(project_root))

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'clipping_jornal.settings')
django.setup()
# --- End Django Setup ---

from app.models import Article
from rag.web2chroma import build_collection_from_articles
from rag.utils import extract_body_text, extract_body_text_with_retries
from asgiref.sync import sync_to_async

BASE_URL = "https://www.opovo.com.br/noticias/"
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
    
    import re
    
    # Tenta formato: "19:45 | 17/11/2025" (hora | dia/mês/ano)
    try:
        match = re.match(r'(\d{2}):(\d{2})\s*\|\s*(\d{2})/(\d{2})/(\d{4})', date_str.strip())
        if match:
            hora = int(match.group(1))
            minuto = int(match.group(2))
            dia = int(match.group(3))
            mes = int(match.group(4))
            ano = int(match.group(5))
            naive_dt = datetime(ano, mes, dia, hora, minuto)
            return timezone.make_aware(naive_dt)
    except Exception as e:
        print(f"[AVISO] Erro ao parsear formato HH:MM | DD/MM/YYYY '{date_str}': {e}")
    
    # Tenta formato: "28 de setembro de 2025, 18:30"
    try:
        match = re.match(r'(\d{1,2})\s+de\s+(\w+)\s+de\s+(\d{4}),?\s*(\d{2}:\d{2})?', date_str.lower())
        if match:
            dia = int(match.group(1))
            mes_nome = match.group(2)
            ano = int(match.group(3))
            hora_min = match.group(4) or '00:00'
            mes = meses_pt.get(mes_nome)
            if mes:
                hora, minuto = map(int, hora_min.split(':'))
                naive_dt = datetime(ano, mes, dia, hora, minuto)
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
    
    print(f"[ERRO] Falha final na conversão de data: time data '{date_str}' does not match format '%d de %B de %Y, %H:%M'")
    return None

async def get_article_links(page, base_url, max_pages=MAX_PAGES):
    links = []
    try:
        await page.goto(base_url, wait_until='domcontentloaded')
        # Este site lista vários tipos de links; filtramos apenas os que parecem ser artigos
        anchors = await page.query_selector_all("a[href*='/noticias/']")
        import re
        for a in anchors:
            href = await a.get_attribute("href")
            if not href:
                continue
            if not href.startswith("https://www.opovo.com.br/noticias/"):
                continue
            # Keep only if path seems like an article (date pattern or .html ending or multi-segment slug)
            path = href.split('https://www.opovo.com.br')[-1]
            if re.search(r"/\d{4}/\d{2}/\d{2}/", path) or path.endswith('.html') or len([p for p in path.split('/') if p]) >= 4:
                links.append(href)
    except PlaywrightError as e:
        print(f"[ERRO] Falha ao acessar {base_url}: {e}")
    return list(dict.fromkeys(links))

async def extract_article(page, url):
    try:
        await page.goto(url, wait_until='domcontentloaded')
    except PlaywrightError as e:
        print(f"[ERRO] Falha ao abrir a página do artigo {url}: {e}")
        return None

    try:
        title = await page.locator("h1").first.text_content()
    except PlaywrightError:
        title = await page.title()
    title = title.strip() if title else ""

    try:
        pub_date_str = await page.locator("time").first.text_content()
    except PlaywrightError:
        pub_date_str = ""
    pub_date_str = pub_date_str.strip() if pub_date_str else ""

    try:
        author = await page.locator("div.author a").first.text_content()
    except PlaywrightError:
        author = "O Povo"
    author = author.strip() if author else "O Povo"

    paragraph_selectors = ["div.text-container p", "article p", "div.content p"]
    container_selectors = ["div.text-container", "article", "div.content"]
    body = await extract_body_text_with_retries(page, paragraph_selectors, container_selectors, fallback_paragraphs=["div.post p", "div.entry p", "p"], fallback_containers=["div.post", "div.entry-content"], wait_for="div.text-container")

    # Capturar screenshot do artigo
    try:
        article_element = page.locator("div.text-container, article").first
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
    existing_urls = set(await sync_to_async(list)(Article.objects.values_list('url', flat=True)))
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
                    # Use sync update_or_create via sync_to_async to avoid sync DB call from async context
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
            collection_name = f"opovo_{timezone.now().date().strftime('%Y%m%d')}"
            print(f"Criando coleção Chroma: {collection_name} com {len(recs)} artigos")
            result = build_collection_from_articles(recs, collection_name, reset_collection=True)
            print(f"Resultado da build collection: {result.get('chunks_saved', 0)} chunks salvos")
            # Only build the collection here. Analysis is run separately when necessary.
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
    
    print(f"[{timezone.now().isoformat()}] 🚀 Iniciando pipeline PARALELA do O Povo (batch_size={batch_size})")
    
    # Fase 1: Coletar links (sequencial, rápido)
    async def collect_links():
        async with async_playwright() as p:
            browser = await p.chromium.launch(headless=True)
            page = await browser.new_page()
            links = await get_article_links(page, BASE_URL)
            await browser.close()
            return links
    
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
        pipeline_name='povo',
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
            from datetime import timedelta
            recent_articles = Article.objects.filter(
                fetched_at__gte=timezone.now() - timedelta(minutes=10)
            ).values('url', 'title', 'pub_date', 'author', 'body', 'screenshot', 'fetched_at')
            
            recs = list(recent_articles)
            
            if recs:
                collection_name = f"opovo_{timezone.now().date().strftime('%Y%m%d')}"
                print(f"Criando coleção Chroma: {collection_name} com {len(recs)} artigos")
                chroma_result = build_collection_from_articles(recs, collection_name, reset_collection=True)
                print(f"Resultado: {chroma_result.get('chunks_saved', 0)} chunks salvos")
        except Exception as e:
            print(f"[ERRO] Falha ao criar coleção Chroma: {e}")

class PipelinePovo:
    def __init__(self, parallel=False, batch_size=5):
        self.parallel = parallel
        self.batch_size = batch_size
    
    def run(self, schema_name='public'):
        if self.parallel:
            print("🚀 Rodando em modo PARALELO")
            run_pipeline_parallel(batch_size=self.batch_size, schema_name=schema_name)
        else:
            print("📝 Rodando em modo SEQUENCIAL")
            asyncio.run(run_pipeline())

if __name__ == "__main__":
    import sys
    parallel = '--parallel' in sys.argv
    batch_size = 5
    for arg in sys.argv:
        if arg.startswith('--batch='):
            batch_size = int(arg.split('=')[1])
    pipeline = PipelinePovo(parallel=parallel, batch_size=batch_size)
    pipeline.run()
    PipelinePovo().run()