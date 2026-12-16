
import pytest

from services.rag.reranking_service import (
    RerankingService,
    RerankingServiceError,
)


@pytest.fixture
def reranker():
    return RerankingService()


def test_rerank_returns_most_relevant_chunk_first(reranker):
    chunks = [
        {"text": "The weather is sunny today."},
        {"text": "AURA is an advanced autonomous AI platform."},
        {"text": "Python is a programming language."},
    ]

    results = reranker.rerank(
        "What is AURA?",
        chunks,
        top_k=3,
    )

    assert "AURA" in results[0]["text"]


def test_rerank_adds_relevance_scores(reranker):
    chunks = [{"text": "AURA is an AI platform."}]

    results = reranker.rerank("AURA AI", chunks)

    assert "rerank_score" in results[0]
    assert 0 <= results[0]["rerank_score"] <= 1


def test_rerank_preserves_original_chunk_fields(reranker):
    chunks = [
        {
            "document_id": 10,
            "chunk_index": 2,
            "file_name": "sample.pdf",
            "text": "AURA is an AI platform.",
        }
    ]

    results = reranker.rerank("AURA", chunks)

    assert results[0]["document_id"] == 10
    assert results[0]["chunk_index"] == 2
    assert results[0]["file_name"] == "sample.pdf"


def test_rerank_respects_top_k(reranker):
    chunks = [
        {"text": "AURA AI platform"},
        {"text": "Python programming"},
        {"text": "Database management"},
    ]

    results = reranker.rerank("AURA", chunks, top_k=2)

    assert len(results) == 2


def test_rerank_returns_empty_list(reranker):
    assert reranker.rerank("AURA", []) == []


@pytest.mark.parametrize("query", ["", "   ", None, 123])
def test_rerank_rejects_invalid_query(reranker, query):
    with pytest.raises(RerankingServiceError):
        reranker.rerank(query, [{"text": "AURA"}])


@pytest.mark.parametrize("top_k", [0, -1, True, 1.5])
def test_rerank_rejects_invalid_top_k(reranker, top_k):
    with pytest.raises(RerankingServiceError):
        reranker.rerank("AURA", [{"text": "AURA"}], top_k=top_k)


def test_rerank_rejects_invalid_chunks(reranker):
    with pytest.raises(RerankingServiceError):
        reranker.rerank("AURA", "not a list")


def test_rerank_rejects_invalid_chunk_entry(reranker):
    with pytest.raises(RerankingServiceError):
        reranker.rerank("AURA", ["invalid chunk"])


def test_rerank_rejects_missing_chunk_text(reranker):
    with pytest.raises(RerankingServiceError):
        reranker.rerank("AURA", [{"document_id": 1}])


def test_rerank_preserves_original_order_on_ties(reranker):
    chunks = [
        {"text": "Python programming"},
        {"text": "Java programming"},
    ]

    results = reranker.rerank("unrelated topic", chunks)

    assert results[0]["text"] == "Python programming"
    assert results[1]["text"] == "Java programming"


def test_rerank_handles_case_insensitive_matching(reranker):
    chunks = [{"text": "AURA IS AN AI PLATFORM"}]

    results = reranker.rerank("aura ai", chunks)

    assert results[0]["rerank_score"] > 0


def test_rerank_handles_empty_query_tokens(reranker):
    chunks = [{"text": "AURA is an AI platform."}]

    results = reranker.rerank("the is a", chunks)

    assert results[0]["rerank_score"] == 0.0
