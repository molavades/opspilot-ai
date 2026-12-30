# Import Pydantic components for data validation.
from pydantic import BaseModel, ConfigDict, Field


# Define the expected metadata for each runbook.
class RunbookMetadata(BaseModel):

    # Reject unknown fields, prevent attribute reassignment,
    # and remove surrounding whitespace from string fields.
    model_config = ConfigDict(
        extra="forbid",
        frozen=True,
        str_strip_whitespace=True
    )

    # Require IDs such as RB-001, RB-002, etc.
    document_id: str = Field(pattern=r"^RB-\d{3}$")

    # Ensure a document has a nonempty title.
    title: str = Field(min_length=1)

    # Accept only simple Markdown filenames.
    filename: str = Field(
        pattern=r"^[a-z0-9_-]+\.md$"
    )

    # Identify the associated data pipeline.
    pipeline_id: str = Field(min_length=1)

    # Identify the related operational error.
    error_code: str = Field(min_length=1)


# Represent a complete, ingested document.
class RunbookDocument(BaseModel):

    model_config = ConfigDict(
        extra="forbid",
        frozen=True
    )

    # Store the validated metadata.
    metadata: RunbookMetadata

    # Store the file path relative to the knowledge base.
    source_path: str

    # Store the actual document text.
    content: str = Field(min_length=1)

    # Require a valid 64-character SHA-256 hexadecimal hash.
    content_sha256: str = Field(
        pattern=r"^[a-f0-9]{64}$"
    )