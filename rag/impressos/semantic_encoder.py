from __future__ import annotations

import re
import shutil
import uuid
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional

import chromadb
from sentence_transformers import SentenceTransformer

from .chunks import Chunks
from .read_files import ReadFiles


@dataclass
class BuildResult:
    chunks_salvos: int
    colecao: str
    total_documentos: int


class SemanticEncoder:
    """Build embeddings for a PDF and store them inside ChromaDB."""

    def __init__(
        self,
        docs_dir: str | Path,
        chunk_size: int,
        overlap_size: int,
        db_path: str | Path | None = None,
        collection_name: str = "documentos_rag",
    ) -> None:
        self.docs_dir = Path(docs_dir)
        self.chunk_size = chunk_size
        self.overlap_size = overlap_size
        self.collection_name = collection_name
        self.db_path = self._resolve_db_path(db_path)

        self.rf = ReadFiles()
        self.chunker = Chunks(chunk_size=chunk_size, overlap_size=overlap_size)
        self.modelo = SentenceTransformer("paraphrase-multilingual-MiniLM-L12-v2")
        self.client = chromadb.PersistentClient(path=str(self.db_path))
        self.collection = None

    def _resolve_db_path(self, db_path: str | Path | None) -> Path:
        if db_path:
            path = Path(db_path)
            path.mkdir(parents=True, exist_ok=True)
            return path
        try:
            from django.conf import settings

            if settings.configured:
                base_dir = Path(settings.BASE_DIR)
                path = base_dir / "chroma_db"
                path.mkdir(parents=True, exist_ok=True)
                return path
        except Exception:
            pass
        path = Path.cwd() / "chroma_db"
        path.mkdir(parents=True, exist_ok=True)
        return path

    def build(self, reset_collection: bool = True, collection_name: Optional[str] = None) -> BuildResult:
        target_collection = collection_name or self.collection_name
        if reset_collection and self.collection_existe(target_collection):
            self.client.delete_collection(name=target_collection)

        try:
            self.collection = self.client.get_collection(name=target_collection)
            print(f"Coleção '{target_collection}' encontrada e reutilizada.")
        except Exception:
            self.collection = self.client.create_collection(
                name=target_collection,
                metadata={"description": "Coleção de chunks de impressos"},
            )
            print(f"Coleção '{target_collection}' foi criada.")

        all_chunks: List[Dict[str, object]] = []
        for texto_pagina, metadata in self.rf.extract_pages_with_metadata(self.docs_dir):
            chunk_list = self.chunker.create_chunks_with_metadata(texto_pagina, metadata)
            all_chunks.extend(chunk_list)

        if not all_chunks:
            return BuildResult(chunks_salvos=0, colecao=target_collection, total_documentos=0)

        documentos = [ch["chunk_text"] for ch in all_chunks]
        embeddings = self.modelo.encode(documentos).tolist()
        ids = [str(uuid.uuid4()) for _ in all_chunks]
        metadados = []
        for chunk in all_chunks:
            entry = dict(chunk)
            entry.pop("chunk_text", None)
            metadados.append(entry)

        self.collection.add(
            ids=ids,
            embeddings=embeddings,
            documents=documentos,
            metadatas=metadados,
        )

        total_docs = self.collection.count()
        print(f"✅ {len(all_chunks)} chunks salvos na coleção '{target_collection}'.")
        return BuildResult(chunks_salvos=len(all_chunks), colecao=target_collection, total_documentos=total_docs)

    # ------------------------------------------------------------------
    # Collection helpers
    # ------------------------------------------------------------------
    @staticmethod
    def gerar_nome_collection(caminho_pdf: str | Path, prefixo: str = "jornal", incluir_data: bool = True) -> str:
        base_name = Path(caminho_pdf).stem.lower()
        slug = re.sub(r"[^a-z0-9]+", "_", base_name).strip("_") or "documento"
        if incluir_data:
            data = datetime.now().strftime("%Y%m%d")
            return f"{prefixo}_{slug}_{data}"
        return f"{prefixo}_{slug}"

    @staticmethod
    def extrair_data_do_nome(nome_arquivo: str) -> Optional[datetime]:
        match = re.search(r"(20\d{2})(\d{2})(\d{2})", nome_arquivo)
        if not match:
            return None
        ano, mes, dia = match.groups()
        try:
            return datetime(int(ano), int(mes), int(dia))
        except ValueError:
            return None

    def listar_collections(self) -> List[Dict[str, object]]:
        collections = self.client.list_collections()
        detalhes = []
        for item in collections:
            nome = item.name
            count = self.client.get_collection(name=nome).count()
            detalhes.append({"nome": nome, "documentos": count})
        return detalhes

    def exibir_collections(self) -> None:  # pragma: no cover - console helper
        colecoes = self.listar_collections()
        if not colecoes:
            print("Nenhuma coleção encontrada.")
            return
        print("=" * 60)
        print(f"📚 COLLECTIONS DISPONÍVEIS ({len(colecoes)})")
        print("=" * 60)
        for idx, item in enumerate(colecoes, start=1):
            print(f"{idx}. {item['nome']} - {item['documentos']} documentos")
        print("=" * 60)

    def deletar_collection(self, collection_name: str) -> bool:
        try:
            self.client.delete_collection(name=collection_name)
            return True
        except Exception:
            return False

    def collection_existe(self, collection_name: str) -> bool:
        try:
            self.client.get_collection(name=collection_name)
            return True
        except Exception:
            return False

    # ------------------------------------------------------------------
    # Utilities for working directories
    # ------------------------------------------------------------------
    @staticmethod
    def preparar_diretorio_trabalho(destino: Path) -> Path:
        destino.mkdir(parents=True, exist_ok=True)
        return destino

    @staticmethod
    def copiar_pdf_para_diretorio(pdf_path: Path, destino: Path) -> Path:
        destino.mkdir(parents=True, exist_ok=True)
        target = destino / pdf_path.name
        shutil.copy2(pdf_path, target)
        return target
