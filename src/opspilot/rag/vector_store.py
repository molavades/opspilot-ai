"""PostgreSQL storage operations for the RAG knowledge base."""

from pgvector import Vector
from psycopg import Connection
from psycopg.types.json import Jsonb

from opspilot.rag.models import RunbookDocument
from opspilot.rag.chunking import DocumentChunk
from opspilot.rag.embeddings import EMBEDDING_DIMENSIONS


def get_index_state(
    conn: Connection,
    document_id: str,
) -> tuple[str | None, set[str]]:
    """Return the existing fingerprint and stored chunk IDs."""

    document = conn.execute(
        """
        SELECT index_fingerprint
        FROM runbook_documents
        WHERE document_id = %s
        """,
        (document_id,),
    ).fetchone()

    # The document has never been indexed.
    if document is None:
        return None, set()

    rows = conn.execute(
        """
        SELECT chunk_id
        FROM runbook_chunks
        WHERE document_id = %s
        """,
        (document_id,),
    ).fetchall()

    # Convert database rows into a set of unique chunk IDs.
    chunk_ids = {row[0] for row in rows}

    return document[0], chunk_ids


def upsert_document(
    conn: Connection,
    document: RunbookDocument,
    fingerprint: str,
    config: dict,
    reindexed: bool,
) -> None:
    """Insert or update a runbook's metadata."""

    metadata = document.metadata

    conn.execute(
        """
        INSERT INTO runbook_documents (
            document_id,
            title,
            source_path,
            pipeline_id,
            error_code,
            content_sha256,
            index_fingerprint,
            embedding_model,
            embedding_dimensions,
            index_config
        )
        VALUES (
            %s, %s, %s, %s, %s,
            %s, %s, %s, %s, %s
        )
        ON CONFLICT (document_id)
        DO UPDATE SET
            title = EXCLUDED.title,
            source_path = EXCLUDED.source_path,
            pipeline_id = EXCLUDED.pipeline_id,
            error_code = EXCLUDED.error_code,
            content_sha256 = EXCLUDED.content_sha256,
            index_fingerprint = EXCLUDED.index_fingerprint,
            embedding_model = EXCLUDED.embedding_model,
            embedding_dimensions = EXCLUDED.embedding_dimensions,
            index_config = EXCLUDED.index_config,
            indexed_at = CASE
                WHEN %s THEN NOW()
                ELSE runbook_documents.indexed_at
            END,
            updated_at = NOW()
        """,
        (
            metadata.document_id,
            metadata.title,
            str(document.source_path),
            metadata.pipeline_id,
            metadata.error_code,
            document.content_sha256,
            fingerprint,
            config["embedding_model"],
            config["embedding_dimensions"],
            Jsonb(config),
            reindexed,
        ),
    )


def upsert_chunks(
    conn: Connection,
    chunks: list[DocumentChunk],
    vectors: list[list[float]],
) -> None:
    """Persist chunks and their generated embeddings."""

    # Never allow mismatched chunk and vector counts.
    if not chunks or len(chunks) != len(vectors):
        raise ValueError("Invalid chunk/embedding count")

    records = []

    for chunk, vector in zip(chunks, vectors):

        # Validate dimensions before sending data to PostgreSQL.
        if len(vector) != EMBEDDING_DIMENSIONS:
            raise ValueError("Invalid embedding dimensions")

        records.append(
            (
                chunk.chunk_id,
                chunk.metadata.document_id,
                chunk.start_token,
                chunk.end_token,
                chunk.token_count,
                chunk.text,
                Vector(vector),
            )
        )

    # Execute the same parameterized SQL for multiple records.
    with conn.cursor() as cursor:

        cursor.executemany(
            """
            INSERT INTO runbook_chunks (
                chunk_id,
                document_id,
                start_token,
                end_token,
                token_count,
                chunk_text,
                embedding
            )
            VALUES (%s, %s, %s, %s, %s, %s, %s)

            ON CONFLICT (chunk_id)
            DO UPDATE SET
                document_id = EXCLUDED.document_id,
                start_token = EXCLUDED.start_token,
                end_token = EXCLUDED.end_token,
                token_count = EXCLUDED.token_count,
                chunk_text = EXCLUDED.chunk_text,
                embedding = EXCLUDED.embedding,
                updated_at = NOW()
            """,
            records,
        )


def delete_stale_chunks(
    conn: Connection,
    document_id: str,
    active_chunk_ids: list[str],
) -> int:
    """Delete chunks belonging to previous document versions."""

    if not active_chunk_ids:
        raise ValueError("Active chunk IDs cannot be empty")

    result = conn.execute(
        """
        DELETE FROM runbook_chunks
        WHERE document_id = %s
          AND NOT (chunk_id = ANY(%s::text[]))
        """,
        (document_id, active_chunk_ids),
    )

    return result.rowcount


def search_chunks(
    conn: Connection,
    query_vector: list[float],
    limit: int = 3,
) -> list:
    """Return the nearest runbook chunks using cosine distance."""

    if len(query_vector) != EMBEDDING_DIMENSIONS:
        raise ValueError("Invalid query embedding dimensions")

    if limit <= 0:
        raise ValueError("Limit must be positive")

    return conn.execute(
        """
        SELECT
            d.document_id,
            d.title,
            d.error_code,
            c.chunk_id,
            c.chunk_text,
            c.embedding <=> %s AS distance
        FROM runbook_chunks AS c
        JOIN runbook_documents AS d
            ON c.document_id = d.document_id

        ORDER BY distance ASC
        LIMIT %s
        """,
        (Vector(query_vector), limit),
    ).fetchall()