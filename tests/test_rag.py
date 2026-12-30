import unittest

from pathlib import Path
from unittest.mock import Mock

from opspilot.rag.ingestion import load_runbooks

from opspilot.rag.tokenization import (
    tokenize,
    get_tokenizer
)

from opspilot.rag.chunking import chunk_documents

from opspilot.rag.similarity import cosine_similarity

from opspilot.rag.embeddings import embed_texts


class TestRAG(unittest.TestCase):

    def test_tokenization_round_trip(self):

        text = "Customer pipeline failed."

        self.assertEqual(
            get_tokenizer().decode(tokenize(text)),
            text
        )

    def test_chunk_size(self):

        documents = load_runbooks(
            Path("data/runbooks")
        )

        chunks = chunk_documents(
            documents,
            chunk_size=64,
            overlap=12
        )

        self.assertGreater(len(chunks), 0)

        for chunk in chunks:

            self.assertLessEqual(chunk.token_count, 64)

    def test_stable_chunk_ids(self):

        documents = load_runbooks(
            Path("data/runbooks")
        )

        first = chunk_documents(documents)

        second = chunk_documents(documents)

        self.assertEqual(
            [c.chunk_id for c in first],
            [c.chunk_id for c in second]
        )

    def test_invalid_overlap(self):

        documents = load_runbooks(
            Path("data/runbooks")
        )

        with self.assertRaises(ValueError):

            chunk_documents(documents, 64, 64)

    def test_identical_directions(self):

        self.assertAlmostEqual(
            cosine_similarity([1, 2], [2, 4]),
            1.0
        )

    def test_orthogonal_vectors(self):

        self.assertAlmostEqual(
            cosine_similarity([1, 0], [0, 1]),
            0.0
        )

    def test_zero_vector(self):

        with self.assertRaises(ValueError):

            cosine_similarity([0, 0], [1, 2])

    def test_empty_embedding_input(self):

        client = Mock()

        with self.assertRaises(ValueError):

            embed_texts(client, [""])

        client.embeddings.create.assert_not_called()


if __name__ == "__main__":

    unittest.main()