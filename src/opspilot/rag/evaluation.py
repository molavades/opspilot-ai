"""Evaluate retrieval ranking quality and latency."""

import argparse
import json

from pathlib import Path
from statistics import mean
from time import perf_counter

from opspilot.rag.retrieval import retrieve, SearchHit
from opspilot.rag.embeddings import create_embedding_client
from opspilot.rag.reranking import load_reranker, rerank


def metrics_at_k(
    hits: list[SearchHit],
    relevant_ids: set[str],
    k: int,
) -> dict[str, float]:
    """Calculate document-level retrieval metrics."""

    if k <= 0 or not relevant_ids:
        raise ValueError("Invalid evaluation parameters")

    # Deduplicate document IDs while preserving rank order.
    ranked_ids = list(
        dict.fromkeys(
            hit.document_id for hit in hits
        )
    )[:k]

    correct = len(
        set(ranked_ids) & relevant_ids
    )

    precision = correct / k

    recall = correct / len(relevant_ids)

    # Find the first correct document in the ranking.
    reciprocal_rank = next(
        (
            1.0 / rank
            for rank, doc_id in enumerate(
                ranked_ids,
                start=1,
            )
            if doc_id in relevant_ids
        ),
        0.0,
    )

    return {
        "precision": precision,
        "recall": recall,
        "reciprocal_rank": reciprocal_rank,
    }


def evaluate(k: int, use_reranker: bool):

    path = Path("data/evaluation/retrieval_cases.json")

    cases = json.loads(
        path.read_text(encoding="utf-8")
    )

    if not cases:
        raise ValueError("Evaluation dataset is empty")

    if not 1 <= k <= 10:
        raise ValueError("Evaluation k must be between 1 and 10")

    methods = {
        "semantic": [],
        "keyword": [],
        "hybrid": [],
    }

    retrieval_latencies = []
    reranking_latencies = []

    # Initialize the optional model once for all queries.
    model = None

    if use_reranker:
        model = load_reranker()
        methods["reranked"] = []

    # Reuse the same OpenAI client.
    with create_embedding_client() as client:

        for case in cases:

            query = case["query"]

            expected = set(
                case["relevant_document_ids"]
            )

            # One embedding call per query.
            # All methods evaluate the same candidate results.
            result = retrieve(
                client,
                query,
                candidate_k=10,
            )

            rankings = {
                "semantic": result.semantic,
                "keyword": result.keyword,
                "hybrid": result.hybrid,
            }

            retrieval_latencies.append(
                result.timings_ms["total_retrieval"]
            )

            if model is not None:

                start = perf_counter()

                rankings["reranked"] = rerank(
                    model,
                    query,
                    result.hybrid[:10],
                )

                reranking_latencies.append(
                    (perf_counter() - start) * 1000
                )

            print(
                f"\n{case['id']}: {query}"
            )

            print(f"Expected: {sorted(expected)}")

            for name, hits in rankings.items():

                metrics = metrics_at_k(
                    hits,
                    expected,
                    k,
                )

                methods[name].append(metrics)

                top_doc = (
                    hits[0].document_id
                    if hits
                    else "None"
                )

                print(
                    f"{name:10} | "
                    f"top={top_doc} | "
                    f"recall@{k}={metrics['recall']:.2f}"
                )

    print("\n--- Aggregate Evaluation ---")

    print(f"Queries evaluated: {len(cases)}")

    for name, results in methods.items():

        avg_precision = mean(
            item["precision"] for item in results
        )

        avg_recall = mean(
            item["recall"] for item in results
        )

        mrr = mean(
            item["reciprocal_rank"] for item in results
        )

        print(
            f"{name:10} | "
            f"Precision@{k}={avg_precision:.3f} | "
            f"Recall@{k}={avg_recall:.3f} | "
            f"MRR@{k}={mrr:.3f}"
        )

    print(
        "\nMean hybrid retrieval latency: "
        f"{mean(retrieval_latencies):.2f} ms"
    )

    if reranking_latencies:

        print(
            "Mean reranking latency: "
            f"{mean(reranking_latencies):.2f} ms"
        )


if __name__ == "__main__":

    parser = argparse.ArgumentParser()

    parser.add_argument(
        "--k",
        type=int,
        default=1,
    )

    parser.add_argument(
        "--rerank",
        action="store_true",
    )

    args = parser.parse_args()

    evaluate(
        k=args.k,
        use_reranker=args.rerank,
    )