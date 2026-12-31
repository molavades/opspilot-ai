"""Assemble source-attributed, token-budgeted RAG context."""

from opspilot.rag.retrieval import SearchHit
from opspilot.rag.tokenization import count_tokens


def build_context(
    hits: list[SearchHit],
    max_tokens: int = 1200,
    max_chunks: int = 3,
) -> str:
    """Select evidence while respecting a context token budget."""

    if max_tokens <= 0 or max_chunks <= 0:
        raise ValueError("Context limits must be positive")

    blocks = []
    seen_chunk_ids = set()

    for hit in hits:

        if len(blocks) >= max_chunks:
            break

        # Do not include the same chunk twice.
        if hit.chunk_id in seen_chunk_ids:
            continue

        block = (
            f"SOURCE: {hit.document_id}/{hit.chunk_id}\n"
            f"TITLE: {hit.title}\n"
            f"ERROR CODE: {hit.error_code}\n"
            f"EVIDENCE:\n{hit.text}"
        )

        # Measure the complete proposed context,
        # including separators and source metadata.
        proposed = "\n\n---\n\n".join(
            [*blocks, block]
        )

        if count_tokens(proposed) > max_tokens:
            continue

        blocks.append(block)
        seen_chunk_ids.add(hit.chunk_id)

    return "\n\n---\n\n".join(blocks)