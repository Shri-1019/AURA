
from __future__ import annotations

import logging
from typing import Any


logger = logging.getLogger(__name__)


class QueryEnhancementError(Exception):
    """Raised when query enhancement encounters an error."""


class QueryEnhancementService:
    """
    Enhances user questions for better document retrieval.

    If enhancement fails, the original query is returned.
    """

    PROMPT_TEMPLATE = """
You are a query enhancement component in an AI document retrieval system.

Rewrite the user's question into a clear, standalone search query
that will help retrieve relevant information from a knowledge base.

Rules:
1. Preserve the user's original intent.
2. Do not answer the question.
3. Do not introduce facts that are not provided.
4. Use conversation context only when it helps resolve ambiguity.
5. Keep the rewritten query concise.
6. Return only the rewritten query, without explanations or quotation marks.

Conversation context:
{context}

Original question:
{query}

Enhanced search query:
"""

    def __init__(self, gemini_service: Any):
        if gemini_service is None:
            raise ValueError("gemini_service is required.")

        self.gemini_service = gemini_service

    def enhance_query(
        self,
        query: str,
        conversation_context: str | None = None,
    ) -> str:
        if not isinstance(query, str) or not query.strip():
            raise ValueError("query must be a non-empty string.")

        original_query = query.strip()

        if conversation_context is not None and not isinstance(
            conversation_context, str
        ):
            raise ValueError("conversation_context must be a string or None.")

        context = (
            conversation_context.strip()
            if conversation_context
            else "No previous conversation context provided."
        )

        prompt = self.PROMPT_TEMPLATE.format(
            context=context,
            query=original_query,
        )

        try:
            enhanced_query = self.gemini_service.generate_response(prompt)

            if not isinstance(enhanced_query, str):
                logger.warning(
                    "Query enhancement returned a non-string response."
                )
                return original_query

            enhanced_query = enhanced_query.strip()

            if not enhanced_query:
                logger.warning(
                    "Query enhancement returned an empty response."
                )
                return original_query

            return enhanced_query

        except Exception:
            logger.exception(
                "Query enhancement failed. Using the original query."
            )
            return original_query
