
-- =========================================
-- AURA: Document Storage Schema
-- PostgreSQL + pgvector
-- =========================================

-- Store uploaded document information.
CREATE TABLE IF NOT EXISTS documents (
    id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    file_name TEXT NOT NULL,
    file_type TEXT NOT NULL,
    character_count INTEGER NOT NULL,
    page_count INTEGER,
    metadata JSONB NOT NULL DEFAULT '{}'::jsonb,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- Store document chunks and their embeddings.
CREATE TABLE IF NOT EXISTS document_chunks (
    id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    document_id BIGINT NOT NULL
        REFERENCES documents(id) ON DELETE CASCADE,
    chunk_index INTEGER NOT NULL,
    chunk_text TEXT NOT NULL,
    start_char INTEGER NOT NULL,
    end_char INTEGER NOT NULL,
    embedding VECTOR(768) NOT NULL,
    embedding_model TEXT NOT NULL DEFAULT 'gemini-embedding-001',

    CONSTRAINT unique_document_chunk
        UNIQUE (document_id, chunk_index),

    CONSTRAINT valid_chunk_offsets
        CHECK (start_char >= 0 AND end_char > start_char)
);

-- Improve document-to-chunk lookups.
CREATE INDEX IF NOT EXISTS idx_document_chunks_document_id
    ON document_chunks(document_id);

-- Enable efficient semantic similarity searches.
CREATE INDEX IF NOT EXISTS idx_document_chunks_embedding
    ON document_chunks
    USING hnsw (embedding vector_cosine_ops);
