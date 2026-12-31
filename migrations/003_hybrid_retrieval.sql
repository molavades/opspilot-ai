BEGIN;

-- Generate a searchable representation of each chunk.
ALTER TABLE runbook_chunks
ADD COLUMN IF NOT EXISTS search_vector TSVECTOR
GENERATED ALWAYS AS (
    to_tsvector('english'::regconfig, chunk_text)
) STORED;


-- Create an inverted index for full-text search.
CREATE INDEX IF NOT EXISTS idx_runbook_chunks_search_vector
ON runbook_chunks
USING GIN (search_vector);


-- Improve filtering by pipeline ID.
CREATE INDEX IF NOT EXISTS idx_runbook_documents_pipeline
ON runbook_documents(pipeline_id);


-- Improve filtering by error code.
CREATE INDEX IF NOT EXISTS idx_runbook_documents_error
ON runbook_documents(error_code);

COMMIT;