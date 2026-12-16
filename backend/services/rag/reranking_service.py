
import math
import re
from collections import Counter


class RerankingServiceError(Exception):
    """Raised when document reranking fails."""


class RerankingService:
    """
    Reranks retrieved document chunks using lexical relevance.

    This is a lightweight baseline reranker, not a trained
    cross-encoder model.
    """

    STOP_WORDS = {
        "a", "an", "the", "is", "are", "was", "were",
        "what", "which", "who", "where", "when", "why",
        "how", "do", "does", "did", "can", "could",
        "would", "should", "will", "to", "of", "in",
        "on", "at", "for", "from", "by", "with",
        "and", "or", "but", "about", "as", "it",
        "this", "that", "these", "those", "me", "my",
        "your", "their", "please", "explain", "tell",
    }

    def __init__(self):
        pass

    @classmethod
    def _tokenize(cls, text: str) -> list[str]:
        """Convert text into normalized searchable tokens."""

        tokens = re.findall(r"\b[a-zA-Z0-9_]+\b", text.lower())

        return [
            token
            for token in tokens
            if token not in cls.STOP_WORDS
        ]

    @classmethod
    def _calculate_score(
        cls,
        query: str,
        chunk_text: str,
    ) -> float:
        """Calculate lexical relevance between a query and a chunk."""

        query_tokens = cls._tokenize(query)
        chunk_tokens = cls._tokenize(chunk_text)

        if not query_tokens or not chunk_tokens:
            return 0.0

        query_counts = Counter(query_tokens)
        chunk_counts = Counter(chunk_tokens)

        unique_query_tokens = set(query_tokens)

        matched_tokens = unique_query_tokens.intersection(
            chunk_counts.keys()
        )

        coverage = (
            len(matched_tokens) / len(unique_query_tokens)
        )

        total_query_terms = sum(query_counts.values())

        term_frequency = sum(
            min(query_counts[token], chunk_counts[token])
            for token in unique_query_tokens
        )

        term_match = term_frequency / total_query_terms

        phrase_bonus = (
            1.0 if query.lower().strip() in chunk_text.lower() else 0.0
        )

        score = (
            0.65 * coverage
            + 0.25 * term_match
            + 0.10 * phrase_bonus
        )

        return score

    def rerank(
        self,
        query: str,
        chunks: list[dict],
        top_k: int = 5,
    ) -> list[dict]:
        """Score and reorder retrieved chunks by query relevance."""

        if not isinstance(query, str) or not query.strip():
            raise RerankingServiceError(
                "Reranking query cannot be empty."
            )

        if not isinstance(chunks, list):
            raise RerankingServiceError(
                "Chunks must be provided as a list."
            )

        if (
            isinstance(top_k, bool)
            or not isinstance(top_k, int)
            or top_k < 1
        ):
            raise RerankingServiceError(
                "top_k must be a positive integer."
            )

        if not chunks:
            return []

        ranked_chunks = []

        for original_rank, chunk in enumerate(chunks):

            if not isinstance(chunk, dict):
                raise RerankingServiceError(
                    "Every chunk must be a dictionary."
                )

            chunk_text = chunk.get("text")

            if not isinstance(chunk_text, str):
                raise RerankingServiceError(
                    "Every chunk must contain text."
                )

            relevance_score = self._calculate_score(
                query,
                chunk_text,
            )

            ranked_chunks.append({
                **chunk,
                "rerank_score": relevance_score,
                "original_rank": original_rank + 1,
            })

        ranked_chunks.sort(
            key=lambda item: (
                -item["rerank_score"],
                item["original_rank"],
            )
        )

        return ranked_chunks[:top_k]
