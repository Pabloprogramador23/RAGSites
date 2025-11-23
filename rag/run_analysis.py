"""
Run analysis (generate text reports) for a Chroma collection or a pipeline's latest collection.

Usage examples:
  python -m rag.run_analysis --collection povo_20251115
  python -m rag.run_analysis --pipeline blog_eliomar

This will call `web2chroma.build_and_generate` which first builds the collection (if passed a list of recs) and then attempts to run `impressos.pipeline.generate_analysis` to produce a textual report.
"""
from __future__ import annotations

import argparse
import importlib
from pathlib import Path
import sys
from datetime import datetime

project_root = Path(__file__).resolve().parent.parent
if str(project_root) not in sys.path:
    sys.path.insert(0, str(project_root))

from rag.web2chroma import build_and_generate
from rag.pipeline import PIPELINE_PATHS


def get_module_for_alias(alias: str):
    from rag.run_scrape_and_rag import get_module_for_alias as alias_to_module
    return alias_to_module(alias)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--collection', type=str, default=None, help='Name of an existing chroma collection to run analyze on')
    parser.add_argument('--pipeline', type=str, default=None, help='Run analysis on latest collection of the given pipeline alias (ascom,povo,blog_eliomar,...)')
    parser.add_argument('--model', type=str, default='gemini-2.5-flash', help='Model to use for analysis (Gemini model names)')
    parser.add_argument('--topicos-arquivo', type=str, default=None, help='Optional topics file path for analysis')
    args = parser.parse_args()

    if not args.collection and not args.pipeline:
        parser.error('Specify --collection or --pipeline')

    collection_name = args.collection
    if args.pipeline and not collection_name:
        # Map alias to pipeline name and collection_name pattern
        alias = args.pipeline
        # reuse run_scrape_and_rag mapping
        aliases = {
            "ascom": "ascom_fortaleza",
            "povo": "povo",
            "estadoce": "oestadoce",
            "ibandce": "ibandce",
            "blog_eliomar": "blog_eliomar",
            "opiniaoce": "opiniaoce",
            "otimista": "otimista",
        }
        if alias not in aliases:
            print(f"Alias {alias} not recognized; use one of {list(aliases.keys())}")
            return
        collection_name = f"{aliases[alias]}_{datetime.now().date().strftime('%Y%m%d')}"

    print(f"Running analysis for collection: {collection_name}")

    # Build and generate: actually doesn't need to rebuild if collection already exists, but build_and_generate will try to build again if provided recs.
    # We'll attempt to call build_and_generate with no articles, to trigger analysis for collection; if it needs articles, you can pass recs.
    # For now call with an empty list as we don't reconstruct articles here.
    try:
        result = build_and_generate([], collection_name, model=args.model, topicos_arquivo=args.topicos_arquivo)
        print('Analysis result:', result)
    except Exception as exc:
        print('Failed to generate analysis:', exc)


if __name__ == '__main__':
    main()
