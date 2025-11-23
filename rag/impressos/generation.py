from __future__ import annotations

import os
from typing import Optional

from dotenv import load_dotenv

try:
    from google import genai
except ImportError as exc:  # pragma: no cover - defensive runtime guard
    genai = None
    _GENAI_IMPORT_ERROR = exc
else:
    _GENAI_IMPORT_ERROR = None


class Generation:
    """Wrapper around Google Gemini client."""

    def __init__(self, model: str = "gemini-2.5-flash", api_key: Optional[str] = None) -> None:
        load_dotenv()
        self.model = model
        self.api_key = api_key or self._discover_api_key()
        if not self.api_key:
            raise ValueError("GEMINI_API_KEY não configurada nas variáveis de ambiente nem em settings.")
        if _GENAI_IMPORT_ERROR is not None:
            raise ImportError(
                "O pacote google-genai não está disponível no ambiente ou está conflitando com outro pacote 'google'."
            ) from _GENAI_IMPORT_ERROR
        self.client = genai.Client(api_key=self.api_key)

    def _discover_api_key(self) -> Optional[str]:
        try:
            from django.conf import settings

            if settings.configured:
                key = getattr(settings, "GEMINI_API_KEY", None)
                if key:
                    return key
        except Exception:
            pass
        return os.getenv("GEMINI_API_KEY")

    def generate(self, prompt: str) -> str:
        response = self.client.models.generate_content(
            model=self.model,
            contents=prompt,
        )
        return getattr(response, "text", "")
