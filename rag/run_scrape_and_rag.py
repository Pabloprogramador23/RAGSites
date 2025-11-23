"""
Run a limited real scrape for a given pipeline and build a Chroma collection.

Usage:
    python -m rag.run_scrape_and_rag --pipeline ascom --max-articles 3 --no-db

Available pipelines (keys): ascom, povo, estadoce, ibandce, blog_eliomar, opiniaoce, otimista
"""
from __future__ import annotations

import argparse
import importlib
import asyncio
from pathlib import Path
import sys
from datetime import datetime

from playwright.async_api import async_playwright

project_root = Path(__file__).resolve().parent.parent
if str(project_root) not in sys.path:
    sys.path.insert(0, str(project_root))

from rag.web2chroma import build_collection_from_articles
from rag.pipeline import PIPELINE_PATHS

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
    name = PIPELINE_ALIASES.get(alias)
    if not name:
        raise ValueError(f"Alias {alias} não conhecido")
    dotted = PIPELINE_PATHS.get(name)
    if not dotted:
        raise ValueError(f"Pipeline {name} não registrado em PIPELINE_PATHS")
    module_path, _ = dotted.rsplit(".", 1)
    return importlib.import_module(module_path)


async def run_for_pipeline(alias: str, max_pages: int = 1, max_articles: int = 3, save_db: bool = False, dump_links: bool = False, dump_recs: bool = False):
    module = get_module_for_alias(alias)
    # Each pipeline module contains get_article_links and extract_article
    get_links = getattr(module, "get_article_links")
    extract_article = getattr(module, "extract_article")
    base = getattr(module, "BASE_URL", None)
    bases = getattr(module, "BASE_URLS", None)
    max_pages = getattr(module, "MAX_PAGES", max_pages) or max_pages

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
        print(f"Collected links: {len(links)}")

        # Normalize and filter links to avoid listing pages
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

        def is_article_link(u: str, base_domain: str) -> bool:
            try:
                parsed = urlparse(u)
                if parsed.netloc != base_domain:
                    return False
                parts = [p for p in parsed.path.split('/') if p]
                # Accept single-level slugs and deeper paths, but avoid root-only links
                return len(parts) >= 1
            except Exception:
                return False

        base_domain = urlparse(base).netloc if base else None
        links = [u for u in normalized if base_domain is None or is_article_link(u, base_domain)]
        if dump_links:
            print("Raw collected (normalized):")
            for u in normalized:
                print("  ", u)
            print("Filtered article links:")
            for u in links:
                print("  ", u)

        count = 0
        for link in links:
            if count >= max_articles:
                break
            try:
                rec = await extract_article(page, link)
            except Exception as exc:
                print(f"Falha ao extrair {link}: {exc}")
                continue
            if not rec:
                continue
            recs.append(rec)
            count += 1

        await browser.close()

    print(f"Extracted {len(recs)} articles, preparing collection")
    collection_name = f"{alias}_{datetime.now().date().strftime('%Y%m%d')}"
    # Default behaviour: only build Chroma collection (no analysis generation)
    build_result = build_collection_from_articles(
        recs,
        collection_name,
        reset_collection=True,
    )
    # Optional analysis generation if requested via args (handled by caller)
    print("Build result:", build_result)
    return build_result, recs


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--pipeline", required=True, help="alias (ascom,povo,estadoce,ibandce,blog_eliomar,opiniaoce,otimista)")
    parser.add_argument("--max-pages", type=int, default=1)
    parser.add_argument("--max-articles", type=int, default=3)
    parser.add_argument("--no-db", dest="save_db", action="store_false", default=False, help="Do not save to DB during the pipeline run (only extract) - not all pipelines honor this flag")
    parser.add_argument("--dump-recs", dest="dump_recs", action="store_true", default=False, help="Print extracted recs details to stdout")
    parser.add_argument("--dump-links", dest="dump_links", action="store_true", default=False, help="Print collected links before and after filtering")
    # Analysis generation is intentionally removed from this runner; collections only.
    args = parser.parse_args()

    try:
        result, recs = asyncio.run(run_for_pipeline(args.pipeline, max_pages=args.max_pages, max_articles=args.max_articles, save_db=args.save_db, dump_links=args.dump_links, dump_recs=args.dump_recs))
        if args.dump_recs and recs:
            for idx, r in enumerate(recs, start=1):
                body = (r.get('body') or '')
                snippet = body[:200] + ('...' if len(body) > 200 else '')
                print(f"RECORD {idx}: title={r.get('title')!r}, url={r.get('url')!r}, author={r.get('author')!r}, body_length={len(body)}, snippet={snippet}")
        print("Final result:", result)
    except Exception as exc:
        print("Falha no runner:", exc)


if __name__ == "__main__":
    main()
