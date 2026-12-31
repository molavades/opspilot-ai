"""Run the complete retrieval pipeline from the command line."""

import argparse

from time import perf_counter

from opspilot.rag.embeddings import create_embedding_client

from opspilot.rag.retrieval import (
    SearchFilters,
    retrieve,
)

from opspilot.rag.reranking import (
    load_reranker,
    rerank,
)

from opspilot.rag.context_builder import build_context


def print_results(name, hits, limit):

    print(f"\n--- {name} ---")

    if not hits:
        print("No matching candidates")
        return

    for rank, hit in enumerate(hits[:limit], start=1):

        print(
            f"{rank}. {hit.document_id} | "
            f"{hit.title} | "
            f"score={hit.score:.5f}"
        )


def main():

    parser = argparse.ArgumentParser(
        description="OpsPilot AI hybrid retrieval"
    )

    parser.add_argument("--query", required=True)
    parser.add_argument("--pipeline-id")
    parser.add_argument("--error-code")

    parser.add_argument(
        "--candidate-k",
        type=int,
        default=10,
    )

    parser.add_argument(
        "--top-k",
        type=int,
        default=3,
    )

    parser.add_argument(
        "--rerank",
        action="store_true",
    )

    args = parser.parse_args()

    if not 1 <= args.top_k <= args.candidate_k:
        parser.error(
            "top-k must be positive and <= candidate-k"
        )

    filters = SearchFilters(
        pipeline_id=args.pipeline_id,
        error_code=args.error_code,
    )

    # Create the OpenAI client.
    with create_embedding_client() as client:

        result = retrieve(
            client,
            args.query,
            filters=filters,
            candidate_k=args.candidate_k,
        )

    print_results(
        "Semantic Search",
        result.semantic,
        args.top_k,
    )

    print_results(
        "Keyword Search",
        result.keyword,
        args.top_k,
    )

    print_results(
        "Hybrid Search - RRF",
        result.hybrid,
        args.top_k,
    )

    final_hits = result.hybrid

    # Optional reranking stage.
    if args.rerank and final_hits:

        start = perf_counter()

        model = load_reranker()

        result.timings_ms["reranker_load"] = (
            perf_counter() - start
        ) * 1000

        start = perf_counter()

        final_hits = rerank(
            model,
            args.query,
            result.hybrid[:args.candidate_k],
            limit=args.candidate_k,
        )

        result.timings_ms["reranking"] = (
            perf_counter() - start
        ) * 1000

        print_results(
            "Cross-Encoder Reranking",
            final_hits,
            args.top_k,
        )

    # Assemble the evidence for the future LLM workflow.
    context = build_context(
        final_hits,
        max_tokens=1200,
        max_chunks=args.top_k,
    )

    print("\n--- Performance Metrics ---")

    for stage, elapsed in result.timings_ms.items():

        print(f"{stage}: {elapsed:.2f} ms")

    print("\n--- Final LLM Context ---")

    print(context or "No evidence retrieved")


if __name__ == "__main__":
    main()