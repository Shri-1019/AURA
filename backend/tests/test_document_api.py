
from datetime import datetime, timezone
from unittest.mock import Mock

import pytest
from fastapi.testclient import TestClient

import main
from services.rag.dependencies import (
    get_document_service,
    get_rag_pipeline,
)
from services.rag.rag_pipeline import RAGPipelineError


@pytest.fixture
def mock_document_service():
    service = Mock()
    service.ingest_document.return_value = {
        "document_id": 101,
        "file_name": "aura_test.txt",
        "file_type": "txt",
        "character_count": 33,
        "page_count": None,
        "chunk_count": 1,
        "embedding_model": "gemini-embedding-001",
        "embedding_dimensions": 768,
    }

    service.vector_storage_service.list_documents.return_value = [
        {
            "id": 101,
            "file_name": "aura_test.txt",
            "file_type": "txt",
            "character_count": 33,
            "page_count": None,
            "metadata": {"source": "upload"},
            "created_at": datetime(2026, 12, 16, tzinfo=timezone.utc),
        }
    ]

    service.vector_storage_service.get_document.return_value = {
        "id": 101,
        "file_name": "aura_test.txt",
    }

    return service


@pytest.fixture
def mock_rag_pipeline():
    pipeline = Mock()

    pipeline.answer_question.return_value = {
        "original_question": "What is AURA?",
        "answer": "AURA is an advanced AI platform [S1].",
        "sources": [
            {
                "source_id": "S1",
                "document_id": 101,
                "file_name": "aura_test.txt",
                "chunk_index": 0,
                "text": "AURA is an advanced AI platform.",
            }
        ],
        "citations": [
            {
                "citation": "S1",
                "document_id": 101,
                "file_name": "aura_test.txt",
            }
        ],
        "retrieved_count": 1,
    }

    return pipeline


@pytest.fixture
def client(mock_document_service, mock_rag_pipeline):
    main.app.dependency_overrides[get_document_service] = (
        lambda: mock_document_service
    )
    main.app.dependency_overrides[get_rag_pipeline] = (
        lambda: mock_rag_pipeline
    )

    with TestClient(main.app) as test_client:
        yield test_client

    main.app.dependency_overrides.clear()


def test_document_upload_success(client, mock_document_service):
    response = client.post(
        "/api/documents/upload",
        files={
            "file": (
                "aura_test.txt",
                b"AURA is an advanced AI platform.",
                "text/plain",
            )
        },
    )

    assert response.status_code == 200

    data = response.json()

    assert data["success"] is True
    assert data["document_id"] == 101
    assert data["file_name"] == "aura_test.txt"
    assert data["chunk_count"] == 1

    mock_document_service.ingest_document.assert_called_once()


def test_list_documents_success(client):
    response = client.get("/api/documents")

    assert response.status_code == 200

    data = response.json()

    assert data["success"] is True
    assert data["total_documents"] == 1
    assert data["documents"][0]["id"] == 101
    assert data["documents"][0]["file_name"] == "aura_test.txt"
    assert data["documents"][0]["created_at"] is not None


def test_document_question_success(client, mock_rag_pipeline):
    response = client.post(
        "/api/documents/101/ask",
        json={"question": "What is AURA?"},
    )

    assert response.status_code == 200

    data = response.json()

    assert data["success"] is True
    assert data["document_id"] == 101
    assert data["file_name"] == "aura_test.txt"
    assert data["answer"] == "AURA is an advanced AI platform [S1]."
    assert data["retrieved_count"] == 1
    assert data["sources"][0]["source_id"] == "S1"
    assert data["citations"][0]["citation"] == "S1"

    mock_rag_pipeline.answer_question.assert_called_once()


def test_document_not_found(client, mock_document_service, mock_rag_pipeline):
    mock_document_service.vector_storage_service.get_document.return_value = None

    response = client.post(
        "/api/documents/999/ask",
        json={"question": "What is AURA?"},
    )

    assert response.status_code == 404
    assert response.json()["detail"] == "Document not found."

    mock_rag_pipeline.answer_question.assert_not_called()


def test_empty_question_validation(client):
    response = client.post(
        "/api/documents/101/ask",
        json={"question": ""},
    )

    assert response.status_code == 422


def test_rag_pipeline_failure(client, mock_rag_pipeline):
    mock_rag_pipeline.answer_question.side_effect = RAGPipelineError(
        "Simulated RAG pipeline failure"
    )

    response = client.post(
        "/api/documents/101/ask",
        json={"question": "What is AURA?"},
    )

    assert response.status_code == 502
    assert "could not generate an answer" in response.json()["detail"].lower()

    mock_rag_pipeline.answer_question.assert_called_once()
