from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path
from typing import Optional

import chromadb
from django.conf import settings

from .augmentation import Augmentation
from .generation import Generation
from .retriever import Retriever
from .semantic_encoder import SemanticEncoder


@dataclass
class PreprocessResult:
    collection_name: str
    chunks_salvos: int
    total_documentos: int
    dataset_dir: Path


def _sanitize_dataset_name(name: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "_", name.lower()).strip("_")
    return slug or "dataset"


def _build_collection_name(dataset_name: str, schema: str | None) -> str:
    sanitized = _sanitize_dataset_name(dataset_name)
    if schema and schema != "public":
        return f"{schema}_{sanitized}"
    return sanitized


def preprocess_pdf(
    pdf_path: str | Path,
    dataset_name: Optional[str] = None,
    schema_name: Optional[str] = None,
    chunk_size: int = 5000,
    overlap_size: int = 1000,
) -> PreprocessResult:
    pdf_path = Path(pdf_path)
    if not pdf_path.exists():
        raise FileNotFoundError(f"PDF não encontrado: {pdf_path}")

    dataset_name = dataset_name or pdf_path.stem
    collection_name = _build_collection_name(dataset_name, schema_name)

    base_dir = Path(settings.BASE_DIR) / "rag" / "datasets" / collection_name
    SemanticEncoder.preparar_diretorio_trabalho(base_dir)
    SemanticEncoder.copiar_pdf_para_diretorio(pdf_path, base_dir)

    encoder = SemanticEncoder(
        docs_dir=base_dir,
        chunk_size=chunk_size,
        overlap_size=overlap_size,
        collection_name=collection_name,
    )
    build_result = encoder.build(reset_collection=True, collection_name=collection_name)

    return PreprocessResult(
        collection_name=collection_name,
        chunks_salvos=build_result.chunks_salvos,
        total_documentos=build_result.total_documentos,
        dataset_dir=base_dir,
    )


def collection_exists(collection_name: str, schema_name: Optional[str] = None) -> bool:
    nome = _build_collection_name(collection_name, schema_name)
    client = chromadb.PersistentClient(path=str(_resolve_db_path()))
    try:
        client.get_collection(name=nome)
        return True
    except Exception:
        return False


def _resolve_db_path() -> Path:
    try:
        base_dir = Path(settings.BASE_DIR)
        path = base_dir / "chroma_db"
        path.mkdir(parents=True, exist_ok=True)
        return path
    except Exception:
        path = Path.cwd() / "chroma_db"
        path.mkdir(parents=True, exist_ok=True)
        return path


def delete_collection(collection_name: str, schema_name: Optional[str] = None) -> bool:
    nome = _build_collection_name(collection_name, schema_name)
    client = chromadb.PersistentClient(path=str(_resolve_db_path()))
    try:
        client.delete_collection(name=nome)
        return True
    except Exception:
        return False


def generate_analysis(
    collection_name: str,
    schema_name: Optional[str] = None,
    model: str = "gemini-2.5-flash",
    topicos_arquivo: Optional[str | Path] = None,
) -> str:
    collection = _build_collection_name(collection_name, schema_name)
    retriever = Retriever(collection_name=collection)

    paginas = retriever.get_all_pages()
    if not paginas:
        raise ValueError("Nenhum conteúdo encontrado para gerar a análise.")

    conteudo_total = []
    for pagina in sorted(paginas.keys()):
        conteudo_total.append("=" * 60)
        conteudo_total.append(f"PÁGINA {pagina}")
        conteudo_total.append("=" * 60)
        conteudo_total.append("\n".join(paginas[pagina]))
        conteudo_total.append("")
    all_pages_content = "\n".join(conteudo_total)

    augmentation = Augmentation(topicos_arquivo=topicos_arquivo)
    system_instruction, user_prompt = augmentation.build_index_prompt(all_pages_content)
    generation = Generation(model=model)
    full_prompt = f"{system_instruction}\n\n{user_prompt}"

    resposta = generation.generate(full_prompt)
    return resposta
