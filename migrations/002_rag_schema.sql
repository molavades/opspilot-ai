BEGIN;

-- Enable vector data types and similarity operations.
CREATE EXTENSION IF NOT EXISTS vector;

-- Parent table: one row for each runbook document.
CREATE TABLE IF NOT EXISTS runbook_documents (

    document_id TEXT PRIMARY KEY,

    title TEXT NOT NULL,

    source_path TEXT NOT NULL,

    pipeline_id TEXT NOT NULL,

    error_code TEXT NOT NULL,

    -- SHA-256 hash of the original document content.
    content_sha256 TEXT NOT NULL
        CHECK (length(content_sha256) = 64),

    -- Hash of content + indexing configuration.
    index_fingerprint TEXT NOT NULL
        CHECK (length(index_fingerprint) = 64),

    -- Prevent mixing incompatible embedding models.
    embedding_model TEXT NOT NULL
        CHECK (embedding_model = 'text-embedding-3-small'),

    embedding_dimensions INTEGER NOT NULL
        CHECK (embedding_dimensions = 1536),

    -- Stores tokenizer, chunk size, overlap and algorithm version.
    index_config JSONB NOT NULL,

    -- Last successful document embedding/indexing time.
    indexed_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),

    -- Last document metadata update time.
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);


-- Child table: one row for each document chunk.
CREATE TABLE IF NOT EXISTS runbook_chunks (

    chunk_id TEXT PRIMARY KEY,

    document_id TEXT NOT NULL
        REFERENCES runbook_documents(document_id)
        ON DELETE CASCADE,

    start_token INTEGER NOT NULL
        CHECK (start_token >= 0),

    end_token INTEGER NOT NULL
        CHECK (end_token > start_token),

    token_count INTEGER NOT NULL
        CHECK (token_count > 0),

    chunk_text TEXT NOT NULL
        CHECK (length(btrim(chunk_text)) > 0),

    -- Persistent 1536-dimensional embedding.
    embedding VECTOR(1536) NOT NULL,

    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);


-- Standard B-tree index for document-level lookups.
CREATE INDEX IF NOT EXISTS idx_runbook_chunks_document
ON runbook_chunks(document_id);


-- HNSW index for approximate cosine-distance search.
CREATE INDEX IF NOT EXISTS idx_runbook_chunks_hnsw_cosine
ON runbook_chunks
USING hnsw (embedding vector_cosine_ops)
WITH (
    m = 16,
    ef_construction = 64
);

COMMIT;