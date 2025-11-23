from __future__ import annotations

import os
import re
import subprocess
from pathlib import Path
from typing import Dict, Generator, Iterable, List, Tuple

import pdfplumber
from pdf2image import convert_from_path
import pytesseract


class PDFExtractor:
    """Hybrid PDF extractor that mixes pdfplumber layout reading with OCR fallback."""

    def __init__(self, caminho_poppler_bin: str | None = None, tesseract_cmd: str | None = None) -> None:
        self.tesseract_disponivel = False
        self.poppler_disponivel = False
        self.caminho_poppler = caminho_poppler_bin or os.getenv("POPPLER_BIN_PATH")

        self._configurar_tesseract(tesseract_cmd)
        self._configurar_poppler()

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------
    def extrair_texto_avancado(
        self,
        caminho_pdf: str | Path,
        limiar_ocr: int = 20,
    ) -> Generator[Tuple[str, Dict[str, object]], None, None]:
        """Yield the text of each page plus metadata using the advanced layout extraction."""
        yield from self._processar_pdf(caminho_pdf, limiar_ocr, avancado=True)

    def extrair_texto_hibrido(
        self,
        caminho_pdf: str | Path,
        limiar_ocr: int = 20,
    ) -> Generator[Tuple[str, Dict[str, object]], None, None]:
        """Yield the text of each page plus metadata using the basic hybrid extraction."""
        yield from self._processar_pdf(caminho_pdf, limiar_ocr, avancado=False)

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------
    def _processar_pdf(
        self,
        caminho_pdf: str | Path,
        limiar_ocr: int,
        avancado: bool,
    ) -> Generator[Tuple[str, Dict[str, object]], None, None]:
        pdf_path = Path(caminho_pdf)
        if not pdf_path.exists():
            raise FileNotFoundError(f"Arquivo não encontrado: {pdf_path}")

        modo = "avançado" if avancado else "híbrido"
        print(f"🔍 Iniciando leitura {modo} do PDF: {pdf_path}")

        with pdfplumber.open(pdf_path) as pdf:
            total_paginas = len(pdf.pages)
            for indice, page in enumerate(pdf.pages, start=1):
                print(f"   • Página {indice}/{total_paginas}...", end="")
                texto_pagina = self._extrair_pagina(page, avancado)

                if texto_pagina and len(texto_pagina.strip()) >= limiar_ocr:
                    if avancado:
                        texto_pagina = self._inserir_marcadores_de_layout(page, texto_pagina)
                    print(" ok")
                else:
                    print(" fallback OCR", end="")
                    texto_pagina = self._extrair_com_ocr(pdf_path, indice)
                    print(" ok" if texto_pagina else " falhou")

                if not texto_pagina:
                    texto_pagina = f"[[PÁGINA {indice}: TEXTO NÃO DISPONÍVEL]]"

                metadata = {
                    "source_file": pdf_path.name,
                    "page_number": indice,
                    "total_pages": total_paginas,
                }
                yield texto_pagina, metadata

        print("✅ Extração concluída!")

    def _extrair_pagina(self, page: pdfplumber.page.Page, avancado: bool) -> str:
        if avancado:
            texto = page.extract_text(layout=True, x_tolerance=3, y_tolerance=3)
            texto = self._anexar_tabelas(page, texto)
        else:
            texto = page.extract_text()
        return texto or ""

    def _extrair_com_ocr(self, pdf_path: Path, page_number: int) -> str:
        if not (self.poppler_disponivel and self.tesseract_disponivel):
            return ""

        try:
            imagens = convert_from_path(
                pdf_path,
                dpi=200,
                first_page=page_number,
                last_page=page_number,
                poppler_path=str(self.caminho_poppler) if self.caminho_poppler else None,
            )
            if imagens:
                return pytesseract.image_to_string(imagens[0], lang="por")
        except Exception as err:  # pragma: no cover - logging visual
            print(f" [OCR erro: {err}]")
        return ""

    def _anexar_tabelas(self, page: pdfplumber.page.Page, texto: str | None) -> str:
        base = texto or ""
        try:
            tabelas = page.extract_tables()
        except Exception:
            tabelas = None

        if not tabelas:
            return base

        blocos: List[str] = [base, "\n---TABELAS ENCONTRADAS---\n"] if base else ["---TABELAS ENCONTRADAS---\n"]
        for idx, tabela in enumerate(tabelas, start=1):
            blocos.append(f"TABELA {idx}:\n")
            for linha in tabela or []:
                if not linha:
                    continue
                linha_formatada = " | ".join(str(c) if c else "" for c in linha)
                blocos.append(linha_formatada + "\n")
            blocos.append("\n")
        return "".join(blocos)

    # ------------------------------------------------------------------
    # Layout helpers
    # ------------------------------------------------------------------
    def _inserir_marcadores_de_layout(self, page: pdfplumber.page.Page, texto: str) -> str:
        analysis = self._analisar_layout_da_pagina(page)
        gaps = analysis.get("espacamentos", [])
        if not gaps:
            return texto

        palavras = page.extract_words(x_tolerance=3, y_tolerance=3, keep_blank_chars=True) or []
        if not palavras:
            return texto

        gaps.sort(key=lambda info: info["posicao_inferior"], reverse=True)
        texto_modificado = texto

        for gap in gaps:
            y_coord = gap["posicao_inferior"]
            palavras_apos_gap = [
                p for p in palavras if y_coord - 2 <= p.get("top", 0) <= y_coord + 2
            ]
            if not palavras_apos_gap:
                continue

            palavras_apos_gap.sort(key=lambda p: p.get("x0", 0))
            trecho_alvo = " ".join(p.get("text", "") for p in palavras_apos_gap[:5]).strip()
            if len(trecho_alvo) < 10 or not re.search(r"[a-zA-Z]", trecho_alvo):
                continue

            marcador = "\n\n--- NOVA MATÉRIA (LAYOUT) ---\n"
            if trecho_alvo in texto_modificado:
                texto_modificado = texto_modificado.replace(trecho_alvo, marcador + trecho_alvo, 1)

        return texto_modificado

    def _analisar_layout_da_pagina(self, page: pdfplumber.page.Page) -> Dict[str, object]:
        chars = page.chars or []
        if not chars:
            return {"clusters": [], "espacamentos": []}

        clusters = self._detectar_clusters_texto(chars)
        gaps = self._analisar_espacamentos_verticais(chars)
        return {"clusters": clusters, "espacamentos": gaps}

    def _detectar_clusters_texto(self, chars: Iterable[Dict[str, float]]) -> List[List[Dict[str, float]]]:
        ordenados = sorted(chars, key=lambda c: -c.get("y0", 0.0))
        clusters: List[List[Dict[str, float]]] = []
        cluster_atual: List[Dict[str, float]] = []
        y_anterior: float | None = None
        threshold_gap = 15

        for char in ordenados:
            y_atual = char.get("y0", 0.0)
            if y_anterior is None or abs(y_atual - y_anterior) <= threshold_gap:
                cluster_atual.append(char)
            else:
                if cluster_atual:
                    clusters.append(cluster_atual)
                cluster_atual = [char]
            y_anterior = y_atual

        if cluster_atual:
            clusters.append(cluster_atual)
        return clusters

    def _analisar_espacamentos_verticais(self, chars: Iterable[Dict[str, float]]) -> List[Dict[str, float]]:
        linhas: Dict[int, List[Dict[str, float]]] = {}
        for char in chars:
            y = int(round(char.get("y0", 0.0)))
            linhas.setdefault(y, []).append(char)

        y_positions = sorted(linhas.keys(), reverse=True)
        if len(y_positions) < 2:
            return []

        gaps: List[Dict[str, float]] = []
        for idx in range(len(y_positions) - 1):
            superior = y_positions[idx]
            inferior = y_positions[idx + 1]
            gap = superior - inferior
            gaps.append({
                "posicao_superior": superior,
                "posicao_inferior": inferior,
                "gap_size": gap,
            })

        if not gaps:
            return []

        gap_medio = sum(info["gap_size"] for info in gaps) / len(gaps)
        gaps_grandes = [info for info in gaps if info["gap_size"] > gap_medio * 2]
        return gaps_grandes

    # ------------------------------------------------------------------
    # Environment configuration
    # ------------------------------------------------------------------
    def _configurar_tesseract(self, tesseract_cmd: str | None) -> None:
        if tesseract_cmd:
            pytesseract.pytesseract.tesseract_cmd = tesseract_cmd
            self.tesseract_disponivel = True
            return

        if os.name == "nt":
            candidates = [
                r"C:\\Program Files\\Tesseract-OCR\\tesseract.exe",
                r"C:\\Program Files (x86)\\Tesseract-OCR\\tesseract.exe",
                "tesseract",
            ]
        else:
            candidates = ["tesseract"]

        for cmd in candidates:
            try:
                if cmd == "tesseract":
                    subprocess.run([cmd, "--version"], check=True, capture_output=True, timeout=5)
                elif Path(cmd).exists():
                    pytesseract.pytesseract.tesseract_cmd = cmd
                else:
                    continue
                self.tesseract_disponivel = True
                return
            except Exception:
                continue

        print("⚠️  Tesseract não encontrado. OCR ficará indisponível.")

    def _configurar_poppler(self) -> None:
        if self.caminho_poppler and Path(self.caminho_poppler).exists():
            executavel = "pdftoppm.exe" if os.name == "nt" else "pdftoppm"
            if (Path(self.caminho_poppler) / executavel).exists():
                self.poppler_disponivel = True
                return
            # Caminho informado, porém sem o executável correto; ignora
            self.caminho_poppler = None

        # Tentativa via settings.BASE_DIR/poppler-22.04.0
        try:
            from django.conf import settings

            if settings.configured and hasattr(settings, "BASE_DIR"):
                base_dir = Path(settings.BASE_DIR)
                fallback = base_dir / "poppler-22.04.0" / "Library" / "bin"
                if fallback.exists():
                    executavel = "pdftoppm.exe" if os.name == "nt" else "pdftoppm"
                    if (fallback / executavel).exists():
                        self.caminho_poppler = str(fallback)
                        self.poppler_disponivel = True
                        return
        except Exception:
            pass

        # Última tentativa: verificar no PATH
        try:
            subprocess.run(["pdftoppm", "-h"], capture_output=True, check=True)
            self.poppler_disponivel = True
        except Exception:
            print("⚠️  Poppler não encontrado. OCR ficará indisponível para PDFs.")
