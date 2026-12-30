import os
import math

from time import perf_counter
from dataclasses import dataclass

from dotenv import load_dotenv
from openai import OpenAI

from opspilot.rag.tokenization import (
    EMBEDDING_MODEL,
    count_tokens
)


EMBEDDING_DIMENSIONS = 1536
MAX_INPUT_TOKENS = 8000
BATCH_SIZE = 16

PRICE_PER_MILLION_TOKENS = 0.02


# Store vectors and execution metrics together.
@dataclass
class EmbeddingResult:

    vectors: list[list[float]]
    input_tokens: int
    elapsed_seconds: float
    estimated_cost: float


# Initialize a reusable OpenAI client.
def create_embedding_client() -> OpenAI:

    load_dotenv()

    api_key = os.getenv("OPENAI_API_KEY", "").strip()

    if not api_key:

        raise RuntimeError("OPENAI_API_KEY is missing")

    return OpenAI(
        api_key=api_key,
        max_retries=2,
        timeout=30.0
    )


# Generate vectors in batches.
def embed_texts(
    client: OpenAI,
    texts: list[str]
) -> EmbeddingResult:

    if not texts:

        raise ValueError("No texts supplied")

    # Validate all inputs before making API requests.
    for text in texts:

        if not text.strip():

            raise ValueError("Empty embedding input")

        if count_tokens(text) > MAX_INPUT_TOKENS:

            raise ValueError("Input exceeds token budget")

    vectors = []

    total_tokens = 0

    start_time = perf_counter()

    for start in range(0, len(texts), BATCH_SIZE):

        batch = texts[start:start + BATCH_SIZE]

        # Request real embeddings from OpenAI.
        response = client.embeddings.create(
            model=EMBEDDING_MODEL,
            input=batch,
            dimensions=EMBEDDING_DIMENSIONS,
            encoding_format="float"
        )

        # Preserve the original input order.
        ordered = sorted(
            response.data,
            key=lambda item: item.index
        )

        if [item.index for item in ordered] != list(
            range(len(batch))
        ):

            raise RuntimeError("Invalid response indices")

        for item in ordered:

            vector = item.embedding

            if len(vector) != EMBEDDING_DIMENSIONS:

                raise RuntimeError(
                    "Unexpected embedding dimension"
                )

            if (
                not all(math.isfinite(x) for x in vector)
                or not any(vector)
            ):

                raise RuntimeError("Invalid vector")

            vectors.append(vector)

        # Record API-reported token usage.
        total_tokens += response.usage.prompt_tokens

    elapsed = perf_counter() - start_time

    estimated_cost = (
        total_tokens / 1_000_000
        * PRICE_PER_MILLION_TOKENS
    )

    return EmbeddingResult(
        vectors=vectors,
        input_tokens=total_tokens,
        elapsed_seconds=elapsed,
        estimated_cost=estimated_cost
    )


if __name__ == "__main__":

    texts = [
        "Required customer column is missing",
        "Database connection timed out"
    ]

    with create_embedding_client() as client:

        result = embed_texts(client, texts)

    print("Vectors:", len(result.vectors))

    print("Dimensions:", len(result.vectors[0]))

    print("First five values:", result.vectors[0][:5])

    print("Input tokens:", result.input_tokens)

    print(f"Latency: {result.elapsed_seconds:.3f}s")

    print(f"Estimated cost: ${result.estimated_cost:.8f}")