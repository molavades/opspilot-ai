"""Unit tests for incremental indexing."""

import unittest

from pathlib import Path

from opspilot.rag.ingestion import load_runbooks

from opspilot.rag.indexer import (
    needs_reindex,
    indexing_config,
    index_fingerprint,
)


class TestIncrementalIndexing(unittest.TestCase):

    def test_new_document_requires_indexing(self):

        self.assertTrue(
            needs_reindex(
                None,
                set(),
                "new_hash",
                {"chunk1"},
            )
        )

    def test_unchanged_document_is_skipped(self):

        self.assertFalse(
            needs_reindex(
                "same_hash",
                {"chunk1", "chunk2"},
                "same_hash",
                {"chunk1", "chunk2"},
            )
        )

    def test_changed_document_requires_indexing(self):

        self.assertTrue(
            needs_reindex(
                "old_hash",
                {"chunk1"},
                "new_hash",
                {"chunk2"},
            )
        )

    def test_missing_chunk_requires_reindexing(self):

        self.assertTrue(
            needs_reindex(
                "same_hash",
                {"chunk1"},
                "same_hash",
                {"chunk1", "chunk2"},
            )
        )

    def test_stale_chunk_requires_reindexing(self):

        self.assertTrue(
            needs_reindex(
                "same_hash",
                {"chunk1", "old_chunk"},
                "same_hash",
                {"chunk1"},
            )
        )


class TestIndexFingerprint(unittest.TestCase):

    @classmethod
    def setUpClass(cls):

        cls.document = load_runbooks(
            Path("data/runbooks")
        )[0]

    def test_fingerprint_is_deterministic(self):

        config = indexing_config()

        first = index_fingerprint(
            self.document,
            config,
        )

        second = index_fingerprint(
            self.document,
            config,
        )

        self.assertEqual(first, second)
        self.assertEqual(len(first), 64)

    def test_config_order_does_not_change_hash(self):

        config = indexing_config()

        reordered = dict(
            reversed(list(config.items()))
        )

        self.assertEqual(
            index_fingerprint(self.document, config),
            index_fingerprint(self.document, reordered),
        )

    def test_chunk_size_change_invalidates_index(self):

        config = indexing_config()

        changed_config = {
            **config,
            "chunk_size": config["chunk_size"] + 64,
        }

        self.assertNotEqual(
            index_fingerprint(self.document, config),
            index_fingerprint(
                self.document,
                changed_config,
            ),
        )

    def test_content_change_invalidates_index(self):

        config = indexing_config()

        changed_document = self.document.model_copy(
            update={
                "content_sha256": "a" * 64,
            }
        )

        self.assertNotEqual(
            index_fingerprint(self.document, config),
            index_fingerprint(
                changed_document,
                config,
            ),
        )


if __name__ == "__main__":
    unittest.main()