
import pytest
from unittest.mock import Mock

from services.rag.hybrid_retrieval_service import (
    HybridRetrievalError,
    HybridRetrievalService,
)


@pytest.fixture
def services():
    storage = Mock()
    embedding = Mock()

    embedding.embed_query.return_value = [0.1] * 768

    storage.search_similar_chunks.return_value = [
        {
            "document_id": 1,
            "file_name": "sample.pdf",
            "chunk_index": 0,
            "text": "AURA is an AI platform.",
            "start_char": 0,
            "end_char": 25,
            "similarity": 0.95,
        }
    ]

    storage.keyword_search.return_value = [
        {
            "document_id": 1,
            "file_name": "sample.pdf",
            "chunk_index": 0,
            "text": "AURA is an AI platform.",
            "start_char": 0,
            "end_char": 25,
            "keyword_score": 0.8,
        }
    ]

    return storage, embedding


def test_constructor_rejects_missing_services():
    with pytest.raises(ValueError):
        HybridRetrievalService(None, Mock())

    with pytest.raises(ValueError):
        HybridRetrievalService(Mock(), None)


def test_rrf_combines_matching_chunks(services):
    storage, embedding = services
    service = HybridRetrievalService(storage, embedding)

    semantic = [
        {
            "document_id": 1,
            "chunk_index": 0,
            "text": "AURA is an AI platform.",
        }
    ]

    keyword = [
        {
            "document_id": 1,
            "chunk_index": 0,
            "text": "AURA is an AI platform.",
        }
    ]

    results = service.reciprocal_rank_fusion(semantic, keyword)

    assert len(results) == 1
    assert results[0]["semantic_rank"] == 1
    assert results[0]["keyword_rank"] == 1
    assert results[0]["rrf_score"] == pytest.approx(2 / 61)


def test_rrf_ranks_common_results_higher():
    service = HybridRetrievalService(Mock(), Mock())

    semantic = [
        {"document_id": 1, "chunk_index": 0},
        {"document_id": 1, "chunk_index": 1},
    ]

    keyword = [
        {"document_id": 1, "chunk_index": 1},
        {"document_id": 1, "chunk_index": 0},
    ]

    results = service.reciprocal_rank_fusion(semantic, keyword)

    assert results[0]["rrf_score"] == pytest.approx(1 / 61 + 1 / 62)
    assert results[1]["rrf_score"] == pytest.approx(1 / 62 + 1 / 61)


def test_rrf_handles_different_results():
    service = HybridRetrievalService(Mock(), Mock())

    semantic = [
        {"document_id": 1, "chunk_index": 0},
    ]

    keyword = [
        {"document_id": 2, "chunk_index": 0},
    ]

    results = service.reciprocal_rank_fusion(semantic, keyword)

    assert len(results) == 2


def test_rrf_handles_empty_results():
    service = HybridRetrievalService(Mock(), Mock())

    results = service.reciprocal_rank_fusion([], [])

    assert results == []


def test_retrieve_combines_both_search_methods(services):
    storage, embedding = services
    service = HybridRetrievalService(storage, embedding)

    results = service.retrieve("What is AURA?")

    embedding.embed_query.assert_called_once_with("What is AURA?")

    storage.search_similar_chunks.assert_called_once()
    storage.keyword_search.assert_called_once()

    assert len(results) == 1
    assert results[0]["retrieval_method"] == "hybrid"
    assert results[0]["semantic_rank"] == 1
    assert results[0]["keyword_rank"] == 1


def test_retrieve_passes_document_filter(services):
    storage, embedding = services
    service = HybridRetrievalService(storage, embedding)

    service.retrieve("AURA", document_id=10)

    assert storage.search_similar_chunks.call_args.kwargs["document_id"] == 10
    assert storage.keyword_search.call_args.kwargs["document_id"] == 10


@pytest.mark.parametrize("query", ["", "   ", None, 123])
def test_retrieve_rejects_invalid_query(services, query):
    storage, embedding = services
    service = HybridRetrievalService(storage, embedding)

    with pytest.raises(HybridRetrievalError):
        service.retrieve(query)

    embedding.embed_query.assert_not_called()


@pytest.mark.parametrize("limit", [0, -1, True, 1.5])
def test_retrieve_rejects_invalid_limit(services, limit):
    storage, embedding = services
    service = HybridRetrievalService(storage, embedding)

    with pytest.raises(HybridRetrievalError):
        service.retrieve("AURA", limit=limit)

    embedding.embed_query.assert_not_called()


@pytest.mark.parametrize("document_id", [0, -1, True, "10"])
def test_retrieve_rejects_invalid_document_id(services, document_id):
    storage, embedding = services
    service = HybridRetrievalService(storage, embedding)

    with pytest.raises(HybridRetrievalError):
        service.retrieve("AURA", document_id=document_id)

    embedding.embed_query.assert_not_called()


def test_retrieve_wraps_embedding_errors(services):
    storage, embedding = services
    embedding.embed_query.side_effect = RuntimeError("Embedding failed")

    service = HybridRetrievalService(storage, embedding)

    with pytest.raises(HybridRetrievalError):
        service.retrieve("AURA")


def test_retrieve_wraps_semantic_search_errors(services):
    storage, embedding = services
    storage.search_similar_chunks.side_effect = RuntimeError("Search failed")

    service = HybridRetrievalService(storage, embedding)

    with pytest.raises(HybridRetrievalError):
        service.retrieve("AURA")


def test_retrieve_wraps_keyword_search_errors(services):
    storage, embedding = services
    storage.keyword_search.side_effect = RuntimeError("Search failed")

    service = HybridRetrievalService(storage, embedding)

    with pytest.raises(HybridRetrievalError):
        service.retrieve("AURA")


def test_retrieve_returns_empty_results(services):
    storage, embedding = services
    storage.search_similar_chunks.return_value = []
    storage.keyword_search.return_value = []

    service = HybridRetrievalService(storage, embedding)

    assert service.retrieve("Unknown topic") == []
