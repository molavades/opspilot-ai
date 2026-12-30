from pathlib import Path

from opspilot.rag.ingestion import load_runbooks

from opspilot.rag.chunking import chunk_documents

from opspilot.rag.embeddings import (
    create_embedding_client,
    embed_texts
)

from opspilot.rag.similarity import cosine_similarity


# Known incident queries and expected relevant runbooks.
EVALUATION_CASES = [

    (
        "The incoming CSV is missing a required column",
        "RB-001"
    ),

    (
        "Customer identifier contains letters instead of integers",
        "RB-002"
    ),

    (
        "Customer name is blank",
        "RB-003"
    )
]


def main():

    # Load our operational documents.
    documents = load_runbooks(Path("data/runbooks"))

    # Convert the documents into chunks.
    chunks = chunk_documents(documents)

    print("Documents:", len(documents))

    print("Chunks:", len(chunks))

    with create_embedding_client() as client:

        # Generate document embeddings.
        document_result = embed_texts(
            client,
            [chunk.text for chunk in chunks]
        )

        # Generate incident query embeddings.
        query_result = embed_texts(
            client,
            [query for query, _ in EVALUATION_CASES]
        )

    correct = 0

    for case, query_vector in zip(
        EVALUATION_CASES,
        query_result.vectors
    ):

        query, expected_id = case

        best_scores = {}

        # Compare the query with every document chunk.
        for chunk, vector in zip(
            chunks,
            document_result.vectors
        ):

            score = cosine_similarity(
                query_vector,
                vector
            )

            document_id = chunk.metadata.document_id

            # Keep the highest chunk score for each document.
            if (
                document_id not in best_scores
                or score > best_scores[document_id][0]
            ):

                best_scores[document_id] = (score, chunk)

        # Sort documents from most to least similar.
        ranked = sorted(
            best_scores.items(),
            key=lambda item: item[1][0],
            reverse=True
        )

        predicted_id = ranked[0][0]

        if predicted_id == expected_id:

            correct += 1

        print("\nQuery:", query)

        print("Expected:", expected_id)

        print("Retrieved:", predicted_id)

        for document_id, (score, chunk) in ranked:

            print(f"{document_id}: {score:.4f}")

        print("Best evidence:", ranked[0][1][1].text)

    print("\n--- Evaluation ---")

    print("Correct results:",
          correct,
          "/",
          len(EVALUATION_CASES))

    print(
        "Top-1 accuracy:",
        correct / len(EVALUATION_CASES)
    )

    total_cost = (
        document_result.estimated_cost
        + query_result.estimated_cost
    )

    print(f"Estimated total cost: ${total_cost:.8f}")


if __name__ == "__main__":

    main()