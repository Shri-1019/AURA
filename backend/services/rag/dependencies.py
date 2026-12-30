
from functools import lru_cache

from services.rag.retrieval_service import RetrievalService
from services.database_service import DatabaseService

from services.rag.document_loader import DocumentLoader
from services.rag.chunking_service import ChunkingService
from services.rag.embedding_service import EmbeddingService
from services.rag.vector_storage_service import VectorStorageService
from services.rag.document_service import DocumentService

from services.rag.query_enhancement_service import (
    QueryEnhancementService,
)
from services.rag.hybrid_retrieval_service import (
    HybridRetrievalService,
)
from services.rag.reranking_service import RerankingService
from services.rag.rag_pipeline import RAGPipeline


@lru_cache(maxsize=1)
def _get_rag_components() -> dict:
    """
    Initialize and reuse shared RAG components.

    Reuses the existing application Gemini client and exposes
    individual retrieval components for evaluation.
    """

    from main import orchestrator

    gemini_service = orchestrator.gemini_service

    database_service = DatabaseService()

    # Document ingestion components.
    document_loader = DocumentLoader()
    chunking_service = ChunkingService()

    # Embedding generation.
    embedding_service = EmbeddingService(
        client=gemini_service.client,
    )

    # PostgreSQL vector storage.
    vector_storage_service = VectorStorageService(
        database_service=database_service,
    )

    # Document ingestion service.
    document_service = DocumentService(
        document_loader=document_loader,
        chunking_service=chunking_service,
        embedding_service=embedding_service,
        vector_storage_service=vector_storage_service,
    )

    # Semantic-only retrieval.
    semantic_retrieval_service = RetrievalService(
        embedding_service=embedding_service,
        vector_storage_service=vector_storage_service,
    )

    # Query enhancement.
    query_enhancement_service = QueryEnhancementService(
        gemini_service=gemini_service,
    )

    # Hybrid semantic and keyword retrieval.
    hybrid_retrieval_service = HybridRetrievalService(
        vector_storage_service=vector_storage_service,
        embedding_service=embedding_service,
    )

    # Result reranking.
    reranking_service = RerankingService()

    # Complete RAG question-answering pipeline.
    rag_pipeline = RAGPipeline(
        query_enhancement_service=query_enhancement_service,
        hybrid_retrieval_service=hybrid_retrieval_service,
        reranking_service=reranking_service,
        gemini_service=gemini_service,
    )

    return {
        # Existing application services.
        "document_service": document_service,
        "vector_storage_service": vector_storage_service,
        "rag_pipeline": rag_pipeline,

        # Components exposed for RAG evaluation.
        "embedding_service": embedding_service,
        "semantic_retrieval_service": semantic_retrieval_service,
        "hybrid_retrieval_service": hybrid_retrieval_service,
        "reranking_service": reranking_service,
    }


def get_document_service() -> DocumentService:
    """Return the shared document ingestion service."""

    return _get_rag_components()["document_service"]


def get_rag_pipeline() -> RAGPipeline:
    """Return the shared RAG question-answering pipeline."""

    return _get_rag_components()["rag_pipeline"]


def get_semantic_retrieval_service() -> RetrievalService:
    """Return the semantic-only retrieval service."""

    return _get_rag_components()["semantic_retrieval_service"]


def get_hybrid_retrieval_service() -> HybridRetrievalService:
    """Return the hybrid retrieval service."""

    return _get_rag_components()["hybrid_retrieval_service"]


def get_reranking_service() -> RerankingService:
    """Return the reranking service."""

    return _get_rag_components()["reranking_service"]
