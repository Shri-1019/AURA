
import math
import uuid
import psycopg

import pytest

from services.database_service import DatabaseService
from services.rag.vector_storage_service import (
    VectorStorageError,
    VectorStorageService,
)


@pytest.fixture
def database():
    return DatabaseService()


@pytest.fixture
def storage(database):
    return VectorStorageService(database)


@pytest.fixture
def sample_document():
    return {
        "file_name": f"test_{uuid.uuid4().hex}.txt",
        "file_type": "txt",
        "character_count": 100,
        "page_count": None,
        "metadata": {"source": "automated_test"},
    }


@pytest.fixture
def sample_chunks():
    return [
        {
            "chunk_index": 0,
            "text": "AURA is an advanced AI platform.",
            "start_char": 0,
            "end_char": 33,
        },
        {
            "chunk_index": 1,
            "text": "AURA uses retrieval augmented generation.",
            "start_char": 34,
            "end_char": 76,
        },
    ]


@pytest.fixture
def sample_embeddings():
    first = [0.0] * 768
    first[0] = 1.0

    second = [0.0] * 768
    second[1] = 1.0

    return [first, second]


@pytest.fixture
def stored_document(
    storage,
    sample_document,
    sample_chunks,
    sample_embeddings,
):
    document_id = storage.store_document(
        sample_document,
        sample_chunks,
        sample_embeddings,
    )

    yield document_id

    # Remove test data after each test.
    storage.delete_document(document_id)


def test_store_document(
    storage,
    sample_document,
    sample_chunks,
    sample_embeddings,
):
    document_id = storage.store_document(
        sample_document,
        sample_chunks,
        sample_embeddings,
    )

    try:
        assert isinstance(document_id, int)
        assert document_id > 0

        document = storage.get_document(document_id)

        assert document is not None
        assert document["file_name"] == sample_document["file_name"]
        assert document["file_type"] == "txt"
        assert document["metadata"]["source"] == "automated_test"

    finally:
        storage.delete_document(document_id)


def test_store_document_rejects_mismatched_embeddings(
    storage,
    sample_document,
    sample_chunks,
):
    with pytest.raises(VectorStorageError):
        storage.store_document(
            sample_document,
            sample_chunks,
            [[0.1] * 768],
        )


def test_store_document_rejects_invalid_embedding_dimension(
    storage,
    sample_document,
    sample_chunks,
):
    with pytest.raises(VectorStorageError):
        storage.store_document(
            sample_document,
            sample_chunks,
            [[0.1] * 767, [0.2] * 768],
        )


def test_store_document_rejects_non_finite_embedding(
    storage,
    sample_document,
    sample_chunks,
):
    invalid_embedding = [0.1] * 768
    invalid_embedding[0] = math.nan

    with pytest.raises(VectorStorageError):
        storage.store_document(
            sample_document,
            sample_chunks,
            [invalid_embedding, [0.2] * 768],
        )


def test_search_similar_chunks(
    storage,
    stored_document,
    sample_embeddings,
):
    results = storage.search_similar_chunks(
        query_embedding=sample_embeddings[0],
        limit=2,
    )

    assert len(results) >= 2
    assert results[0]["document_id"] == stored_document
    assert results[0]["text"] == "AURA is an advanced AI platform."
    assert results[0]["similarity"] == pytest.approx(1.0)


def test_search_can_filter_by_document(
    storage,
    stored_document,
    sample_embeddings,
):
    results = storage.search_similar_chunks(
        query_embedding=sample_embeddings[0],
        limit=5,
        document_id=stored_document,
    )

    assert len(results) == 2
    assert all(
        result["document_id"] == stored_document
        for result in results
    )


def test_search_rejects_invalid_embedding(storage):
    with pytest.raises(VectorStorageError):
        storage.search_similar_chunks([0.1] * 767)


def test_search_rejects_invalid_limit(storage, sample_embeddings):
    with pytest.raises(VectorStorageError):
        storage.search_similar_chunks(
            sample_embeddings[0],
            limit=0,
        )


def test_get_document_returns_none_for_missing_document(storage):
    result = storage.get_document(999999999)

    assert result is None


def test_delete_document(storage, stored_document):
    assert storage.delete_document(stored_document) is True
    assert storage.get_document(stored_document) is None

    # Deleting an already deleted document returns False.
    assert storage.delete_document(stored_document) is False


def test_delete_document_cascades_to_chunks(
    database,
    storage,
    stored_document,
):
    with database.get_connection() as connection:
        before = connection.execute(
            """
            SELECT COUNT(*)
            FROM document_chunks
            WHERE document_id = %s;
            """,
            (stored_document,),
        ).fetchone()[0]

    assert before == 2

    storage.delete_document(stored_document)

    with database.get_connection() as connection:
        after = connection.execute(
            """
            SELECT COUNT(*)
            FROM document_chunks
            WHERE document_id = %s;
            """,
            (stored_document,),
        ).fetchone()[0]

    assert after == 0


def test_store_document_rolls_back_on_database_failure(
    database,
    sample_document,
    sample_chunks,
    sample_embeddings,
):
    storage = VectorStorageService(database)

    invalid_chunks = [
        sample_chunks[0],
        {
            "chunk_index": 1,
            "text": "This chunk has invalid offsets.",
            "start_char": 50,
            "end_char": 20,
        },
    ]

    # The database check constraint should reject the second chunk.
    with pytest.raises(VectorStorageError):
        storage.store_document(
            sample_document,
            invalid_chunks,
            sample_embeddings,
        )

    # The first document insertion must also have been rolled back.
    with database.get_connection() as connection:
        count = connection.execute(
            """
            SELECT COUNT(*)
            FROM documents
            WHERE file_name = %s;
            """,
            (sample_document["file_name"],),
        ).fetchone()[0]

    assert count == 0

def test_list_documents_returns_stored_documents(
    storage,
    sample_document,
    sample_chunks,
    sample_embeddings,
):
    document_id = storage.store_document(
        sample_document,
        sample_chunks,
        sample_embeddings,
    )

    try:
        documents = storage.list_documents()

        matching = [
            document for document in documents
            if document["id"] == document_id
        ]

        assert len(matching) == 1
        assert matching[0]["file_name"] == sample_document["file_name"]
        assert matching[0]["file_type"] == "txt"
        assert matching[0]["character_count"] == 100

    finally:
        storage.delete_document(document_id)


def test_list_documents_orders_newest_first(
    storage,
    sample_document,
    sample_chunks,
    sample_embeddings,
):
    first_document = storage.store_document(
        sample_document,
        sample_chunks,
        sample_embeddings,
    )

    second_document_data = {
        **sample_document,
        "file_name": f"newer_{uuid.uuid4().hex}.txt",
    }

    second_document = storage.store_document(
        second_document_data,
        sample_chunks,
        sample_embeddings,
    )

    try:
        documents = storage.list_documents()
        document_ids = [document["id"] for document in documents]

        assert document_ids.index(second_document) < document_ids.index(
            first_document
        )

    finally:
        storage.delete_document(first_document)
        storage.delete_document(second_document)


def test_list_documents_returns_empty_list_when_database_is_empty(
    storage,
    monkeypatch,
):
    class EmptyConnection:
        def __enter__(self):
            return self

        def __exit__(self, exc_type, exc_value, traceback):
            return False

        def execute(self, query):
            class Result:
                def fetchall(self):
                    return []

            return Result()

    class EmptyDatabase:
        def get_connection(self):
            return EmptyConnection()

    empty_storage = VectorStorageService(EmptyDatabase())

    assert empty_storage.list_documents() == []


def test_list_documents_handles_database_error(monkeypatch):
    class FailingDatabase:
        def get_connection(self):
            raise psycopg.OperationalError("Database unavailable")

    storage = VectorStorageService(FailingDatabase())

    with pytest.raises(VectorStorageError):
        storage.list_documents()
