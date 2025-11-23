"""
Small test runner to validate building a chromadb collection from in-memory articles.

Usage:
    python rag/test_web2chroma.py

This script builds a collection called 'web_test' from a few sample articles, and prints the count.
"""
import sys
from pathlib import Path
# Ensure project root is on sys.path when running this file directly
project_root = Path(__file__).resolve().parent.parent
if str(project_root) not in sys.path:
    sys.path.insert(0, str(project_root))
from rag.web2chroma import build_collection_from_articles


def sample_articles():
    return [
        {
            "url": "https://example.com/1",
            "title": "Notícia 1",
            "body": "Este é o corpo do artigo 1. Contém várias frases sobre um evento.",
            "author": "Autor A",
            "pub_date": "2025-11-14",
        },
        {
            "url": "https://example.com/2",
            "title": "Notícia 2",
            "body": "Outro corpo de texto com informação relevante e detalhes.",
            "author": "Autor B",
            "pub_date": "2025-11-14",
        },
    ]


def main():
    articles = sample_articles()
    result = build_collection_from_articles(articles, "web_test", reset_collection=True)
    print("Resultado:", result)


if __name__ == "__main__":
    main()
