
class RetrievalServiceError(Exception):
    """Raised when document retrieval fails."""


class RetrievalService:
    """Retrieves relevant document chunks using semantic similarity."""

    def __init__(self, embedding_service, vector_storage_service):
        if embedding_service is None:
            raise ValueError("Embedding service is required.")

        if vector_storage_service is None:
            raise ValueError("Vector storage service is required.")

        self.embedding_service = embedding_service
        self.vector_storage = vector_storage_service

    def retrieve(
        self,
        query: str,
        limit: int = 5,
        document_id: int | None = None,
    ) -> list[dict]:
        """Generate a query embedding and retrieve relevant chunks."""

        if not isinstance(query, str) or not query.strip():
            raise RetrievalServiceError("Search query cannot be empty.")

        if isinstance(limit, bool) or not isinstance(limit, int) or limit < 1:
            raise RetrievalServiceError(
                "Retrieval limit must be a positive integer."
            )

        if document_id is not None and (
            isinstance(document_id, bool)
            or not isinstance(document_id, int)
            or document_id < 1
        ):
            raise RetrievalServiceError("Invalid document ID.")

        try:
            query_embedding = self.embedding_service.embed_query(query)

            results = self.vector_storage.search_similar_chunks(
                query_embedding=query_embedding,
                limit=limit,
                document_id=document_id,
            )

            return [
                {
                    **chunk,
                    "retrieval_method": "semantic",
                }
                for chunk in results
            ]

        except Exception as error:
            raise RetrievalServiceError(
                "Unable to retrieve relevant document chunks."
            ) from error
