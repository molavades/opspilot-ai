"""Hybrid retrieval using PostgreSQL and OpenAI embeddings."""

import re

from dataclasses import dataclass, replace
from time import perf_counter

from pgvector import Vector
from pgvector.psycopg import register_vector

from opspilot.config import get_db_connection
from opspilot.rag.embeddings import (
    EMBEDDING_DIMENSIONS,
    embed_texts,
)


@dataclass(frozen=True)
class SearchFilters:
    """Optional exact metadata filters."""

    pipeline_id: str | None = None
    error_code: str | None = None


@dataclass(frozen=True)
class SearchHit:
    """Standard output structure for every retrieval method."""

    chunk_id: str
    document_id: str
    title: str
    pipeline_id: str
    error_code: str
    text: str
    score: float


@dataclass
class RetrievalResult:
    """Ranked candidates and performance measurements."""

    semantic: list[SearchHit]
    keyword: list[SearchHit]
    hybrid: list[SearchHit]
    timings_ms: dict[str, float]


def filter_predicate(
    filters: SearchFilters,
) -> tuple[str, list]:
    """Build SQL filters with parameterized values."""

    conditions = []
    parameters = []

    if filters.pipeline_id is not None:
        conditions.append("d.pipeline_id = %s")
        parameters.append(filters.pipeline_id)

    if filters.error_code is not None:
        conditions.append("d.error_code = %s")
        parameters.append(filters.error_code)

    # TRUE means no metadata restrictions were requested.
    predicate = " AND ".join(conditions) or "TRUE"

    return predicate, parameters


def rows_to_hits(rows: list) -> list[SearchHit]:
    """Convert PostgreSQL rows into typed search results."""

    return [
        SearchHit(
            chunk_id=row[0],
            document_id=row[1],
            title=row[2],
            pipeline_id=row[3],
            error_code=row[4],
            text=row[5],
            score=float(row[6]),
        )
        for row in rows
    ]


def semantic_search(
    conn,
    query_vector: list[float],
    filters: SearchFilters,
    limit: int = 10,
) -> list[SearchHit]:
    """Retrieve the nearest vectors using cosine similarity."""

    if len(query_vector) != EMBEDDING_DIMENSIONS:
        raise ValueError("Invalid query embedding dimensions")

    if limit <= 0:
        raise ValueError("Limit must be positive")

    vector = Vector(query_vector)

    predicate, parameters = filter_predicate(filters)

    if parameters:

        # Exact vector search within a filtered candidate set.
        # MATERIALIZED prevents the outer vector search from
        # becoming an approximate global HNSW search.
        sql = f"""
        WITH filtered AS MATERIALIZED (
            SELECT
                c.chunk_id,
                d.document_id,
                d.title,
                d.pipeline_id,
                d.error_code,
                c.chunk_text,
                c.embedding
            FROM runbook_chunks c
            JOIN runbook_documents d
                ON d.document_id = c.document_id
            WHERE {predicate}
        )
        SELECT
            chunk_id,
            document_id,
            title,
            pipeline_id,
            error_code,
            chunk_text,
            1 - (embedding <=> %s) AS similarity
        FROM filtered
        ORDER BY similarity DESC, chunk_id
        LIMIT %s
        """

        rows = conn.execute(
            sql,
            (*parameters, vector, limit),
        ).fetchall()

    else:

        # Global search: order directly by cosine distance
        # so the planner can use the HNSW index.
        rows = conn.execute(
            """
            WITH nearest AS MATERIALIZED (
                SELECT
                    chunk_id,
                    document_id,
                    chunk_text,
                    embedding <=> %s AS distance
                FROM runbook_chunks
                ORDER BY distance
                LIMIT %s
            )
            SELECT
                n.chunk_id,
                d.document_id,
                d.title,
                d.pipeline_id,
                d.error_code,
                n.chunk_text,
                1 - n.distance AS similarity
            FROM nearest n
            JOIN runbook_documents d
                ON d.document_id = n.document_id
            ORDER BY n.distance, n.chunk_id
            """,
            (vector, limit),
        ).fetchall()

    return rows_to_hits(rows)


def lexical_query(query: str) -> str:
    """Convert free-text input into an OR-based keyword query."""

    # Extract English words, numbers and identifiers.
    terms = re.findall(
        r"[A-Za-z0-9_]+",
        query.lower(),
    )

    # Remove duplicates while preserving input order.
    unique_terms = list(dict.fromkeys(terms))

    # Restrict the query to 32 distinct terms.
    # Quote terms so they are treated as search terms.
    return " OR ".join(
        f'"{term}"'
        for term in unique_terms[:32]
    )


def keyword_search(
    conn,
    query: str,
    filters: SearchFilters,
    limit: int = 10,
) -> list[SearchHit]:
    """Retrieve candidates using PostgreSQL full-text search."""

    if limit <= 0:
        raise ValueError("Limit must be positive")

    prepared_query = lexical_query(query)

    if not prepared_query:
        return []

    predicate, parameters = filter_predicate(filters)

    sql = f"""
    WITH search_query AS (
        SELECT websearch_to_tsquery(
            'english',
            %s
        ) AS query
    )
    SELECT
        c.chunk_id,
        d.document_id,
        d.title,
        d.pipeline_id,
        d.error_code,
        c.chunk_text,
        ts_rank_cd(
            c.search_vector,
            q.query
        ) AS keyword_score
    FROM runbook_chunks c
    JOIN runbook_documents d
        ON d.document_id = c.document_id
    CROSS JOIN search_query q
    WHERE c.search_vector @@ q.query
      AND {predicate}
    ORDER BY keyword_score DESC, c.chunk_id
    LIMIT %s
    """

    rows = conn.execute(
        sql,
        (prepared_query, *parameters, limit),
    ).fetchall()

    return rows_to_hits(rows)


def reciprocal_rank_fusion(
    rankings: list[list[SearchHit]],
    k: int = 60,
) -> list[SearchHit]:
    """Combine independently ranked lists using stable chunk IDs."""

    if k <= 0:
        raise ValueError("RRF constant must be positive")

    scores = {}
    candidates = {}

    for ranking in rankings:

        seen = set()

        for rank, hit in enumerate(ranking, start=1):

            key = hit.chunk_id

            # Prevent duplicate contributions within one ranking.
            if key in seen:
                continue

            seen.add(key)

            candidates[key] = hit

            scores[key] = (
                scores.get(key, 0.0)
                + 1.0 / (k + rank)
            )

    # Replace original retrieval score with the fused score.
    fused = [
        replace(hit, score=scores[key])
        for key, hit in candidates.items()
    ]

    # Higher RRF score is better.
    # Chunk ID provides deterministic ordering for ties.
    return sorted(
        fused,
        key=lambda hit: (-hit.score, hit.chunk_id),
    )


def retrieve(
    client,
    query: str,
    filters: SearchFilters | None = None,
    candidate_k: int = 10,
) -> RetrievalResult:
    """Execute the complete hybrid retrieval workflow."""

    if not query.strip():
        raise ValueError("Query cannot be empty")

    if not 1 <= candidate_k <= 100:
        raise ValueError("candidate_k must be between 1 and 100")

    filters = filters or SearchFilters()

    timings = {}

    total_start = perf_counter()

    # Generate the query embedding exactly once.
    start = perf_counter()

    embedding_result = embed_texts(client, [query])

    query_vector = embedding_result.vectors[0]

    timings["embedding"] = (
        perf_counter() - start
    ) * 1000

    start = perf_counter()

    with get_db_connection() as conn:

        # Avoid an implicit transaction during adapter registration.
        conn.autocommit = True
        register_vector(conn)

        timings["connection"] = (
            perf_counter() - start
        ) * 1000

        # Both retrieval methods read the same database snapshot.
        with conn.transaction():

            conn.execute(
                "SET TRANSACTION ISOLATION LEVEL "
                "REPEATABLE READ READ ONLY"
            )

            start = perf_counter()

            semantic = semantic_search(
                conn,
                query_vector,
                filters,
                candidate_k,
            )

            timings["semantic_search"] = (
                perf_counter() - start
            ) * 1000

            start = perf_counter()

            keyword = keyword_search(
                conn,
                query,
                filters,
                candidate_k,
            )

            timings["keyword_search"] = (
                perf_counter() - start
            ) * 1000

    start = perf_counter()

    hybrid = reciprocal_rank_fusion(
        [semantic, keyword]
    )

    timings["rank_fusion"] = (
        perf_counter() - start
    ) * 1000

    timings["total_retrieval"] = (
        perf_counter() - total_start
    ) * 1000

    return RetrievalResult(
        semantic=semantic,
        keyword=keyword,
        hybrid=hybrid,
        timings_ms=timings,
    )