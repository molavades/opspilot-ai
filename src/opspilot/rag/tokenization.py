# Import a decorator used for caching function results.
from functools import lru_cache

# Import the OpenAI tokenizer library.
import tiktoken


EMBEDDING_MODEL = "text-embedding-3-small"


# Reuse the tokenizer instead of initializing it repeatedly.
@lru_cache(maxsize=1)
def get_tokenizer():

    return tiktoken.encoding_for_model(
        EMBEDDING_MODEL
    )


# Convert text into numerical token IDs.
def tokenize(text: str) -> list[int]:

    tokenizer = get_tokenizer()

    return tokenizer.encode_ordinary(text)


# Calculate the number of tokens.
def count_tokens(text: str) -> int:

    return len(tokenize(text))


# Execute a small test when running this module directly.
if __name__ == "__main__":

    text = "Customer ingestion pipeline failed."

    tokenizer = get_tokenizer()

    token_ids = tokenize(text)

    print("Model:", EMBEDDING_MODEL)

    print("Tokenizer:", tokenizer.name)

    print("Text:", text)

    print("Token IDs:", token_ids)

    print("Token count:", count_tokens(text))

    print("Decoded text:", tokenizer.decode(token_ids))

    # Inspect the bytes represented by each individual token.
    for token_id in token_ids:

        print(
            token_id,
            tokenizer.decode_single_token_bytes(token_id)
        )