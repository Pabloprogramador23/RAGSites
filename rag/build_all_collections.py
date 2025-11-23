"""
Build a single Chroma collection from multiple web pipelines.

Usage:
    python -m rag.build_all_collections --max-pages 1 --max-articles 5

This script iterates over the pipelines defined in `rag.pipeline.PIPELINE_PATHS`,
collects a limited number of articles per pipeline and merges them into a single
Chroma collection named `web_all_<YYYYMMDD>`.

Note: The script does not persist Article objects to Django DB; it only extracts
the article dicts and builds a combined Chroma collection.
"""
from __future__ import annotations

import argparse
import importlib
import asyncio
from datetime import datetime
from pathlib import Path
import sys

from playwright.async_api import async_playwright

project_root = Path(__file__).resolve().parent.parent
if str(project_root) not in sys.path:
    sys.path.insert(0, str(project_root))

from rag.web2chroma import build_collection_from_articles
from rag.pipeline import PIPELINE_PATHS
# Short-hand aliases to pipeline human names (same as run_scrape_and_rag)
PIPELINE_ALIASES = {
    "ascom": "ASCOM Fortaleza",
    "povo": "O Povo",
    "estadoce": "Estado CE",
    "ibandce": "iBandCE",
    "blog_eliomar": "Blog do Eliomar",
    "opiniaoce": "Opinião CE",
    "otimista": "Otimista",
}


def get_module_for_alias(alias: str):
    dotted = PIPELINE_PATHS.get(alias)
    if not dotted:
        raise ValueError(f"Pipeline {alias} não registrado em PIPELINE_PATHS")
    module_path, _ = dotted.rsplit('.', 1)
    return importlib.import_module(module_path)


async def collect_from_pipeline(module, max_pages: int = 1, max_articles: int = 5):
    get_links = getattr(module, 'get_article_links')
    extract_article = getattr(module, 'extract_article')
    base = getattr(module, 'BASE_URL', None)
    bases = getattr(module, 'BASE_URLS', None)

    recs = []
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True)
        page = await browser.new_page()

        links = []
        if bases:
            for b in bases:
                links.extend(await get_links(page, b, max_pages=max_pages))
        else:
            links = await get_links(page, base, max_pages=max_pages)

        # Normalize dedupe
        from urllib.parse import urljoin, urlparse
        normalized = []
        for href in links:
            try:
                url = href
                if not urlparse(url).scheme:
                    url = urljoin(base or '', href)
                normalized.append(url)
            except Exception:
                continue
        normalized = list(dict.fromkeys(normalized))

        count = 0
        for url in normalized:
            if count >= max_articles:
                break
            rec = await extract_article(page, url)
            if rec:
                recs.append(rec)
                count += 1

        await browser.close()
    return recs


async def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--max-pages', type=int, default=1)
    parser.add_argument('--max-articles', type=int, default=3)
    parser.add_argument('--pipelines', type=str, default=None, help='csv of pipelines to include; default all')
    args = parser.parse_args()

    aliases = list(PIPELINE_PATHS.keys())
    if args.pipelines:
        requested = [x.strip() for x in args.pipelines.split(',')]
        resolved = []
        for r in requested:
            if not r:
                continue
            if r in aliases:
                resolved.append(r)
                continue
            if r in PIPELINE_ALIASES:
                mapped = PIPELINE_ALIASES[r]
                if mapped in aliases:
                    resolved.append(mapped)
                    continue
            # try case-insensitive match against human names
            for k in aliases:
                if k.lower() == r.lower():
                    resolved.append(k)
                    break
        aliases = resolved

    all_recs = []
    for alias in aliases:
        print(f"Collecting from {alias}...")
        try:
            module = get_module_for_alias(alias)
        except Exception as e:
            print(f"⚠️ Skipping pipeline {alias} due to import error: {e}")
            continue
        recs = await collect_from_pipeline(module, max_pages=args.max_pages, max_articles=args.max_articles)
        all_recs.extend(recs)

    if not all_recs:
        print('No recs collected; nothing to build')
        return

    collection_name = f"web_all_{datetime.now().date().strftime('%Y%m%d')}"
    print(f"Building collection {collection_name} with {len(all_recs)} articles")
    result = build_collection_from_articles(all_recs, collection_name, reset_collection=True)
    print('Done:', result)


if __name__ == '__main__':
    asyncio.run(main())
