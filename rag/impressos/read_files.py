from __future__ import annotations

import os
from pathlib import Path
from typing import Generator, Tuple

from markitdown import MarkItDown

from .pdf_extractor import PDFExtractor


class ReadFiles:
    """Router that delegates file processing to the proper extractor."""

    def __init__(self) -> None:
        print("Inicializando PDFExtractor para leitura de impressos...")
        self.pdf_extractor = PDFExtractor()
        print("PDFExtractor inicializado.")
        self._markitdown = MarkItDown(enable_plugins=True)

    def read_dir(self, dir_path: str | Path) -> list[str]:
        path = Path(dir_path)
        if not path.exists():
            print(f"⚠️  Diretório '{path}' não encontrado.")
            return []
        return [item.name for item in path.iterdir() if item.is_file()]

    def extract_pages_with_metadata(
        self, dir_path: str | Path
    ) -> Generator[Tuple[str, dict], None, None]:
        directory = Path(dir_path)
        for file_name in self.read_dir(directory):
            file_path = directory / file_name
            stem = file_path.stem
            extension = file_path.suffix.lower()

            if extension == ".pdf":
                print(f"→ Processando PDF: {file_name}")
                try:
                    yield from self.pdf_extractor.extrair_texto_avancado(file_path)
                except Exception as exc:
                    print(f"❌ Falha ao processar {file_name}: {exc}")
            elif extension in {
                ".txt",
                ".md",
                ".csv",
                ".json",
                ".xml",
                ".html",
                ".htm",
                ".yaml",
                ".yml",
                ".doc",
                ".docx",
                ".ppt",
                ".pptx",
                ".xls",
                ".xlsx",
            }:
                print(f"→ Processando texto/office: {file_name}")
                try:
                    result = self._markitdown.convert(str(file_path))
                    text_content = result.text_content or ""
                    if text_content.strip():
                        metadata = {"source_file": file_name, "page_number": 1, "source_stem": stem}
                        yield text_content, metadata
                    else:
                        print(f"   · Arquivo vazio: {file_name}")
                except Exception as exc:
                    print(f"❌ Falha ao processar {file_name}: {exc}")
            else:
                print(f"ℹ️  Ignorando arquivo de extensão não suportada: {file_name}")
