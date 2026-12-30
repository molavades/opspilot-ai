# Parse command-line arguments.
import argparse

# Generate deterministic document fingerprints.
import hashlib

# Work with files and directories.
from pathlib import Path

# Validate collections of Pydantic models.
from pydantic import TypeAdapter

# Import our custom document schemas.
from opspilot.rag.models import (
    RunbookDocument,
    RunbookMetadata
)


# Load all documents registered in the manifest.
def load_runbooks(
    directory: Path
) -> list[RunbookDocument]:

    # Convert the supplied directory to an absolute path.
    root = directory.resolve()

    # Locate the metadata manifest.
    manifest_path = root / "manifest.json"

    # Read the manifest as UTF-8 text.
    # utf-8-sig also handles a possible UTF-8 BOM.
    manifest_text = manifest_path.read_text(
        encoding="utf-8-sig"
    )

    # Parse JSON and validate each metadata record.
    specifications = TypeAdapter(
        list[RunbookMetadata]
    ).validate_json(manifest_text)

    # Reject a manifest that contains no documents.
    if not specifications:
        raise ValueError(
            "The runbook manifest is empty."
        )

    # Store validated documents.
    documents: list[RunbookDocument] = []

    # Track previously encountered identifiers.
    seen_ids: set[str] = set()

    # Track previously encountered filenames.
    seen_files: set[str] = set()

    # Process each registered document.
    for metadata in specifications:

        # Prevent duplicate document IDs.
        if metadata.document_id in seen_ids:

            raise ValueError(
                f"Duplicate document ID: "
                f"{metadata.document_id}"
            )

        # Prevent the same filename from being registered twice.
        if metadata.filename in seen_files:

            raise ValueError(
                f"Duplicate filename: "
                f"{metadata.filename}"
            )

        # Resolve the complete source file path.
        file_path = (
            root / metadata.filename
        ).resolve()

        # Ensure the resolved source is inside the
        # runbook directory.
        if not file_path.is_relative_to(root):

            raise ValueError(
                "Runbook path escapes the "
                "knowledge-base directory."
            )

        # Read the Markdown text and remove whitespace
        # from the beginning and end.
        content = file_path.read_text(
            encoding="utf-8-sig"
        ).strip()

        # Do not allow empty documents.
        if not content:

            raise ValueError(
                f"Empty runbook: {metadata.filename}"
            )

        # Convert the text into bytes.
        # Generate its SHA-256 hexadecimal fingerprint.
        content_hash = hashlib.sha256(
            content.encode("utf-8")
        ).hexdigest()

        # Combine content, metadata and document hash.
        document = RunbookDocument(

            metadata=metadata,

            source_path=file_path.relative_to(
                root
            ).as_posix(),

            content=content,

            content_sha256=content_hash
        )

        # Add the validated document to our collection.
        documents.append(document)

        # Record the processed document identifier.
        seen_ids.add(metadata.document_id)

        # Record the processed filename.
        seen_files.add(metadata.filename)

    # Return the complete collection of documents.
    return documents


# Command-line interface for testing ingestion.
def main() -> int:

    # Create an argument parser.
    parser = argparse.ArgumentParser(
        description="Load and validate OpsPilot runbooks"
    )

    # Allow the knowledge directory to be configured.
    parser.add_argument(
        "--directory",
        type=Path,
        default=Path("data/runbooks")
    )

    # Optionally display one specific document.
    parser.add_argument(
        "--show",
        metavar="DOCUMENT_ID"
    )

    # Read arguments supplied in the terminal.
    args = parser.parse_args()

    # Attempt to read and validate the documents.
    try:

        documents = load_runbooks(args.directory)

    # Handle invalid data or missing files.
    except (OSError, ValueError) as error:

        parser.error(str(error))

    # Display the number of loaded documents.
    print(f"Loaded {len(documents)} document(s).")

    # Display a summary of each ingested document.
    for document in documents:

        print(
            f"{document.metadata.document_id} | "
            f"{document.metadata.error_code} | "
            f"{len(document.content)} characters | "
            f"SHA256 {document.content_sha256[:12]}"
        )

    # If a specific document was requested, find it.
    if args.show:

        selected = next(
            (
                doc for doc in documents
                if doc.metadata.document_id == args.show
            ),
            None
        )

        # Reject an unknown document identifier.
        if selected is None:

            parser.error(
                f"Document not found: {args.show}"
            )

        # Display the selected document's title and text.
        print(f"\n--- {selected.metadata.title} ---\n")
        print(selected.content)

    # Indicate successful execution.
    return 0


# Execute the CLI only when this module runs directly.
if __name__ == "__main__":

    raise SystemExit(main())