from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Iterable, List, Optional, Tuple


class Augmentation:
    """Prompt builder that injects newsroom specific instructions."""

    def __init__(self, topicos_arquivo: str | Path | None = "topicos_interesse.json") -> None:
        if isinstance(topicos_arquivo, str) and topicos_arquivo == "topicos_interesse.json":
            candidate = self._resolver_topicos_default()
            if candidate:
                topicos_arquivo = candidate
        self.topicos_interesse = self._carregar_topicos(topicos_arquivo)

    def _resolver_topicos_default(self) -> Path | None:
        try:
            from django.conf import settings

            if settings.configured:
                base_dir = Path(getattr(settings, "BASE_DIR"))
                candidate = base_dir / "rag" / "impressos" / "topicos_interesse.json"
                if candidate.exists():
                    return candidate
        except Exception:
            pass
        fallback = Path(__file__).resolve().parent / "topicos_interesse.json"
        return fallback if fallback.exists() else None

    def _carregar_topicos(self, arquivo: str | Path | None) -> Optional[List[str]]:
        if not arquivo:
            return None
        try:
            path = Path(arquivo)
            if not path.exists():
                print(f"⚠️  Tópicos não encontrados em '{path}'.")
                return None
            with path.open("r", encoding="utf-8") as handler:
                data = json.load(handler)
            topicos = data.get("topicos", [])
            print(f"✅ {len(topicos)} tópicos de interesse carregados de '{path}'.")
            return topicos
        except Exception as exc:  # pragma: no cover - debug helper
            print(f"❌ Erro ao carregar tópicos: {exc}")
            return None

    @staticmethod
    def generate_prompt(query_text: str, chunks: Iterable[str]) -> str:
        separador = "\n\n------------------------\n\n"
        chunks_formatados = "Conhecimento\n------------------------\n\n" + separador.join(chunks)

        return (
            "Responda em pt-br e em markdown, a query do usuário delimitada por <query> "
            "usando apenas o conhecimento dos chunks delimitados por <chunks>. "
            "Combine as informações dos chunks para responder a query de forma unificada. "
            "Se o conhecimento não for suficiente para responder à query, responda apenas "
            "que não temos conhecimento suficiente para responder."\
            "\n\n<chunks>\n"
            f"{chunks_formatados}\n"
            "</chunks>\n\n"
            "<query>\n"
            f"{query_text}\n"
            "</query>\n"
        )

    def build_index_prompt(
        self,
        all_pages_content: str,
        topicos_interesse: Optional[Iterable[str]] = None,
    ) -> Tuple[str, str]:
        if topicos_interesse is None:
            topicos_interesse = self.topicos_interesse

        if topicos_interesse is None:
            topicos_interesse = [
                "Prefeitura de Fortaleza (incluindo o prefeito, vice-prefeito, secretarias e órgãos municipais)",
                "CDL Fortaleza",
                "Shopping centers da região metropolitana",
                "Eventos culturais (lançamentos, shows, festivais, exposições)",
            ]

        topicos_lista = "\n".join(f"- {item}" for item in topicos_interesse)
        secao_topicos = (
            "\nTÓPICOS DE INTERESSE ESPECIAL:\n\n"
            "Se uma matéria contiver qualquer um destes temas, adicione um marcador '📌' "
            "no início da linha 'Matéria':\n\n"
            f"{topicos_lista}\n"
        ) if topicos_interesse else ""

        system_instruction = (
            "Você é um jornalista analítico especializado em analisar publicações impressas e identificar "
            "os pontos-chave de TODAS as matérias. Você é meticuloso, objetivo e preza pela exatidão.\n\n"
            "Sua tarefa é processar o conteúdo de um jornal e gerar uma lista resumida, página por página, "
            "de TODAS as matérias relevantes, colunistas e matérias especiais, por menor que elas sejam.\n\n"
            "INSTRUÇÕES:\n\n"
            "1. Percorra o jornal página por página.\n"
            "2. A análise deve ser exaustiva, incluindo todos os artigos, colunas, notas e micro-matérias.\n"
            "3. Páginas com colunistas ou notas curtas devem listar cada item individualmente.\n"
            "4. Para cada matéria encontrada, use o formato:\n\n"
            "### **Página [Número da Página]**\n"
            "* **Matéria:** [Título da Matéria]\n"
            "* **Palavras-chave:** [3 a 5 termos]\n"
            "* **Resumo:** [Resumo objetivo em 2 a 3 frases]\n"
            f"{secao_topicos}"
            "Gere a lista completa de forma organizada e estruturada."
        )

        user_prompt = (
            "Analise o conteúdo do jornal a seguir e gere a lista resumida de todas as matérias, página por página:\n\n"
            f"{all_pages_content}"
        )

        return system_instruction, user_prompt
