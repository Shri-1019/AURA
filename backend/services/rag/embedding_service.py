
import math
from typing import Any

from google.genai import types


class EmbeddingServiceError(Exception):
    """Raised when an embedding request fails."""

    def __init__(self, message: str, status_code: int | None = None):
        super().__init__(message)
        self.status_code = status_code

class EmbeddingService:
    """
    Generates document and query embeddings using Gemini.

    The Gemini client is injected so AURA can reuse its existing
    configured Gemini connection.
    """

    MODEL = "gemini-embedding-001"
    DIMENSIONS = 768

    DOCUMENT_TASK = "RETRIEVAL_DOCUMENT"
    QUERY_TASK = "RETRIEVAL_QUERY"

    def __init__(
        self,
        client: Any,
        model: str = MODEL,
        dimensions: int = DIMENSIONS,
        batch_size: int = 32,
    ):
        if client is None:
            raise ValueError("A configured Gemini client is required.")

        if not isinstance(model, str) or not model.strip():
            raise ValueError("Model name cannot be empty.")

        if isinstance(dimensions, bool) or not isinstance(dimensions, int):
            raise TypeError("Dimensions must be an integer.")

        if dimensions <= 0:
            raise ValueError("Dimensions must be greater than zero.")

        if isinstance(batch_size, bool) or not isinstance(batch_size, int):
            raise TypeError("Batch size must be an integer.")

        if batch_size <= 0:
            raise ValueError("Batch size must be greater than zero.")

        self.client = client
        self.model = model
        self.dimensions = dimensions
        self.batch_size = batch_size

    @staticmethod
    def _validate_text(text: str) -> None:
        """Validate an individual text input."""

        if not isinstance(text, str):
            raise TypeError("Embedding input must be a string.")

        if not text.strip():
            raise ValueError("Embedding input cannot be empty.")

    @staticmethod
    def _get_status_code(error: Exception) -> int | None:
        """Extract a provider status code when available."""

        status_code = getattr(error, "status_code", None)

        if status_code is None:
            status_code = getattr(error, "code", None)

        try:
            return int(status_code) if status_code is not None else None
        except (TypeError, ValueError):
            return None

    def _embed_batch(
        self,
        texts: list[str],
        task_type: str,
    ) -> list[list[float]]:
        """Send one batch to Gemini and validate its embeddings."""

        try:
            response = self.client.models.embed_content(
                model=self.model,
                contents=texts,
                config=types.EmbedContentConfig(
                    task_type=task_type,
                    output_dimensionality=self.dimensions,
                ),
            )

        except Exception as error:
            status_code = self._get_status_code(error)

            raise EmbeddingServiceError(
                "Gemini could not generate embeddings.",
                status_code=status_code,
            ) from error

        returned_embeddings = getattr(response, "embeddings", None)

        if returned_embeddings is None:
            raise EmbeddingServiceError(
                "Gemini returned no embeddings."
            )

        if len(returned_embeddings) != len(texts):
            raise EmbeddingServiceError(
                "Gemini returned an unexpected number of embeddings."
            )

        validated_embeddings = []

        for embedding in returned_embeddings:
            values = getattr(embedding, "values", None)

            if values is None or len(values) != self.dimensions:
                raise EmbeddingServiceError(
                    "Gemini returned an embedding with an invalid dimension."
                )

            try:
                vector = [float(value) for value in values]
            except (TypeError, ValueError) as error:
                raise EmbeddingServiceError(
                    "Gemini returned an invalid embedding vector."
                ) from error

            if not all(math.isfinite(value) for value in vector):
                raise EmbeddingServiceError(
                    "Embedding vectors cannot contain NaN or infinity."
                )

            validated_embeddings.append(vector)

        return validated_embeddings

    def embed_document(self, text: str) -> list[float]:
        """Generate an embedding for one document chunk."""

        return self.embed_documents([text])[0]

    def embed_query(self, text: str) -> list[float]:
        """Generate an embedding for a user search query."""

        self._validate_text(text)

        return self._embed_batch(
            [text],
            self.QUERY_TASK,
        )[0]

    def embed_documents(
        self,
        texts: list[str],
    ) -> list[list[float]]:
        """
        Generate embeddings for multiple document chunks.

        Large inputs are divided into smaller API batches.
        The returned vectors preserve the original input order.
        """

        if not isinstance(texts, list):
            raise TypeError("Document inputs must be provided as a list.")

        if not texts:
            return []

        for text in texts:
            self._validate_text(text)

        all_embeddings = []

        for start in range(0, len(texts), self.batch_size):
            batch = texts[start:start + self.batch_size]

            batch_embeddings = self._embed_batch(
                batch,
                self.DOCUMENT_TASK,
            )

            all_embeddings.extend(batch_embeddings)

        return all_embeddings

