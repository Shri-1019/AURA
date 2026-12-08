
from typing import Any


class ChunkingService:
    """
    Splits cleaned document text into overlapping chunks.

    Prefers paragraph, line, sentence and word boundaries
    while respecting the configured maximum chunk size.
    """

    def __init__(
        self,
        chunk_size: int = 1000,
        chunk_overlap: int = 200,
    ):
        if isinstance(chunk_size, bool) or not isinstance(chunk_size, int):
            raise TypeError("chunk_size must be an integer.")

        if isinstance(chunk_overlap, bool) or not isinstance(chunk_overlap, int):
            raise TypeError("chunk_overlap must be an integer.")

        if chunk_size <= 0:
            raise ValueError("chunk_size must be greater than zero.")

        if chunk_overlap < 0:
            raise ValueError("chunk_overlap cannot be negative.")

        if chunk_overlap >= chunk_size:
            raise ValueError(
                "chunk_overlap must be smaller than chunk_size."
            )

        self.chunk_size = chunk_size
        self.chunk_overlap = chunk_overlap

    def chunk_text(
        self,
        text: str,
        metadata: dict[str, Any] | None = None,
    ) -> list[dict[str, Any]]:
        """
        Split text into chunks and attach document metadata.

        Returns:
            A list of dictionaries containing:
            - chunk_id
            - chunk_index
            - text
            - start_char
            - end_char
            - metadata
        """

        if not isinstance(text, str):
            raise TypeError("Input text must be a string.")

        if metadata is not None and not isinstance(metadata, dict):
            raise TypeError("metadata must be a dictionary.")

        if not text.strip():
            return []

        document_metadata = dict(metadata or {})

        source_name = document_metadata.get("file_name", "document")

        chunks = []
        start = 0
        text_length = len(text)

        while start < text_length:
            hard_end = min(start + self.chunk_size, text_length)
            end = hard_end

            if hard_end < text_length:
                end = self._find_boundary(
                    text=text,
                    start=start,
                    hard_end=hard_end,
                )

            raw_chunk = text[start:end]

            # Remove surrounding whitespace without changing
            # the original character offsets.
            leading_whitespace = len(raw_chunk) - len(raw_chunk.lstrip())
            trailing_whitespace = len(raw_chunk) - len(raw_chunk.rstrip())

            actual_start = start + leading_whitespace
            actual_end = end - trailing_whitespace

            chunk_content = text[actual_start:actual_end]

            if chunk_content:
                chunk_index = len(chunks)

                chunks.append({
                    "chunk_id": f"{source_name}:{chunk_index}",
                    "chunk_index": chunk_index,
                    "text": chunk_content,
                    "start_char": actual_start,
                    "end_char": actual_end,
                    "metadata": dict(document_metadata),
                })

            if end >= text_length:
                break

            next_start = end - self.chunk_overlap

            # Safety check to guarantee forward progress.
            start = max(start + 1, next_start)

        return chunks

    def _find_boundary(
        self,
        text: str,
        start: int,
        hard_end: int,
    ) -> int:
        """
        Find a natural boundary in the latter half of the
        available chunk window.
        """

        minimum_boundary = start + (self.chunk_size // 2)

        separators = [
            "\n\n",
            "\n",
            ". ",
            "? ",
            "! ",
            " ",
        ]

        boundary_positions = []

        for separator in separators:
            position = text.rfind(
                separator,
                minimum_boundary,
                hard_end,
            )

            if position != -1:
                boundary_positions.append(
                    position + len(separator)
                )

        if boundary_positions:
            return max(boundary_positions)

        # No suitable natural boundary was found.
        return hard_end
