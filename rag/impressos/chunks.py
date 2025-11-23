from __future__ import annotations

from typing import Dict, List, Optional


class Chunks:
    """Utility to split long texts into overlapping segments."""

    def __init__(self, chunk_size: int = 5000, overlap_size: int = 1000) -> None:
        self.chunk_size = chunk_size
        self.overlap_size = overlap_size
        self._validate()

    def _validate(self) -> None:
        if self.chunk_size <= 0:
            raise ValueError("O tamanho do chunk deve ser maior que zero")
        if self.overlap_size < 0:
            raise ValueError("O overlap deve ser um valor positivo ou zero")
        if self.overlap_size >= self.chunk_size:
            raise ValueError("O tamanho do overlap deve ser menor que o chunk")

    def create_chunks(self, text: str) -> List[str]:
        """Split a text into overlapping chunks keeping sentence/paragraph boundaries when possible."""
        if not text or not isinstance(text, str):
            return []

        chunks: List[str] = []
        start = 0
        text_length = len(text)

        while start < text_length:
            end = start + self.chunk_size
            if end < text_length:
                slice_text = text[start:end]

                # Try to break on paragraph boundary.
                last_paragraph = slice_text.rfind("\n\n")
                if last_paragraph > len(slice_text) * 0.7:
                    end = start + last_paragraph + 2
                else:
                    # Try to break on sentence boundary.
                    last_sentence = slice_text.rfind('. ')
                    if last_sentence > len(slice_text) * 0.7:
                        end = start + last_sentence + 2
                    else:
                        # Try to break on word boundary.
                        last_space = slice_text.rfind(' ')
                        if last_space > len(slice_text) * 0.8:
                            end = start + last_space + 1

            chunk = text[start:end].strip()
            if chunk:
                chunks.append(chunk)

            if end >= text_length:
                break

            start = max(0, end - self.overlap_size)

        return chunks

    def create_chunks_with_metadata(
        self,
        text: str,
        source_info: Optional[Dict[str, int | str]] = None,
    ) -> List[Dict[str, object]]:
        """Split a text into chunks while attaching metadata for tracing."""
        chunks = self.create_chunks(text)
        total_chunks = len(chunks)
        enriched: List[Dict[str, object]] = []

        for idx, chunk_text in enumerate(chunks):
            chunk_entry: Dict[str, object] = {
                "chunk_id_in_page": idx,
                "chunk_text": chunk_text,
                "chunk_size": len(chunk_text),
                "total_chunks_in_page": total_chunks,
                "chunk_start_char_in_page": self._estimate_start(idx),
            }
            if source_info:
                chunk_entry.update(source_info)
            enriched.append(chunk_entry)

        return enriched

    def _estimate_start(self, chunk_index: int) -> int:
        if chunk_index <= 0:
            return 0
        step = self.chunk_size - self.overlap_size
        return max(0, chunk_index * step)

    def get_chunk_info(self) -> Dict[str, int]:
        return {
            "chunk_size": self.chunk_size,
            "overlap_size": self.overlap_size,
            "effective_chunk_step": self.chunk_size - self.overlap_size,
        }

    def update_settings(
        self,
        chunk_size: Optional[int] = None,
        overlap_size: Optional[int] = None,
    ) -> None:
        if chunk_size is not None:
            self.chunk_size = chunk_size
        if overlap_size is not None:
            self.overlap_size = overlap_size
        self._validate()
