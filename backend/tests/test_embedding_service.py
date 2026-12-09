
from types import SimpleNamespace

import pytest

from services.rag.embedding_service import (
    EmbeddingService,
    EmbeddingServiceError,
)


class FakeModels:
    """Simulates the Gemini embedding API."""

    def __init__(self):
        self.calls = []
        self.error = None
        self.response_override = None

    def embed_content(self, model, contents, config):
        self.calls.append({
            "model": model,
            "contents": contents,
            "config": config,
        })

        if self.error:
            raise self.error

        if self.response_override is not None:
            return self.response_override

        embeddings = []

        for text in contents:
            vector = [float(len(text))] * config.output_dimensionality

            embeddings.append(
                SimpleNamespace(values=vector)
            )

        return SimpleNamespace(embeddings=embeddings)


class FakeGeminiClient:
    def __init__(self):
        self.models = FakeModels()


@pytest.fixture
def client():
    return FakeGeminiClient()


@pytest.fixture
def service(client):
    return EmbeddingService(
        client=client,
        dimensions=3,
        batch_size=2,
    )


def test_generate_document_embedding(service, client):
    result = service.embed_document("AURA is an AI platform.")

    assert len(result) == 3
    assert result[0] == float(len("AURA is an AI platform."))

    call = client.models.calls[0]

    assert call["model"] == "gemini-embedding-001"
    assert call["config"].task_type == "RETRIEVAL_DOCUMENT"
    assert call["config"].output_dimensionality == 3


def test_generate_query_embedding(service, client):
    result = service.embed_query("What is AURA?")

    assert len(result) == 3

    call = client.models.calls[0]

    assert call["config"].task_type == "RETRIEVAL_QUERY"


def test_generate_multiple_document_embeddings(service, client):
    texts = ["First document.", "Second document."]

    result = service.embed_documents(texts)

    assert len(result) == 2
    assert all(len(vector) == 3 for vector in result)

    assert client.models.calls[0]["config"].task_type == (
        "RETRIEVAL_DOCUMENT"
    )


def test_batch_processing_splits_large_inputs(client):
    service = EmbeddingService(
        client=client,
        dimensions=3,
        batch_size=2,
    )

    texts = [
        "Document one.",
        "Document two.",
        "Document three.",
        "Document four.",
        "Document five.",
    ]

    result = service.embed_documents(texts)

    assert len(result) == 5
    assert len(client.models.calls) == 3

    assert [
        len(call["contents"])
        for call in client.models.calls
    ] == [2, 2, 1]


def test_empty_document_list_returns_empty_list(service, client):
    assert service.embed_documents([]) == []
    assert len(client.models.calls) == 0


def test_reject_empty_document_text(service, client):
    with pytest.raises(ValueError, match="empty"):
        service.embed_document("   ")

    assert len(client.models.calls) == 0


def test_reject_invalid_document_list(service):
    with pytest.raises(TypeError, match="list"):
        service.embed_documents("not a list")


def test_reject_invalid_text_type(service):
    with pytest.raises(TypeError, match="string"):
        service.embed_query(123)


def test_reject_wrong_embedding_dimension(service, client):
    client.models.response_override = SimpleNamespace(
        embeddings=[
            SimpleNamespace(values=[0.1, 0.2])
        ]
    )

    with pytest.raises(EmbeddingServiceError, match="dimension"):
        service.embed_document("AURA")


def test_reject_missing_embeddings(service, client):
    client.models.response_override = SimpleNamespace(
        embeddings=None
    )

    with pytest.raises(EmbeddingServiceError, match="no embeddings"):
        service.embed_document("AURA")


def test_reject_invalid_embedding_values(service, client):
    client.models.response_override = SimpleNamespace(
        embeddings=[
            SimpleNamespace(values=[0.1, float("nan"), 0.3])
        ]
    )

    with pytest.raises(EmbeddingServiceError, match="NaN"):
        service.embed_document("AURA")


def test_reject_unexpected_embedding_count(service, client):
    client.models.response_override = SimpleNamespace(
        embeddings=[]
    )

    with pytest.raises(EmbeddingServiceError, match="number"):
        service.embed_documents(["AURA", "AI"])


def test_handle_gemini_api_error(service, client):
    api_error = Exception("Quota exceeded")
    api_error.status_code = 429

    client.models.error = api_error

    with pytest.raises(EmbeddingServiceError) as error:
        service.embed_query("What is AURA?")

    assert error.value.status_code == 429


def test_reject_missing_gemini_client():
    with pytest.raises(ValueError, match="client"):
        EmbeddingService(client=None)


def test_reject_invalid_dimensions(client):
    with pytest.raises(ValueError, match="greater than zero"):
        EmbeddingService(client=client, dimensions=0)


def test_reject_invalid_batch_size(client):
    with pytest.raises(ValueError, match="greater than zero"):
        EmbeddingService(client=client, batch_size=0)
