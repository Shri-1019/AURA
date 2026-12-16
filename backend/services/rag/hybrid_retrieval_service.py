
class HybridRetrievalError(Exception):
    """Raised when hybrid retrieval fails."""


class HybridRetrievalService:
    """
    Combines semantic and keyword search using
    Reciprocal Rank Fusion (RRF).
    """

    DEFAULT_LIMIT = 5
    RRF_K = 60

    def __init__(self, vector_storage_service, embedding_service):
        if vector_storage_service is None:
            raise ValueError("Vector storage service is required.")

        if embedding_service is None:
            raise ValueError("Embedding service is required.")

        self.vector_storage = vector_storage_service
        self.embedding_service = embedding_service

    @staticmethod
    def _chunk_key(chunk: dict) -> tuple:
        """Create a unique key for a document chunk."""

        return (
            chunk["document_id"],
            chunk["chunk_index"],
        )

    def reciprocal_rank_fusion(
        self,
        semantic_results: list[dict],
        keyword_results: list[dict],
    ) -> list[dict]:
        """
        Combine ranked search results using the RRF formula.

        RRF score = sum(1 / (k + rank))
        """

        combined = {}

        for results in (semantic_results, keyword_results):
            for rank, chunk in enumerate(results, start=1):

                key = self._chunk_key(chunk)

                if key not in combined:
                    combined[key] = {
                        **chunk,
                        "rrf_score": 0.0,
                        "semantic_rank": None,
                        "keyword_rank": None,
                    }

                combined[key]["rrf_score"] += (
                    1.0 / (self.RRF_K + rank)
                )

                if results is semantic_results:
                    combined[key]["semantic_rank"] = rank
                else:
                    combined[key]["keyword_rank"] = rank

        return sorted(
            combined.values(),
            key=lambda item: (
                -item["rrf_score"],
                item["document_id"],
                item["chunk_index"],
            ),
        )

    def retrieve(
        self,
        query: str,
        limit: int = DEFAULT_LIMIT,
        document_id: int | None = None,
    ) -> list[dict]:
        """Perform semantic and keyword retrieval, then fuse results."""

        if not isinstance(query, str) or not query.strip():
            raise HybridRetrievalError("Search query cannot be empty.")

        if (
            isinstance(limit, bool)
            or not isinstance(limit, int)
            or limit < 1
        ):
            raise HybridRetrievalError(
                "Retrieval limit must be a positive integer."
            )

        if document_id is not None and (
            isinstance(document_id, bool)
            or not isinstance(document_id, int)
            or document_id < 1
        ):
            raise HybridRetrievalError("Invalid document ID.")

        try:
            query_embedding = self.embedding_service.embed_query(query)

            semantic_results = self.vector_storage.search_similar_chunks(
                query_embedding=query_embedding,
                limit=limit,
                document_id=document_id,
            )

            keyword_results = self.vector_storage.keyword_search(
                query=query,
                limit=limit,
                document_id=document_id,
            )

            fused_results = self.reciprocal_rank_fusion(
                semantic_results,
                keyword_results,
            )

            return [
                {
                    **chunk,
                    "retrieval_method": "hybrid",
                }
                for chunk in fused_results[:limit]
            ]

        except Exception as error:
            raise HybridRetrievalError(
                "Unable to perform hybrid document retrieval."
            ) from error
