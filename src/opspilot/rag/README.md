
# OpsPilot AI - RAG Knowledge System

![Module](https://img.shields.io/badge/Module-RAG-blue)
![Status](https://img.shields.io/badge/Status-In%20Progress-orange)
![Document Ingestion](https://img.shields.io/badge/Document%20Ingestion-Implemented-success)

## Overview

The RAG knowledge system provides the operational knowledge foundation for AI-powered pipeline incident investigation.

It is designed to retrieve relevant runbooks, historical incident information, and technical documentation to support evidence-grounded LLM responses.

## Module Architecture

```mermaid
flowchart TD

    subgraph Implemented["Implemented - Document Ingestion"]

        A["Markdown Runbooks"]
        B["JSON Manifest"]
        C["Document Loader"]
        D["Pydantic Metadata Validation"]
        E["Duplicate Detection"]
        F["Source Path Validation"]
        G["SHA-256 Content Hashing"]
        H["Validated Document Objects"]

        A --> C
        B --> C
        C --> D
        D --> E
        E --> F
        F --> G
        G --> H

    end

    subgraph Planned["Upcoming - Indexing"]

        I["Tokenization"]
        J["Document Chunking"]
        K["Embedding Generation"]
        L[("PostgreSQL pgvector")]

        I --> J
        J --> K
        K --> L

    end

    subgraph Retrieval["Upcoming - Online Retrieval"]

        M["Incident Query"]
        N["Query Embedding"]
        O["Vector Similarity Search"]
        P["Hybrid Retrieval"]
        Q["Reranking"]
        R["Relevant Evidence"]

        M --> N
        N --> O
        O --> P
        P --> Q
        Q --> R

    end

    H -.-> I
    L --> O

    classDef implemented fill:#dcfce7,stroke:#16a34a,color:#14532d;
    classDef planned fill:#ede9fe,stroke:#7c3aed,color:#4c1d95;

    class A,B,C,D,E,F,G,H implemented;
    class I,J,K,L,M,N,O,P,Q,R planned;
```

## Module Structure

```text
rag/
├── __init__.py
├── models.py
├── ingestion.py
└── README.md
```

## Knowledge Base Structure

```text
data/runbooks/
├── manifest.json
├── schema_mismatch.md
├── invalid_customer_id.md
└── data_quality_error.md
```

## Runbook Inventory

| Document ID | Error Code | Purpose |
|---|---|---|
| RB-001 | SCHEMA_MISMATCH | Investigate missing or changed source columns |
| RB-002 | INVALID_CUSTOMER_ID | Investigate invalid customer identifier types |
| RB-003 | DATA_QUALITY_ERROR | Investigate mandatory field validation failures |

All documents contain synthetic operational troubleshooting procedures.

## Document Ingestion

Document ingestion is the process of loading source documents, validating their structure, and preparing them for future chunking and embedding generation.

### Ingestion Workflow

1. Read the JSON document manifest.
2. Validate metadata using Pydantic.
3. Check document identifiers for duplicates.
4. Validate source file paths.
5. Read Markdown document contents.
6. Reject empty documents.
7. Generate SHA-256 content fingerprints.
8. Return validated document objects.

## Document Metadata Schema

| Field | Purpose |
|---|---|
| document_id | Stable document identifier |
| title | Human-readable document title |
| filename | Source Markdown filename |
| pipeline_id | Associated data pipeline |
| error_code | Related operational failure |

Example metadata:

```json
{
  "document_id": "RB-001",
  "title": "Customer Schema Mismatch",
  "filename": "schema_mismatch.md",
  "pipeline_id": "customer_ingestion",
  "error_code": "SCHEMA_MISMATCH"
}
```

The ingested document also contains its full text, relative source path, and SHA-256 content hash.

## Embedding Model Selection

| Parameter | Selected Baseline |
|---|---|
| Provider | OpenAI |
| Model | text-embedding-3-small |
| Default Dimensions | 1536 |
| Similarity Metric | Cosine similarity |
| Vector Database | PostgreSQL with pgvector |
| Embedding Generation | Upcoming |

### Selection Rationale

The selected embedding model provides a practical starting point for evaluating semantic retrieval quality, API cost, inference latency, and pgvector compatibility.

The model will be evaluated against labeled operational queries before considering alternative embedding models.

## Engineering Design Decisions

| Decision | Reason |
|---|---|
| Markdown documents | Readable and version-controlled knowledge |
| JSON manifest | Explicit document registry and metadata |
| Pydantic validation | Enforce document contracts |
| SHA-256 hashing | Support detection of changed document content |
| Stable document IDs | Enable citations and traceability |
| Duplicate detection | Prevent duplicate document registrations |
| Path validation | Restrict ingestion to the knowledge directory |
| Separate ingestion module | Allow independent testing and reuse |

## Running Document Ingestion

Run from the project root:

```bash
python -m opspilot.rag.ingestion
```

Example output:

```text
Loaded 3 document(s).
RB-001 | SCHEMA_MISMATCH
RB-002 | INVALID_CUSTOMER_ID
RB-003 | DATA_QUALITY_ERROR
```

Inspect a specific document:

```bash
python -m opspilot.rag.ingestion --show RB-001
```

Use a custom knowledge directory:

```bash
python -m opspilot.rag.ingestion --directory data/runbooks
```

Test invalid document lookup:

```bash
python -m opspilot.rag.ingestion --show RB-999
```

Expected error:

```text
Document not found: RB-999
```

## Future Retrieval Evaluation

| Evaluation Query | Expected Relevant Runbook |
|---|---|
| A required customer column is missing | RB-001 |
| Customer identifier cannot be converted to an integer | RB-002 |
| Customer name is blank | RB-003 |

These examples will form part of the initial retrieval evaluation dataset.

Planned evaluation metrics:

- Recall@K
- Precision@K
- Mean Reciprocal Rank
- Retrieval latency
- Embedding generation latency
- Embedding API cost

## Development Roadmap

- [x] Create operational runbooks
- [x] Create document manifest
- [x] Implement Pydantic document models
- [x] Implement document ingestion
- [x] Implement SHA-256 content hashing
- [x] Select embedding model
- [ ] Implement tokenization
- [ ] Implement chunking strategies
- [ ] Generate real embeddings
- [ ] Store vectors in pgvector
- [ ] Implement semantic similarity search
- [ ] Implement hybrid retrieval
- [ ] Implement reranking
- [ ] Evaluate retrieval quality
- [ ] Integrate with LangGraph

## Current Limitations

- Knowledge base contains three synthetic runbooks.
- Ingested documents currently exist in memory.
- Chunking, embedding generation, and vector persistence are not yet implemented.
- No semantic retrieval benchmarks are claimed.

[Back to Main Project](../../../README.md)
