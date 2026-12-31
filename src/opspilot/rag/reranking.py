"""Optional local cross-encoder reranking."""

from dataclasses import replace

from opspilot.rag.retrieval import SearchHit


RERANK_MODEL = "cross-encoder/ms-marco-MiniLM-L6-v2"


def load_reranker():
    """Load the cross-encoder model once."""

    # Import lazily so baseline hybrid search does not
    # require installing sentence-transformers.
    from sentence_transformers import CrossEncoder

    return CrossEncoder(
        RERANK_MODEL,
        device="cpu",
    )


def rerank(
    model,
    query: str,
    candidates: list[SearchHit],
    limit: int = 10,
) -> list[SearchHit]:
    """Reorder retrieved evidence using joint relevance scoring."""

    if limit <= 0:
        raise ValueError("Limit must be positive")

    if not candidates:
        return []

    # Construct query-document pairs for joint encoding.
    pairs = [
        (query, f"{hit.title}\n{hit.text}")
        for hit in candidates
    ]

    # Calculate a relevance score for each pair.
    scores = model.predict(
        pairs,
        batch_size=16,
        show_progress_bar=False,
        convert_to_numpy=True,
    )

    if len(scores) != len(candidates):
        raise ValueError("Unexpected reranker score count")

    # Preserve all source metadata, replacing ranking score.
    results = [
        replace(hit, score=float(score))
        for hit, score in zip(candidates, scores)
    ]

    return sorted(
        results,
        key=lambda hit: (-hit.score, hit.chunk_id),
    )[:limit]