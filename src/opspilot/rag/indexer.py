"""Incrementally index operational runbooks into PostgreSQL."""

import argparse
import hashlib
import json

from contextlib import ExitStack
from pathlib import Path

from pgvector.psycopg import register_vector

from opspilot.config import get_db_connection

from opspilot.rag.models import RunbookDocument
from opspilot.rag.ingestion import load_runbooks

from opspilot.rag.tokenization import (
    EMBEDDING_MODEL,
    get_tokenizer,
)

from opspilot.rag.chunking import (
    DEFAULT_CHUNK_SIZE,
    DEFAULT_OVERLAP,
    chunk_document,
)

from opspilot.rag.embeddings import (
    EMBEDDING_DIMENSIONS,
    create_embedding_client,
    embed_texts,
)

from opspilot.rag.vector_store import (
    get_index_state,
    upsert_document,
    upsert_chunks,
    delete_stale_chunks,
)


# Stable PostgreSQL lock ID for the runbook indexing process.
INDEX_LOCK_ID = 720023001


def indexing_config() -> dict:
    """Return the configuration used to generate embeddings."""

    return {
        "embedding_model": EMBEDDING_MODEL,
        "embedding_dimensions": EMBEDDING_DIMENSIONS,
        "tokenizer": get_tokenizer().name,
        "chunk_size": DEFAULT_CHUNK_SIZE,
        "chunk_overlap": DEFAULT_OVERLAP,
        "algorithm_version": "token-window-v1",
    }


def index_fingerprint(
    document: RunbookDocument,
    config: dict,
) -> str:
    """Generate a deterministic hash for content and configuration."""

    payload = {
        "content_sha256": document.content_sha256,
        "config": config,
    }

    # Sort keys so dictionary ordering does not change the hash.
    serialized = json.dumps(
        payload,
        sort_keys=True,
        separators=(",", ":"),
    )

    return hashlib.sha256(
        serialized.encode("utf-8")
    ).hexdigest()


def needs_reindex(
    stored_fingerprint: str | None,
    stored_ids: set[str],
    current_fingerprint: str,
    expected_ids: set[str],
) -> bool:
    """Check whether stored content or chunk membership changed."""

    return (
        stored_fingerprint != current_fingerprint
        or stored_ids != expected_ids
    )


def index_runbooks(prune: bool = False) -> None:
    """Load, validate, embed and persist the runbook collection."""

    documents = load_runbooks(Path("data/runbooks"))

    if not documents:
        raise ValueError("No runbooks found")

    config = indexing_config()

    indexed_documents = 0
    skipped_documents = 0
    embedded_chunks = 0
    total_input_tokens = 0

    print(f"Loaded {len(documents)} runbooks")

    # ExitStack manages the lifetime of the OpenAI client.
    with get_db_connection() as conn, ExitStack() as stack:

        # Avoid keeping a transaction open during API calls.
        conn.autocommit = True

        # Register PostgreSQL vector data type with Psycopg.
        register_vector(conn)

        # Prevent two cooperating indexers running simultaneously.
        acquired = conn.execute(
            "SELECT pg_try_advisory_lock(%s)",
            (INDEX_LOCK_ID,),
        ).fetchone()[0]

        if not acquired:
            raise RuntimeError(
                "Another runbook indexer is already running"
            )

        # Create the client only when embeddings are required.
        client = None

        for document in documents:

            document_id = document.metadata.document_id

            # Build chunks using our existing tokenization logic.
            chunks = chunk_document(
                document,
                chunk_size=DEFAULT_CHUNK_SIZE,
                overlap=DEFAULT_OVERLAP,
            )

            if not chunks:
                raise ValueError(
                    f"No valid chunks found for {document_id}"
                )

            # Generate fingerprint for the current document version.
            fingerprint = index_fingerprint(document, config)

            # Identify all chunk IDs expected for this version.
            expected_ids = {
                chunk.chunk_id for chunk in chunks
            }

            # Read the previously indexed version.
            stored_fingerprint, stored_ids = get_index_state(
                conn,
                document_id,
            )

            reindex = needs_reindex(
                stored_fingerprint,
                stored_ids,
                fingerprint,
                expected_ids,
            )

            if not reindex:

                # Refresh metadata without regenerating embeddings.
                with conn.transaction():

                    upsert_document(
                        conn,
                        document,
                        fingerprint,
                        config,
                        reindexed=False,
                    )

                skipped_documents += 1

                print(
                    f"SKIP {document_id}: "
                    f"{len(chunks)} unchanged chunks"
                )

                continue

            # Initialize API client only for new/changed documents.
            if client is None:
                client = stack.enter_context(
                    create_embedding_client()
                )

            texts = [chunk.text for chunk in chunks]

            # API call happens outside the database transaction.
            result = embed_texts(client, texts)

            # All database writes for this document are atomic.
            with conn.transaction():

                # Insert parent record before child records.
                upsert_document(
                    conn,
                    document,
                    fingerprint,
                    config,
                    reindexed=True,
                )

                # Persist the new chunk embeddings.
                upsert_chunks(
                    conn,
                    chunks,
                    result.vectors,
                )

                # Remove obsolete chunks from previous versions.
                deleted = delete_stale_chunks(
                    conn,
                    document_id,
                    list(expected_ids),
                )

            indexed_documents += 1
            embedded_chunks += len(chunks)
            total_input_tokens += result.input_tokens

            print(
                f"INDEX {document_id}: "
                f"{len(chunks)} embedded chunks, "
                f"{deleted} stale chunks deleted"
            )

        # Optional deletion of documents removed from the manifest.
        # Only performed after all current documents succeed.
        if prune:

            active_document_ids = [
                doc.metadata.document_id
                for doc in documents
            ]

            with conn.transaction():

                deleted_documents = conn.execute(
                    """
                    DELETE FROM runbook_documents
                    WHERE NOT (
                        document_id = ANY(%s::text[])
                    )
                    """,
                    (active_document_ids,),
                ).rowcount

            print(f"Pruned documents: {deleted_documents}")

        # Closing the connection releases the advisory lock.

    print("\n--- Indexing Summary ---")
    print(f"Documents indexed: {indexed_documents}")
    print(f"Documents skipped: {skipped_documents}")
    print(f"Chunks embedded: {embedded_chunks}")
    print(f"Embedding input tokens: {total_input_tokens}")


if __name__ == "__main__":

    parser = argparse.ArgumentParser(
        description="Index OpsPilot runbooks"
    )

    parser.add_argument(
        "--prune",
        action="store_true",
        help="Delete stored documents absent from the manifest",
    )

    args = parser.parse_args()

    index_runbooks(prune=args.prune)