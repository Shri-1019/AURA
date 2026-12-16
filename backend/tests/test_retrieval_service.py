
import pytest
from unittest.mock import Mock

from services.rag.retrieval_service import (
    RetrievalService,
    RetrievalServiceError,
)


@pytest.fixture
def services():
    embedding = Mock()
    storage = Mock()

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

    return embedding, storage


def test_retrieve_returns_semantic_results(services):
    embedding, storage = services
    retrieval = RetrievalService(embedding, storage)

    results = retrieval.retrieve("What is AURA?")

    embedding.embed_query.assert_called_once_with("What is AURA?")
    storage.search_similar_chunks.assert_called_once_with(
        query_embedding=[0.1] * 768,
        limit=5,
        document_id=None,
    )

    assert len(results) == 1
    assert results[0]["file_name"] == "sample.pdf"
    assert results[0]["retrieval_method"] == "semantic"


def test_retrieve_passes_document_filter(services):
    embedding, storage = services
    retrieval = RetrievalService(embedding, storage)

    retrieval.retrieve("What is AURA?", document_id=10)

    assert storage.search_similar_chunks.call_args.kwargs["document_id"] == 10


@pytest.mark.parametrize("query", ["", "   ", None, 123])
def test_retrieve_rejects_invalid_query(services, query):
    embedding, storage = services
    retrieval = RetrievalService(embedding, storage)

    with pytest.raises(RetrievalServiceError):
        retrieval.retrieve(query)

    embedding.embed_query.assert_not_called()


@pytest.mark.parametrize("limit", [0, -1, True, 1.5])
def test_retrieve_rejects_invalid_limit(services, limit):
    embedding, storage = services
    retrieval = RetrievalService(embedding, storage)

    with pytest.raises(RetrievalServiceError):
        retrieval.retrieve("What is AURA?", limit=limit)

    embedding.embed_query.assert_not_called()


@pytest.mark.parametrize("document_id", [0, -1, True, "10"])
def test_retrieve_rejects_invalid_document_id(services, document_id):
    embedding, storage = services
    retrieval = RetrievalService(embedding, storage)

    with pytest.raises(RetrievalServiceError):
        retrieval.retrieve("What is AURA?", document_id=document_id)

    embedding.embed_query.assert_not_called()


def test_retrieve_wraps_embedding_errors(services):
    embedding, storage = services
    embedding.embed_query.side_effect = RuntimeError("Embedding failed")

    retrieval = RetrievalService(embedding, storage)

    with pytest.raises(RetrievalServiceError):
        retrieval.retrieve("What is AURA?")


def test_retrieve_wraps_storage_errors(services):
    embedding, storage = services
    storage.search_similar_chunks.side_effect = RuntimeError("Database failed")

    retrieval = RetrievalService(embedding, storage)

    with pytest.raises(RetrievalServiceError):
        retrieval.retrieve("What is AURA?")


def test_retrieve_returns_empty_results(services):
    embedding, storage = services
    storage.search_similar_chunks.return_value = []

    retrieval = RetrievalService(embedding, storage)

    assert retrieval.retrieve("Unknown topic") == []


def test_constructor_rejects_missing_services():
    with pytest.raises(ValueError):
        RetrievalService(None, Mock())

    with pytest.raises(ValueError):
        RetrievalService(Mock(), None)

