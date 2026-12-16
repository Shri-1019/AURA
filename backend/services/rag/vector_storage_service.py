
import math

import psycopg
from psycopg.types.json import Jsonb


class VectorStorageError(Exception):
    """Represents a failure in vector database storage."""


class VectorStorageService:
    """Stores documents, chunks, and embeddings in PostgreSQL."""

    def __init__(self, database_service):
        self.database = database_service

    def store_document(
        self,
        document: dict,
        chunks: list[dict],
        embeddings: list[list[float]],
        embedding_model: str = "gemini-embedding-001",
    ) -> int:
        """Store a document and its chunks in one transaction."""

        if not isinstance(document, dict):
            raise VectorStorageError("Document must be a dictionary.")

        if not chunks:
            raise VectorStorageError("At least one chunk is required.")

        if len(chunks) != len(embeddings):
            raise VectorStorageError(
                "The number of chunks must match the number of embeddings."
            )

        if not embedding_model or not isinstance(embedding_model, str):
            raise VectorStorageError("A valid embedding model is required.")

        for index, (chunk, embedding) in enumerate(zip(chunks, embeddings)):

            if not isinstance(chunk, dict):
                raise VectorStorageError(
                    f"Chunk {index} must be a dictionary."
                )

            if not isinstance(chunk.get("text"), str) or not chunk["text"].strip():
                raise VectorStorageError(
                    f"Chunk {index} must contain non-empty text."
                )

            if not isinstance(embedding, (list, tuple)):
                raise VectorStorageError(
                    f"Embedding {index} must be a list or tuple."
                )

            if len(embedding) != 768:
                raise VectorStorageError(
                    f"Embedding {index} must contain exactly 768 dimensions."
                )

            if any(
                isinstance(value, bool)
                or not isinstance(value, (int, float))
                for value in embedding
            ):
                raise VectorStorageError(
                    f"Embedding {index} contains invalid values."
                )

            if any(not math.isfinite(value) for value in embedding):
                raise VectorStorageError(
                    f"Embedding {index} contains non-finite values."
                )

            start_char = chunk.get("start_char")
            end_char = chunk.get("end_char")

            if (
                not isinstance(start_char, int)
                or isinstance(start_char, bool)
                or not isinstance(end_char, int)
                or isinstance(end_char, bool)
                or start_char < 0
                or end_char <= start_char
            ):
                raise VectorStorageError(
                    f"Chunk {index} has invalid character offsets."
                )

            chunk_index = chunk.get("chunk_index")

            if (
                not isinstance(chunk_index, int)
                or isinstance(chunk_index, bool)
                or chunk_index < 0
            ):
                raise VectorStorageError(
                    f"Chunk {index} has an invalid chunk index."
                )

        try:
            with self.database.get_connection() as connection:
                with connection.cursor() as cursor:

                    # Save document metadata.
                    cursor.execute(
                        """
                        INSERT INTO documents (
                            file_name,
                            file_type,
                            character_count,
                            page_count,
                            metadata
                        )
                        VALUES (%s, %s, %s, %s, %s)
                        RETURNING id;
                        """,
                        (
                            document["file_name"],
                            document["file_type"],
                            document["character_count"],
                            document.get("page_count"),
                            Jsonb(document.get("metadata", {})),
                        ),
                    )

                    document_id = cursor.fetchone()[0]

                    # Save each chunk and its embedding.
                    for chunk, embedding in zip(chunks, embeddings):

                        vector_value = "[" + ",".join(
                            str(float(value)) for value in embedding
                        ) + "]"

                        cursor.execute(
                            """
                            INSERT INTO document_chunks (
                                document_id,
                                chunk_index,
                                chunk_text,
                                start_char,
                                end_char,
                                embedding,
                                embedding_model
                            )
                            VALUES (
                                %s, %s, %s, %s, %s, %s::vector, %s
                            );
                            """,
                            (
                                document_id,
                                chunk["chunk_index"],
                                chunk["text"],
                                chunk["start_char"],
                                chunk["end_char"],
                                vector_value,
                                embedding_model,
                            ),
                        )

                return document_id

        except (psycopg.Error, KeyError, TypeError, ValueError) as error:
            raise VectorStorageError(
                "Failed to store the document and its chunks."
            ) from error

    def search_similar_chunks(
        self,
        query_embedding: list[float],
        limit: int = 5,
        document_id: int | None = None,
    ) -> list[dict]:
        """Retrieve chunks using cosine similarity."""

        if not isinstance(query_embedding, (list, tuple)):
            raise VectorStorageError("Query embedding must be a list.")

        if len(query_embedding) != 768:
            raise VectorStorageError(
                "Query embedding must contain exactly 768 dimensions."
            )

        if any(
            isinstance(value, bool)
            or not isinstance(value, (int, float))
            or not math.isfinite(value)
            for value in query_embedding
        ):
            raise VectorStorageError(
                "Query embedding contains invalid values."
            )

        if (
            not isinstance(limit, int)
            or isinstance(limit, bool)
            or limit < 1
        ):
            raise VectorStorageError("Limit must be a positive integer.")

        if document_id is not None and (
            not isinstance(document_id, int)
            or isinstance(document_id, bool)
            or document_id < 1
        ):
            raise VectorStorageError(
                "Document ID must be a positive integer."
            )

        vector_value = "[" + ",".join(
            str(float(value)) for value in query_embedding
        ) + "]"

        try:
            with self.database.get_connection() as connection:

                if document_id is None:
                    rows = connection.execute(
                        """
                        SELECT
                            dc.document_id,
                            d.file_name,
                            dc.chunk_index,
                            dc.chunk_text,
                            dc.start_char,
                            dc.end_char,
                            1 - (dc.embedding <=> %s::vector) AS similarity
                        FROM document_chunks dc
                        JOIN documents d ON d.id = dc.document_id
                        ORDER BY dc.embedding <=> %s::vector
                        LIMIT %s;
                        """,
                        (vector_value, vector_value, limit),
                    ).fetchall()

                else:
                    rows = connection.execute(
                        """
                        SELECT
                            dc.document_id,
                            d.file_name,
                            dc.chunk_index,
                            dc.chunk_text,
                            dc.start_char,
                            dc.end_char,
                            1 - (dc.embedding <=> %s::vector) AS similarity
                        FROM document_chunks dc
                        JOIN documents d ON d.id = dc.document_id
                        WHERE dc.document_id = %s
                        ORDER BY dc.embedding <=> %s::vector
                        LIMIT %s;
                        """,
                        (vector_value, document_id, vector_value, limit),
                    ).fetchall()

                columns = [
                    "document_id",
                    "file_name",
                    "chunk_index",
                    "text",
                    "start_char",
                    "end_char",
                    "similarity",
                ]

                return [
                    dict(zip(columns, row))
                    for row in rows
                ]

        except psycopg.Error as error:
            raise VectorStorageError(
                "Failed to search document chunks."
            ) from error

    def keyword_search(
        self,
        query: str,
        limit: int = 5,
        document_id: int | None = None,
    ) -> list[dict]:
        """Retrieve document chunks using PostgreSQL full-text search."""

        if not isinstance(query, str) or not query.strip():
            raise VectorStorageError("Search query cannot be empty.")

        if (
            not isinstance(limit, int)
            or isinstance(limit, bool)
            or limit < 1
        ):
            raise VectorStorageError(
                "Search limit must be a positive integer."
            )

        if document_id is not None and (
            not isinstance(document_id, int)
            or isinstance(document_id, bool)
            or document_id < 1
        ):
            raise VectorStorageError("Invalid document ID.")

        try:
            with self.database.get_connection() as connection:

                if document_id is None:
                    rows = connection.execute(
                        """
                        SELECT
                            dc.document_id,
                            d.file_name,
                            dc.chunk_index,
                            dc.chunk_text,
                            dc.start_char,
                            dc.end_char,
                            ts_rank_cd(
                                dc.search_vector,
                                websearch_to_tsquery('english', %s)
                            ) AS keyword_score
                        FROM document_chunks dc
                        JOIN documents d
                            ON d.id = dc.document_id
                        WHERE dc.search_vector @@
                            websearch_to_tsquery('english', %s)
                        ORDER BY keyword_score DESC, dc.id ASC
                        LIMIT %s;
                        """,
                        (query, query, limit),
                    ).fetchall()

                else:
                    rows = connection.execute(
                        """
                        SELECT
                            dc.document_id,
                            d.file_name,
                            dc.chunk_index,
                            dc.chunk_text,
                            dc.start_char,
                            dc.end_char,
                            ts_rank_cd(
                                dc.search_vector,
                                websearch_to_tsquery('english', %s)
                            ) AS keyword_score
                        FROM document_chunks dc
                        JOIN documents d
                            ON d.id = dc.document_id
                        WHERE dc.document_id = %s
                          AND dc.search_vector @@
                            websearch_to_tsquery('english', %s)
                        ORDER BY keyword_score DESC, dc.id ASC
                        LIMIT %s;
                        """,
                        (query, document_id, query, limit),
                    ).fetchall()

                columns = [
                    "document_id",
                    "file_name",
                    "chunk_index",
                    "text",
                    "start_char",
                    "end_char",
                    "keyword_score",
                ]

                return [
                    dict(zip(columns, row))
                    for row in rows
                ]

        except psycopg.Error as error:
            raise VectorStorageError(
                "Failed to perform keyword search."
            ) from error

    def get_document(self, document_id: int) -> dict | None:
        """Retrieve document metadata by its ID."""

        try:
            with self.database.get_connection() as connection:
                row = connection.execute(
                    """
                    SELECT
                        id,
                        file_name,
                        file_type,
                        character_count,
                        page_count,
                        metadata,
                        created_at
                    FROM documents
                    WHERE id = %s;
                    """,
                    (document_id,),
                ).fetchone()

                if row is None:
                    return None

                return {
                    "id": row[0],
                    "file_name": row[1],
                    "file_type": row[2],
                    "character_count": row[3],
                    "page_count": row[4],
                    "metadata": row[5],
                    "created_at": row[6],
                }

        except psycopg.Error as error:
            raise VectorStorageError(
                "Failed to retrieve the document."
            ) from error

    
    def list_documents(self) -> list[dict]:
        """Return all stored documents, newest first."""

        try:
            with self.database.get_connection() as connection:
                rows = connection.execute(
                    """
                    SELECT
                        id,
                        file_name,
                        file_type,
                        character_count,
                        page_count,
                        metadata,
                        created_at
                    FROM documents
                    ORDER BY created_at DESC, id DESC;
                    """
                ).fetchall()

                return [
                    {
                        "id": row[0],
                        "file_name": row[1],
                        "file_type": row[2],
                        "character_count": row[3],
                        "page_count": row[4],
                        "metadata": row[5],
                        "created_at": row[6],
                    }
                    for row in rows
                ]

        except psycopg.Error as error:
            raise VectorStorageError(
                "Failed to list stored documents."
            ) from error


    def delete_document(self, document_id: int) -> bool:
        """Delete a document and its chunks."""

        try:
            with self.database.get_connection() as connection:
                cursor = connection.execute(
                    """
                    DELETE FROM documents
                    WHERE id = %s
                    RETURNING id;
                    """,
                    (document_id,),
                )

                return cursor.fetchone() is not None

        except psycopg.Error as error:
            raise VectorStorageError(
                "Failed to delete the document."
            ) from error
