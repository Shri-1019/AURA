
import pytest

from unittest.mock import Mock

from services.rag.document_service import (
    DocumentService,
    DocumentServiceError,
)
from services.rag.document_loader import DocumentLoadError
from services.rag.embedding_service import EmbeddingServiceError
from services.rag.vector_storage_service import VectorStorageError


@pytest.fixture
def mock_document_loader():
    loader = Mock()

    loader.load_document.return_value = {
        "file_name": "aura_test.txt",
        "file_type": "txt",
        "text": "AURA is an advanced AI platform.",
        "character_count": 33,
        "page_count": None,
    }

    return loader


@pytest.fixture
def mock_chunking_service():
    chunker = Mock()

    chunker.chunk_text.return_value = [
        {
            "chunk_id": "aura_test.txt:0",
            "chunk_index": 0,
            "text": "AURA is an advanced AI platform.",
            "start_char": 0,
            "end_char": 33,
            "metadata": {"file_name": "aura_test.txt"},
        }
    ]

    return chunker


@pytest.fixture
def mock_embedding_service():
    embedding = Mock()
    embedding.model = "gemini-embedding-001"
    embedding.dimensions = 768
    embedding.embed_documents.return_value = [[0.1] * 768]

    return embedding


@pytest.fixture
def mock_vector_storage():
    storage = Mock()
    storage.store_document.return_value = 101
    return storage


@pytest.fixture
def document_service(
    mock_document_loader,
    mock_chunking_service,
    mock_embedding_service,
    mock_vector_storage,
):
    return DocumentService(
        document_loader=mock_document_loader,
        chunking_service=mock_chunking_service,
        embedding_service=mock_embedding_service,
        vector_storage_service=mock_vector_storage,
    )


def test_ingest_document_success(
    document_service,
    mock_document_loader,
    mock_chunking_service,
    mock_embedding_service,
    mock_vector_storage,
):
    result = document_service.ingest_document(
        file_name="aura_test.txt",
        file_content=b"AURA is an advanced AI platform.",
    )

    assert result["document_id"] == 101
    assert result["file_name"] == "aura_test.txt"
    assert result["file_type"] == "txt"
    assert result["chunk_count"] == 1
    assert result["embedding_model"] == "gemini-embedding-001"
    assert result["embedding_dimensions"] == 768

    mock_document_loader.load_document.assert_called_once()
    mock_chunking_service.chunk_text.assert_called_once()
    mock_embedding_service.embed_documents.assert_called_once()
    mock_vector_storage.store_document.assert_called_once()


def test_ingest_document_passes_cleaned_text_to_chunker(
    document_service,
    mock_chunking_service,
):
    document_service.ingest_document(
        "aura_test.txt",
        b"sample content",
    )

    args = mock_chunking_service.chunk_text.call_args.kwargs

    assert args["text"] == "AURA is an advanced AI platform."


def test_ingest_document_passes_chunks_to_embedding_service(
    document_service,
    mock_embedding_service,
):
    document_service.ingest_document(
        "aura_test.txt",
        b"sample content",
    )

    mock_embedding_service.embed_documents.assert_called_once_with(
        ["AURA is an advanced AI platform."]
    )


def test_ingest_document_stores_correct_embedding_model(
    document_service,
    mock_vector_storage,
):
    document_service.ingest_document(
        "aura_test.txt",
        b"sample content",
    )

    kwargs = mock_vector_storage.store_document.call_args.kwargs

    assert kwargs["embedding_model"] == "gemini-embedding-001"


def test_ingest_document_rejects_empty_cleaned_text(
    document_service,
    mock_document_loader,
    mock_chunking_service,
):
    mock_document_loader.load_document.return_value["text"] = "   "

    with pytest.raises(DocumentServiceError):
        document_service.ingest_document(
            "empty.txt",
            b"content",
        )

    mock_chunking_service.chunk_text.assert_not_called()


def test_ingest_document_rejects_empty_chunks(
    document_service,
    mock_chunking_service,
    mock_embedding_service,
):
    mock_chunking_service.chunk_text.return_value = []

    with pytest.raises(DocumentServiceError):
        document_service.ingest_document(
            "aura_test.txt",
            b"content",
        )

    mock_embedding_service.embed_documents.assert_not_called()


def test_ingest_document_propagates_document_load_error(
    document_service,
    mock_document_loader,
):
    mock_document_loader.load_document.side_effect = (
        DocumentLoadError("Unsupported file format.")
    )

    with pytest.raises(DocumentLoadError):
        document_service.ingest_document(
            "invalid.exe",
            b"content",
        )


def test_ingest_document_propagates_embedding_error(
    document_service,
    mock_embedding_service,
    mock_vector_storage,
):
    mock_embedding_service.embed_documents.side_effect = (
        EmbeddingServiceError("Gemini embedding failed.")
    )

    with pytest.raises(EmbeddingServiceError):
        document_service.ingest_document(
            "aura_test.txt",
            b"content",
        )

    mock_vector_storage.store_document.assert_not_called()


def test_ingest_document_propagates_storage_error(
    document_service,
    mock_vector_storage,
):
    mock_vector_storage.store_document.side_effect = (
        VectorStorageError("Database storage failed.")
    )

    with pytest.raises(VectorStorageError):
        document_service.ingest_document(
            "aura_test.txt",
            b"content",
        )
