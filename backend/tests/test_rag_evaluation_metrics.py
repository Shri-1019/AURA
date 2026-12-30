import pytest
from services.rag.evaluation import citation_metrics, ndcg_at_k, precision_at_k, recall_at_k, reciprocal_rank

def c(doc, idx): return {"document_id": doc, "chunk_index": idx}

def test_precision_denominator_is_k():
    assert precision_at_k([c(1, 1), c(1, 2)], {(1, 1)}, 5) == pytest.approx(0.2)

def test_recall():
    assert recall_at_k([c(1, 1)], {(1, 1), (1, 2)}, 5) == pytest.approx(0.5)

def test_mrr():
    assert reciprocal_rank([c(2, 1), c(1, 2)], {(1, 2)}) == pytest.approx(0.5)

def test_mrr_no_relevant_result():
    assert reciprocal_rank([c(2, 1)], {(1, 2)}) == 0.0

def test_ndcg_perfect():
    assert ndcg_at_k([c(1, 1), c(1, 2)], {(1, 1), (1, 2)}, 5) == pytest.approx(1.0)

def test_invalid_citation():
    result = citation_metrics("Claim [S1]. Other [S9].", ["S1", "S2"])
    assert result["invalid_citation_count"] == 1
    assert result["citation_validity"] == pytest.approx(0.5)
