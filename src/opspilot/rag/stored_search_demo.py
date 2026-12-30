"""Demonstrate semantic search against persistent embeddings."""

import argparse

from pgvector.psycopg import register_vector

from opspilot.config import get_db_connection

from opspilot.rag.embeddings import (
    create_embedding_client,
    embed_texts,
)

from opspilot.rag.vector_store import search_chunks


def main() -> None:

    parser = argparse.ArgumentParser()

    parser.add_argument(
        "--query",
        default="Pipeline failed because of a source schema mismatch",
    )

    parser.add_argument(
        "--top-k",
        type=int,
        default=3,
    )

    args = parser.parse_args()

    print(f"Query: {args.query}")

    # Generate an embedding only for the incoming query.
    with create_embedding_client() as client:

        result = embed_texts(
            client,
            [args.query],
        )

    query_vector = result.vectors[0]

    # Open PostgreSQL connection and register vector support.
    with get_db_connection() as conn:

        register_vector(conn)

        # Retrieve the nearest stored embeddings.
        results = search_chunks(
            conn,
            query_vector,
            limit=args.top_k,
        )

    print("\n--- Search Results ---")

    for rank, row in enumerate(results, start=1):

        (
            document_id,
            title,
            error_code,
            chunk_id,
            chunk_text,
            distance,
        ) = row

        # Convert cosine distance to cosine similarity.
        similarity = 1 - distance

        print(f"\nRank: {rank}")
        print(f"Document: {document_id}")
        print(f"Title: {title}")
        print(f"Error code: {error_code}")
        print(f"Similarity: {similarity:.4f}")
        print(f"Content: {chunk_text}")


if __name__ == "__main__":
    main()