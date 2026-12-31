"""Unit tests for hybrid ranking, filtering and evaluation."""

import unittest

from opspilot.rag.retrieval import (
    SearchHit,
    SearchFilters,
    filter_predicate,
    lexical_query,
    reciprocal_rank_fusion,
)

from opspilot.rag.reranking import rerank
from opspilot.rag.context_builder import build_context
from opspilot.rag.evaluation import metrics_at_k


def make_hit(
    chunk_id: str,
    document_id: str,
) -> SearchHit:

    return SearchHit(
        chunk_id=chunk_id,
        document_id=document_id,
        title="Test runbook",
        pipeline_id="test_pipeline",
        error_code="TEST_ERROR",
        text="Investigate the failed data pipeline.",
        score=0.5,
    )


class FakeReranker:
    """Simulate model predictions without loading a real model."""

    def predict(self, pairs, **kwargs):

        return [0.1, 0.9]


class TestRetrieval(unittest.TestCase):

    def test_rrf_promotes_shared_candidate(self):

        a = make_hit("a", "RB-001")
        b = make_hit("b", "RB-002")
        c = make_hit("c", "RB-003")

        results = reciprocal_rank_fusion(
            [
                [a, b],
                [c, b],
            ]
        )

        # Candidate B appears in both rankings.
        self.assertEqual(results[0].chunk_id, "b")

    def test_rrf_deduplicates_chunks(self):

        a = make_hit("a", "RB-001")

        results = reciprocal_rank_fusion(
            [
                [a, a],
                [a],
            ]
        )

        self.assertEqual(len(results), 1)

        self.assertAlmostEqual(
            results[0].score,
            2 / 61,
        )

    def test_rrf_empty_results(self):

        self.assertEqual(
            reciprocal_rank_fusion([[], []]),
            [],
        )

    def test_rrf_single_ranking(self):

        a = make_hit("a", "RB-001")
        b = make_hit("b", "RB-002")

        results = reciprocal_rank_fusion(
            [[b, a], []]
        )

        self.assertEqual(results[0].chunk_id, "b")

    def test_metadata_filters(self):

        predicate, parameters = filter_predicate(
            SearchFilters(
                pipeline_id="customer_pipeline",
                error_code="SCHEMA_MISMATCH",
            )
        )

        self.assertEqual(
            predicate,
            "d.pipeline_id = %s AND d.error_code = %s",
        )

        self.assertEqual(
            parameters,
            ["customer_pipeline", "SCHEMA_MISMATCH"],
        )

    def test_empty_filters(self):

        self.assertEqual(
            filter_predicate(SearchFilters()),
            ("TRUE", []),
        )

    def test_lexical_query_removes_duplicates(self):

        self.assertEqual(
            lexical_query("Customer customer ID"),
            '"customer" OR "id"',
        )

    def test_reranking(self):

        a = make_hit("a", "RB-001")
        b = make_hit("b", "RB-002")

        results = rerank(
            FakeReranker(),
            "test query",
            [a, b],
        )

        self.assertEqual(
            results[0].chunk_id,
            "b",
        )

    def test_document_level_metrics(self):

        a = make_hit("a", "RB-001")
        b = make_hit("b", "RB-002")
        c = make_hit("c", "RB-001")

        metrics = metrics_at_k(
            [a, c, b],
            {"RB-002"},
            k=2,
        )

        self.assertEqual(metrics["precision"], 0.5)
        self.assertEqual(metrics["recall"], 1.0)
        self.assertEqual(metrics["reciprocal_rank"], 0.5)

    def test_empty_retrieval_metrics(self):

        metrics = metrics_at_k(
            [],
            {"RB-001"},
            k=3,
        )

        self.assertEqual(metrics["precision"], 0)
        self.assertEqual(metrics["recall"], 0)
        self.assertEqual(metrics["reciprocal_rank"], 0)

    def test_context_preserves_source(self):

        hit = make_hit("a", "RB-001")

        context = build_context([hit])

        self.assertIn("SOURCE: RB-001/a", context)

    def test_context_token_budget(self):

        hit = make_hit("a", "RB-001")

        context = build_context(
            [hit],
            max_tokens=1,
        )

        self.assertEqual(context, "")


if __name__ == "__main__":
    unittest.main()