from __future__ import annotations

import uuid
from pathlib import Path
from typing import List, Dict, Optional

import chromadb
from sentence_transformers import SentenceTransformer

import importlib.util
from pathlib import Path as _Path


def _load_chunks_class() -> type:
    """Dynamically load Chunks from project root chunks.py.

    This avoids importing heavy dependencies and uses the main project's Chunks class.
    """
    # Try to load from project root first
    chunks_file = _Path(__file__).resolve().parent.parent / "chunks.py"
    if not chunks_file.exists():
        # Fallback to rag/impressos/chunks.py if exists
        chunks_file = _Path(__file__).resolve().parent / "impressos" / "chunks.py"
    
    if not chunks_file.exists():
        raise FileNotFoundError(f"Chunks module not found at {chunks_file}")
    
    spec = importlib.util.spec_from_file_location("chunks_module", str(chunks_file))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)  # type: ignore
    return getattr(module, "Chunks")

# load the class lazily
Chunks = _load_chunks_class()


def _resolve_db_path(db_path: Optional[str | Path] = None) -> Path:
    """Resolve ChromaDB path, prioritizing explicit path, then project root."""
    if db_path:
        p = Path(db_path)
        p.mkdir(parents=True, exist_ok=True)
        return p
    
    # Use project root chroma_db (no Django dependency)
    path = Path.cwd() / "chroma_db"
    path.mkdir(parents=True, exist_ok=True)
    return path


def build_collection_from_articles(
    articles: List[Dict[str, object]],
    collection_name: str,
    db_path: Optional[str | Path] = None,
    chunk_size: int = 5000,
    overlap_size: int = 1000,
    reset_collection: bool = True,
) -> Dict[str, object]:
    """Build a chromadb collection from a list of article dicts.

    Each article should contain at least: 'url', 'title', 'body', 'author', 'pub_date'
    Additional metadata will be preserved.
    """
    if not articles:
        return {"chunks_saved": 0, "collection_name": collection_name}

    db_path = _resolve_db_path(db_path)
    client = chromadb.PersistentClient(path=str(db_path))

    if reset_collection:
        try:
            client.delete_collection(name=collection_name)
        except Exception:
            pass

    try:
        collection = client.get_collection(name=collection_name)
    except Exception:
        collection = client.create_collection(name=collection_name, metadata={"source": "web-scrape"})

    chunker = Chunks(chunk_size=chunk_size, overlap_size=overlap_size)
    modelo = SentenceTransformer("paraphrase-multilingual-MiniLM-L12-v2")

    all_chunks = []
    for idx, article in enumerate(articles, start=1):
        body = article.get("body", "") or ""
        title = article.get("title", "") or ""
        url = article.get("url", "") or ""
        pub_date = article.get("pub_date")

        text = f"{title}\n\n{body}" if title else body
        from urllib.parse import urlparse
        site = ''
        if url:
            try:
                site = urlparse(url).netloc
            except Exception:
                site = ''

        source_info = {
            "source": "web-article",
            "source_file": url,
            "site": site,
            "page_number": idx,
            "title": title,
            "author": article.get("author"),
            "pub_date": (pub_date.isoformat() if hasattr(pub_date, 'isoformat') else str(pub_date)) if pub_date else None,
            "url": url,
            "body_length": len(body or ""),
        }
        chunk_list = chunker.create_chunks_with_metadata(text, source_info)
        all_chunks.extend(chunk_list)

    if not all_chunks:
        return {"chunks_saved": 0, "collection_name": collection_name}

    documents = [c["chunk_text"] for c in all_chunks]
    embeddings = modelo.encode(documents).tolist()
    ids = [str(uuid.uuid4()) for _ in all_chunks]
    def _sanitize_metadata(entry: Dict[str, object]) -> Dict[str, object]:
        out: Dict[str, object] = {}
        for k, v in entry.items():
            if k == "chunk_text":
                continue
            if v is None:
                continue
            if isinstance(v, (str, int, float, bool)):
                out[k] = v
            else:
                # fallback to str for complex objects (dates, etc.)
                out[k] = str(v)
        return out

    metadatas = []
    for c in all_chunks:
        entry = _sanitize_metadata(dict(c))
        metadatas.append(entry)

    collection.add(ids=ids, embeddings=embeddings, documents=documents, metadatas=metadatas)

    return {"chunks_saved": len(all_chunks), "collection_name": collection_name, "total_documents": collection.count()}


def build_and_generate(
    articles: List[Dict[str, object]],
    collection_name: str,
    model: str = "gemini-2.5-flash",
    db_path: Optional[str | Path] = None,
    chunk_size: int = 5000,
    overlap_size: int = 1000,
    reset_collection: bool = True,
    topicos_arquivo: Optional[str | Path] = None,
) -> Dict[str, object]:
    result = build_collection_from_articles(
        articles,
        collection_name=collection_name,
        db_path=db_path,
        chunk_size=chunk_size,
        overlap_size=overlap_size,
        reset_collection=reset_collection,
    )
    if result.get("chunks_saved", 0) == 0:
        return {**result, "analysis": None}

    # Now attempt to generate analysis using existing impressos pipeline (if available)
    try:
        from .impressos.pipeline import generate_analysis
    except Exception as exc:  # pragma: no cover - missing optional dependency
        result["analysis"] = None
        result["analysis_error"] = f"impressos.pipeline not available: {exc}"
        return result

    try:
        analysis_text = generate_analysis(result["collection_name"], model=model, topicos_arquivo=topicos_arquivo)
        result["analysis"] = analysis_text
    except Exception as exc:
        result["analysis"] = None
        result["analysis_error"] = str(exc)

    return result
