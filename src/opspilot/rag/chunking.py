# Define structured Python objects.
from dataclasses import dataclass

# Generate deterministic chunk IDs.
import hashlib

from pathlib import Path

from opspilot.rag.models import (
    RunbookDocument,
    RunbookMetadata
)

from opspilot.rag.ingestion import load_runbooks

from opspilot.rag.tokenization import (
    get_tokenizer,
    tokenize,
    count_tokens
)


DEFAULT_CHUNK_SIZE = 128
DEFAULT_OVERLAP = 24


# Every chunk preserves its source document information.
@dataclass(frozen=True)
class DocumentChunk:

    chunk_id: str
    metadata: RunbookMetadata
    source_path: str
    content_sha256: str
    start_token: int
    end_token: int
    text: str
    token_count: int


def chunk_document(
    document: RunbookDocument,
    chunk_size: int = DEFAULT_CHUNK_SIZE,
    overlap: int = DEFAULT_OVERLAP
) -> list[DocumentChunk]:

    # Validate chunking parameters.
    if chunk_size < 8:

        raise ValueError("Chunk size must be at least 8")

    if not 0 <= overlap < chunk_size:

        raise ValueError("Invalid overlap")

    tokenizer = get_tokenizer()

    # Tokenize the complete document.
    tokens = tokenize(document.content)

    # Identify boundaries that do not split UTF-8 characters.
    boundaries = {
        i for i, token in enumerate(tokens)
        if (
            tokenizer.decode_single_token_bytes(token)[0]
            & 0xC0
        ) != 0x80
    }

    boundaries.add(len(tokens))

    chunks = []

    start = 0

    while start < len(tokens):

        # Calculate the end of the token window.
        end = min(start + chunk_size, len(tokens))

        # Avoid invalid Unicode boundaries and ensure the
        # decoded chunk stays within the token budget.
        while end > start:

            if end in boundaries:

                text = tokenizer.decode(
                    tokens[start:end],
                    errors="strict"
                )

                token_count = count_tokens(text)

                if token_count <= chunk_size:
                    break

            end -= 1

        if end <= start:

            raise ValueError("Unable to create valid chunk")

        if text.strip():

            # Generate a stable identity using source content,
            # chunking configuration and token positions.
            identity = (
                f"{document.metadata.document_id}:"
                f"{document.content_sha256}:"
                f"{tokenizer.name}:"
                f"{chunk_size}:{overlap}:{start}:{end}"
            )

            chunk_id = hashlib.sha256(
                identity.encode("utf-8")
            ).hexdigest()

            chunks.append(
                DocumentChunk(
                    chunk_id=chunk_id,
                    metadata=document.metadata,
                    source_path=document.source_path,
                    content_sha256=document.content_sha256,
                    start_token=start,
                    end_token=end,
                    text=text,
                    token_count=token_count
                )
            )

        # Stop once the document has been covered.
        if end == len(tokens):
            break

        # Move forward, retaining overlap where possible.
        start = max(start + 1, end - overlap)

        while start not in boundaries:
            start += 1

    return chunks


# Process the complete knowledge base.
def chunk_documents(
    documents: list[RunbookDocument],
    chunk_size: int = DEFAULT_CHUNK_SIZE,
    overlap: int = DEFAULT_OVERLAP
) -> list[DocumentChunk]:

    all_chunks = []

    for document in documents:

        all_chunks.extend(
            chunk_document(
                document,
                chunk_size,
                overlap
            )
        )

    return all_chunks


if __name__ == "__main__":

    documents = load_runbooks(Path("data/runbooks"))

    chunks = chunk_documents(documents)

    print("Documents:", len(documents))

    print("Total chunks:", len(chunks))

    for chunk in chunks:

        print("\nDocument:", chunk.metadata.document_id)

        print("Chunk ID:", chunk.chunk_id[:12])

        print("Token count:", chunk.token_count)

        print("Token range:",
              chunk.start_token,
              chunk.end_token)

        print("Content:", chunk.text)