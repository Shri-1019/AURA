
from unittest.mock import Mock

import pytest

from services.rag.rag_pipeline import (
    RAGPipeline,
    RAGPipelineError,
)


@pytest.fixture
def dependencies():
    query = Mock()
    retrieval = Mock()
    reranking = Mock()
    gemini = Mock()

    query.enhance_query.return_value = "enhanced question"

    chunks = [
        {
            "document_id": 1,
            "file_name": "guide.pdf",
            "chunk_index": 0,
            "text": "PostgreSQL stores AURA document embeddings.",
            "start_char": 0,
            "end_char": 50,
        }
    ]

    retrieval.retrieve.return_value = chunks
    reranking.rerank.return_value = chunks
    gemini.generate_response.return_value = (
        "AURA uses PostgreSQL to store document embeddings. [S1]"
    )

    return query, retrieval, reranking, gemini


@pytest.fixture
def pipeline(dependencies):
    return RAGPipeline(*dependencies)


# ---------------------------------------------------------
# Original RAG pipeline tests
# ---------------------------------------------------------

def test_successful_question_answering(pipeline, dependencies):
    result = pipeline.answer_question("Where are embeddings stored?")

    assert "PostgreSQL" in result["answer"]
    assert len(result["sources"]) == 1
    assert result["sources"][0]["file_name"] == "guide.pdf"


def test_query_enhancement_receives_original_question(
    pipeline, dependencies
):
    pipeline.answer_question("Where are embeddings stored?")

    dependencies[0].enhance_query.assert_called_once_with(
        "Where are embeddings stored?",
        conversation_context=None,
    )


def test_retrieval_uses_enhanced_query(pipeline, dependencies):
    pipeline.answer_question("Where are embeddings stored?")

    dependencies[1].retrieve.assert_called_once_with(
        "enhanced question",
        limit=10,
        document_id=None,
    )


def test_reranking_receives_retrieved_chunks(pipeline, dependencies):
    pipeline.answer_question("Where are embeddings stored?")

    dependencies[2].rerank.assert_called_once()


def test_answer_generation_uses_original_question(
    pipeline, dependencies
):
    pipeline.answer_question("Where are embeddings stored?")

    prompt = dependencies[3].generate_response.call_args.args[0]

    assert "Where are embeddings stored?" in prompt


def test_returns_no_sources_when_nothing_is_retrieved(
    pipeline, dependencies
):
    dependencies[1].retrieve.return_value = []

    result = pipeline.answer_question("Unknown question")

    assert result["sources"] == []
    assert result["retrieved_count"] == 0
    dependencies[3].generate_response.assert_not_called()


def test_handles_empty_context(pipeline, dependencies):
    empty_chunks = [
        {
            "document_id": 1,
            "file_name": "empty.pdf",
            "chunk_index": 0,
            "text": " ",
        }
    ]

    dependencies[1].retrieve.return_value = empty_chunks
    dependencies[2].rerank.return_value = empty_chunks

    result = pipeline.answer_question("What is inside?")

    assert result["sources"] == []
    dependencies[3].generate_response.assert_not_called()


def test_passes_document_filter(pipeline, dependencies):
    pipeline.answer_question("Question", document_id=5)

    dependencies[1].retrieve.assert_called_once_with(
        "enhanced question",
        limit=10,
        document_id=5,
    )


def test_passes_conversation_context(pipeline, dependencies):
    pipeline.answer_question(
        "What about it?",
        conversation_context="We are discussing PostgreSQL.",
    )

    dependencies[0].enhance_query.assert_called_once_with(
        "What about it?",
        conversation_context="We are discussing PostgreSQL.",
    )


def test_rejects_empty_question(pipeline):
    with pytest.raises(ValueError):
        pipeline.answer_question("  ")


@pytest.mark.parametrize("document_id", [0, -1, "1", True])
def test_rejects_invalid_document_id(pipeline, document_id):
    with pytest.raises(ValueError):
        pipeline.answer_question(
            "Question",
            document_id=document_id,
        )


@pytest.mark.parametrize("limit", [0, -1, "5", True])
def test_rejects_invalid_retrieval_limit(pipeline, limit):
    with pytest.raises(ValueError):
        pipeline.answer_question(
            "Question",
            retrieval_limit=limit,
        )


@pytest.mark.parametrize("top_k", [0, -1, "5", True])
def test_rejects_invalid_top_k(pipeline, top_k):
    with pytest.raises(ValueError):
        pipeline.answer_question(
            "Question",
            top_k=top_k,
        )


def test_raises_error_when_retrieval_fails(pipeline, dependencies):
    dependencies[1].retrieve.side_effect = RuntimeError("Database error")

    with pytest.raises(RAGPipelineError):
        pipeline.answer_question("Question")


def test_raises_error_when_answer_generation_fails(
    pipeline, dependencies
):
    dependencies[3].generate_response.side_effect = RuntimeError(
        "Gemini unavailable"
    )

    with pytest.raises(RAGPipelineError):
        pipeline.answer_question("Question")


def test_falls_back_to_original_query(pipeline, dependencies):
    dependencies[0].enhance_query.return_value = ""

    pipeline.answer_question("Original question")

    dependencies[1].retrieve.assert_called_once_with(
        "Original question",
        limit=10,
        document_id=None,
    )


def test_rejects_invalid_retrieval_response(pipeline, dependencies):
    dependencies[1].retrieve.return_value = None

    with pytest.raises(RAGPipelineError):
        pipeline.answer_question("Question")


def test_rejects_invalid_reranking_response(pipeline, dependencies):
    dependencies[2].rerank.return_value = None

    with pytest.raises(RAGPipelineError):
        pipeline.answer_question("Question")


def test_rejects_empty_answer(pipeline, dependencies):
    dependencies[3].generate_response.return_value = " "

    with pytest.raises(RAGPipelineError):
        pipeline.answer_question("Question")


def test_limits_context_size(pipeline, dependencies):
    dependencies[1].retrieve.return_value = [
        {
            "document_id": 1,
            "file_name": "large.txt",
            "chunk_index": 0,
            "text": "A" * 15000,
            "start_char": 0,
            "end_char": 15000,
        }
    ]

    dependencies[2].rerank.return_value = (
        dependencies[1].retrieve.return_value
    )

    pipeline.answer_question("Question")

    prompt = dependencies[3].generate_response.call_args.args[0]

    assert len(prompt) < 15000


def test_constructor_rejects_missing_dependency(dependencies):
    with pytest.raises(ValueError):
        RAGPipeline(None, *dependencies[1:])


# ---------------------------------------------------------
# Citation tests
# ---------------------------------------------------------

def test_context_contains_source_labels(pipeline, dependencies):
    pipeline.answer_question("Where are embeddings stored?")

    prompt = dependencies[3].generate_response.call_args.args[0]

    assert "[S1:" in prompt


def test_returns_valid_citations(pipeline, dependencies):
    dependencies[3].generate_response.return_value = (
        "AURA uses PostgreSQL for embeddings. [S1]"
    )

    result = pipeline.answer_question("Where are embeddings stored?")

    assert "[S1]" in result["answer"]
    assert len(result["citations"]) == 1
    assert result["citations"][0]["source_id"] == "S1"
    assert result["citations"][0]["file_name"] == "guide.pdf"


def test_removes_unsupported_citations(pipeline, dependencies):
    dependencies[3].generate_response.return_value = (
        "AURA uses PostgreSQL. [S1] It uses another database. [S99]"
    )

    result = pipeline.answer_question("Where are embeddings stored?")

    assert "[S1]" in result["answer"]
    assert "[S99]" not in result["answer"]
    assert len(result["citations"]) == 1


def test_returns_multiple_citations(pipeline, dependencies):
    chunks = [
        {
            "document_id": 1,
            "file_name": "guide.pdf",
            "chunk_index": 0,
            "text": "AURA uses PostgreSQL.",
            "start_char": 0,
            "end_char": 22,
        },
        {
            "document_id": 2,
            "file_name": "architecture.pdf",
            "chunk_index": 1,
            "text": "PostgreSQL stores embeddings.",
            "start_char": 20,
            "end_char": 49,
        },
    ]

    dependencies[1].retrieve.return_value = chunks
    dependencies[2].rerank.return_value = chunks
    dependencies[3].generate_response.return_value = (
        "AURA uses PostgreSQL [S1]. "
        "It stores embeddings there [S2]."
    )

    result = pipeline.answer_question("Where are embeddings stored?")

    assert len(result["sources"]) == 2
    assert len(result["citations"]) == 2
    assert result["citations"][0]["source_id"] == "S1"
    assert result["citations"][1]["source_id"] == "S2"


def test_duplicate_citations_are_returned_once(pipeline, dependencies):
    dependencies[3].generate_response.return_value = (
        "AURA uses PostgreSQL [S1]. "
        "PostgreSQL stores embeddings [S1]."
    )

    result = pipeline.answer_question("Where are embeddings stored?")

    assert result["answer"].count("[S1]") == 2
    assert len(result["citations"]) == 1


def test_answer_without_citations_returns_empty_citation_list(
    pipeline, dependencies
):
    dependencies[3].generate_response.return_value = (
        "The available documents do not provide enough information."
    )

    result = pipeline.answer_question("Unknown question")

    assert result["citations"] == []
    assert result["sources"]
