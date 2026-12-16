
-- AURA: Hybrid Search Migration
-- Adds PostgreSQL full-text search to document chunks.

ALTER TABLE document_chunks
ADD COLUMN IF NOT EXISTS search_vector TSVECTOR
GENERATED ALWAYS AS (
    to_tsvector('english', chunk_text)
) STORED;

CREATE INDEX IF NOT EXISTS idx_document_chunks_search_vector
ON document_chunks
USING GIN (search_vector);
