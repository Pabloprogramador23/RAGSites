from __future__ import annotations

import os
from pathlib import Path
from typing import Dict, List, Optional

import chromadb
from sentence_transformers import SentenceTransformer


class Retriever:
    """Helper to read stored chunks from ChromaDB."""

    def __init__(self, collection_name: str, db_path: Optional[str | Path] = None) -> None:
        self.collection_name = collection_name
        self.db_path = self._resolve_db_path(db_path)
        self.client = chromadb.PersistentClient(path=str(self.db_path))
        self.collection = self.client.get_collection(name=self.collection_name)
        self.modelo = SentenceTransformer("paraphrase-multilingual-MiniLM-L12-v2")

    def _resolve_db_path(self, db_path: Optional[str | Path]) -> Path:
        if db_path:
            return Path(db_path)
        try:
            from django.conf import settings

            if settings.configured:
                return Path(settings.BASE_DIR) / "chroma_db"
        except Exception:
            pass
        return Path.cwd() / "chroma_db"

    def search(self, query_text: str, n_results: int = 5) -> List[str]:
        embedding = self.modelo.encode([query_text]).tolist()
        results = self.collection.query(
            query_embeddings=embedding,
            n_results=n_results,
            include=["documents"],
        )
        return results.get("documents", [[]])[0]

    def get_chunks_by_page(self, page_number: int) -> List[str]:
        results = self.collection.get(
            where={"page_number": page_number},
            include=["documents", "metadatas"],
        )
        documents = results.get("documents", [])
        metadatas = results.get("metadatas", [])
        pares = list(zip(documents, metadatas))
        pares.sort(key=lambda item: item[1].get("chunk_id_in_page", 0))
        return [doc for doc, _ in pares]

    def get_all_pages(self) -> Dict[int, List[str]]:
        results = self.collection.get(include=["documents", "metadatas"])
        documentos = results.get("documents", [])
        metadados = results.get("metadatas", [])
        paginas: Dict[int, List[str]] = {}
        for doc, meta in zip(documentos, metadados):
            pagina = meta.get("page_number")
            if pagina is None:
                continue
            paginas.setdefault(int(pagina), []).append(doc)
        for lista in paginas.values():
            lista.sort()
        return paginas
