
# OpsPilot AI

### Real-Time Agentic AI Platform for Data Operations and Incident Investigation

![Python](https://img.shields.io/badge/Python-3776AB?style=flat-square&logo=python&logoColor=white)
![Apache Kafka](https://img.shields.io/badge/Apache%20Kafka-231F20?style=flat-square&logo=apachekafka&logoColor=white)
![PostgreSQL](https://img.shields.io/badge/PostgreSQL-4169E1?style=flat-square&logo=postgresql&logoColor=white)
![Docker](https://img.shields.io/badge/Docker-2496ED?style=flat-square&logo=docker&logoColor=white)
![Pydantic](https://img.shields.io/badge/Pydantic-E92063?style=flat-square)
![RAG](https://img.shields.io/badge/RAG-In%20Development-purple?style=flat-square)
![Status](https://img.shields.io/badge/Status-Active%20Development-orange?style=flat-square)
![Phase 1](https://img.shields.io/badge/Phase%201-Completed-success?style=flat-square)
![Phase 2](https://img.shields.io/badge/Phase%202-In%20Progress-blue?style=flat-square)

## Project Overview

OpsPilot AI is an event-driven platform designed to automate enterprise data pipeline incident detection, root cause investigation, and evidence-based remediation recommendations.

The target architecture combines real-time event streaming, operational databases, retrieval-augmented generation (RAG), and agentic AI orchestration to reduce manual investigation efforts in enterprise data operations.

The current implementation provides a working real-time ETL and incident detection foundation, along with a structured document ingestion system for operational knowledge retrieval.

### Current Milestone

- Phase 1: Real-time infrastructure and incident processing completed.
- Phase 2, Step 1: RAG document ingestion and knowledge foundation implemented.
- Next: Token-aware chunking, embedding generation, and vector storage.

## Business Problem

Enterprise organizations operate numerous data pipelines that support business reporting, analytics, and machine learning applications.

When a pipeline fails, engineers manually:

- Investigate execution logs.
- Analyze source data changes.
- Query operational databases.
- Search technical documentation.
- Identify downstream dependencies.
- Determine root causes.
- Recommend remediation actions.

OpsPilot AI aims to automate these investigation activities while maintaining reliability, explainability, security, and human oversight.

## System Architecture

```mermaid
flowchart TD

    subgraph P1["Phase 1 - Real-Time Event Processing"]

        A["Source CSV Data"]
        B["Python ETL Pipeline"]
        C["Schema Validation"]
        D[("PostgreSQL - Customer Data")]
        E["Pydantic Event Schema"]
        F["Kafka Producer"]
        G["Apache Kafka - pipeline.events"]
        H["Kafka Consumer"]
        I{"Valid Event and Key?"}
        J["Dead Letter Topic"]
        K[("Pipeline Events")]
        L{"Pipeline Failed?"}
        M[("Incidents")]
        N[("Investigation Jobs")]

        A --> B
        B --> C
        C -->|Valid Records| D

        B -->|Lifecycle Events| E
        E --> F
        F --> G
        G --> H
        H --> I

        I -->|Invalid| J
        I -->|Valid| K
        K --> L
        L -->|Yes| M
        M --> N
        L -->|No| O["Normal Event Recorded"]

    end

    subgraph P2["Phase 2 - RAG Knowledge Foundation"]

        R1["Operational Runbooks"]
        R2["Document Metadata Manifest"]
        R3["Python Document Ingestion"]
        R4["Pydantic Document Validation"]
        R5["Duplicate Detection and SHA-256 Hashing"]
        R6["Validated Document Objects"]

        R1 --> R3
        R2 --> R3
        R3 --> R4
        R4 --> R5
        R5 --> R6

    end

    subgraph P3["Planned RAG Indexing and Retrieval"]

        R7["Token-aware Chunking"]
        R8["Embedding Model"]
        R9[("PostgreSQL and pgvector")]
        R10["Hybrid Retrieval"]

        R7 --> R8
        R8 --> R9
        R10 <--> R9

    end

    subgraph P4["Planned AI Investigation Layer"]

        P["LangGraph Investigation Worker"]
        S["Read-only SQL Tools"]
        T["LLM Root Cause Analysis"]
        U["Evidence Verification"]
        V["Human Review"]
        W["FastAPI and SSE"]
        X["Real-time Dashboard"]

        P --> R10
        P --> S
        R10 --> T
        S --> T
        T --> U
        U --> V
        U --> W
        W --> X

    end

    R6 -.-> R7
    N -.-> P

    classDef implemented fill:#dcfce7,stroke:#16a34a,color:#14532d;
    classDef streaming fill:#dbeafe,stroke:#2563eb,color:#1e3a8a;
    classDef knowledge fill:#fef3c7,stroke:#d97706,color:#78350f;
    classDef planned fill:#ede9fe,stroke:#7c3aed,color:#4c1d95;

    class A,B,C,D,E,H,I,J,K,L,M,N,O implemented;
    class F,G streaming;
    class R1,R2,R3,R4,R5,R6 knowledge;
    class R7,R8,R9,R10,P,S,T,U,V,W,X planned;
```

### Architecture Legend

- Green: Implemented ETL and operational database components.
- Blue: Implemented real-time Kafka infrastructure.
- Yellow: Implemented RAG document ingestion components.
- Purple: Planned retrieval, AI orchestration, and application components.
- Dashed connections: Future integrations.

## Real-Time Event Processing Flow

```mermaid
sequenceDiagram

    participant ETL as Python ETL
    participant Kafka as Apache Kafka
    participant Consumer as Kafka Consumer
    participant DB as PostgreSQL

    ETL->>Kafka: Publish pipeline.started
    Kafka-->>ETL: Delivery acknowledgment

    Kafka->>Consumer: Deliver start event
    Consumer->>DB: Persist execution event
    DB-->>Consumer: Transaction committed
    Consumer->>Kafka: Commit offset

    ETL->>ETL: Validate source schema

    alt Successful pipeline

        ETL->>DB: Load customer records
        DB-->>ETL: Transaction committed

        ETL->>Kafka: Publish pipeline.succeeded
        Kafka->>Consumer: Deliver success event

        Consumer->>DB: Store success event
        DB-->>Consumer: Transaction committed
        Consumer->>Kafka: Commit offset

    else Failed pipeline

        ETL->>Kafka: Publish pipeline.failed
        Kafka->>Consumer: Deliver failure event

        Consumer->>DB: Begin transaction
        Consumer->>DB: Store failure event
        Consumer->>DB: Create incident
        Consumer->>DB: Queue investigation job

        DB-->>Consumer: Transaction committed
        Consumer->>Kafka: Commit offset

    end
```

## RAG Knowledge Architecture

The RAG system separates offline knowledge indexing from online incident retrieval.

```mermaid
flowchart LR

    subgraph Offline["Offline Knowledge Indexing"]

        A["Markdown Runbooks"]
        B["Metadata Manifest"]
        C["Document Loader"]
        D["Metadata Validation"]
        E["Content Hashing"]
        F["Validated Documents"]
        G["Document Chunking"]
        H["Embedding Generation"]
        I[("Vector Database")]

        A --> C
        B --> C
        C --> D
        D --> E
        E --> F
        F -.-> G
        G --> H
        H --> I

    end

    subgraph Online["Planned Online Retrieval"]

        J["Incoming Incident"]
        K["Query Embedding"]
        L["Similarity and Hybrid Search"]
        M["Relevant Evidence"]
        N["LLM Generation"]
        O["Grounded Diagnosis"]

        J --> K
        K --> L
        L <--> I
        L --> M
        M --> N
        N --> O

    end

    classDef active fill:#dcfce7,stroke:#16a34a,color:#14532d;
    classDef planned fill:#ede9fe,stroke:#7c3aed,color:#4c1d95;

    class A,B,C,D,E,F active;
    class G,H,I,J,K,L,M,N,O planned;
```

### Current Knowledge Ingestion Workflow

1. Read operational Markdown runbooks.
2. Load the document metadata manifest.
3. Validate metadata using Pydantic.
4. Detect duplicate document identifiers and filenames.
5. Validate document source paths.
6. Extract and normalize document text.
7. Calculate deterministic SHA-256 content fingerprints.
8. Produce validated document objects for future chunking and embedding.

### Why Separate Indexing from Retrieval?

Documents are indexed when they are introduced or updated, while query retrieval takes place during incident investigation.

This design avoids regenerating all document embeddings for every incoming incident and supports independent knowledge-base lifecycle management.

## Database Architecture

```mermaid
erDiagram

    PIPELINE_EVENTS ||--o| INCIDENTS : triggers
    INCIDENTS ||--o| INVESTIGATION_JOBS : queues

    CUSTOMERS {
        bigint customer_id PK
        text customer_name
        text email
        timestamptz updated_at
    }

    PIPELINE_EVENTS {
        uuid event_id PK
        uuid run_id
        text pipeline_id
        text event_type
        timestamptz event_time
        jsonb payload
    }

    INCIDENTS {
        uuid incident_id PK
        uuid run_id UK
        uuid failure_event_id FK
        text pipeline_id
        text error_code
        text error_message
        text status
    }

    INVESTIGATION_JOBS {
        uuid job_id PK
        uuid incident_id FK
        text status
        integer attempts
    }
```

The diagram represents the primary operational entities and their relationships. The SQL migration contains the complete database schema.

Additional document, chunk, and embedding tables will be introduced during the vector storage implementation.

## Key Features

### Phase 1 - Real-Time Infrastructure

- Real-time event-driven architecture.
- Working Python ETL pipeline.
- CSV source schema validation.
- Apache Kafka producer and consumer.
- Pydantic-based event contracts.
- Kafka delivery acknowledgments.
- PostgreSQL transactional persistence.
- Automatic pipeline failure detection.
- Incident creation and investigation job queuing.
- Idempotent event processing.
- Manual Kafka offset management.
- Dead-letter topic handling.
- Docker Compose infrastructure.

### Phase 2 - RAG Knowledge Foundation

- Structured operational runbook knowledge base.
- Manifest-driven document ingestion.
- Pydantic document metadata validation.
- Stable document identifiers.
- Duplicate document and filename detection.
- SHA-256 document content fingerprinting.
- Document path validation.
- Empty document rejection.
- Structured document representations.
- Command-line document inspection.
- Embedding model selection based on cost, latency, and compatibility.

### Upcoming AI Capabilities

- Token-aware document chunking.
- Chunk size and overlap optimization.
- OpenAI embedding generation.
- PostgreSQL pgvector similarity search.
- HNSW vector indexing.
- Hybrid semantic and keyword retrieval.
- Document reranking.
- Retrieval evaluation.
- LangGraph agent orchestration.
- Read-only operational SQL tools.
- Evidence-grounded LLM diagnosis.
- Hallucination mitigation and response validation.
- Human-in-the-loop approval.
- FastAPI backend and SSE streaming.
- Real-time incident dashboard.
- LLM evaluation and observability.
- CI/CD and cloud deployment.

## Operational Knowledge Base

The current knowledge base contains synthetic operational runbooks representing controlled ETL failure scenarios.

| Document ID | Runbook | Associated Error |
|---|---|---|
| RB-001 | Customer Schema Mismatch | SCHEMA_MISMATCH |
| RB-002 | Invalid Customer Identifier | INVALID_CUSTOMER_ID |
| RB-003 | Mandatory Field Data Quality Failure | DATA_QUALITY_ERROR |

Each runbook includes:

- Incident symptoms.
- Possible root causes.
- Investigation procedures.
- Recommended remediation.
- Safety and operational guardrails.

### Document Metadata

Every ingested document follows a structured metadata contract.

```json
{
  "document_id": "RB-001",
  "title": "Customer Schema Mismatch",
  "filename": "schema_mismatch.md",
  "pipeline_id": "customer_ingestion",
  "error_code": "SCHEMA_MISMATCH"
}
```

Metadata supports future document filtering, source attribution, retrieval evaluation, and knowledge-base maintenance.

### Incremental Indexing Design

SHA-256 content fingerprints allow the indexing system to identify unchanged document content.

The future indexing pipeline will use document fingerprints together with metadata and embedding configuration to determine whether documents need to be reprocessed.

A content hash is used for exact change detection, while embeddings will be used for semantic similarity.

## Embedding Model Selection

| Criteria | Selected Configuration |
|---|---|
| Provider | OpenAI |
| Baseline Model | text-embedding-3-small |
| Default Dimensions | 1,536 |
| Maximum Input | 8,192 tokens |
| Target Similarity Metric | Cosine similarity |
| Target Vector Storage | PostgreSQL with pgvector |
| Status | Selected; integration upcoming |

### Selection Rationale

The baseline model was selected based on:

- Cost efficiency for repeated retrieval experiments.
- Suitability for technical document retrieval.
- Straightforward Python integration.
- Compatibility with standard pgvector HNSW indexing.
- Lower vector storage requirements than larger-dimensional alternatives.

The model will be evaluated against labeled incident queries before determining whether a larger embedding model or an alternative provider is necessary.

## Technology Stack

| Layer | Technology | Purpose | Status |
|---|---|---|---|
| Programming | Python | Application and ETL development | Implemented |
| Event Streaming | Apache Kafka | Real-time event communication | Implemented |
| Kafka Client | confluent-kafka | Event publishing and consumption | Implemented |
| Database | PostgreSQL | Operational data and incident storage | Implemented |
| Database Driver | Psycopg | Python database connectivity | Implemented |
| Validation | Pydantic | Event and document contracts | Implemented |
| Configuration | python-dotenv | Environment configuration | Implemented |
| Infrastructure | Docker Compose | Local service orchestration | Implemented |
| Knowledge Source | Markdown | Operational runbooks | Implemented |
| Document Registry | JSON Manifest | Document metadata and ingestion control | Implemented |
| Document Fingerprint | SHA-256 | Content change detection | Implemented |
| Embeddings | text-embedding-3-small | Semantic text representation | Selected |
| Vector Database | pgvector | Semantic vector retrieval | Infrastructure ready |
| RAG | Hybrid Retrieval | Operational knowledge retrieval | In Progress |
| Orchestration | LangGraph | Agentic investigation workflow | Planned |
| Backend | FastAPI | REST APIs | Planned |
| Streaming API | SSE | Real-time dashboard updates | Planned |
| Evaluation | LangSmith / Python | AI evaluation and tracing | Planned |
| CI/CD | GitHub Actions | Automated testing and deployment | Planned |

## Engineering Design Decisions

| Design Decision | Engineering Rationale |
|---|---|
| Event-driven architecture | Decouples data pipeline execution from AI investigation |
| Kafka partitions | Supports parallel event processing |
| Run ID message key | Preserves event ordering within a pipeline run |
| Pydantic schemas | Validates service and document contracts |
| UUID event identifiers | Supports duplicate event detection |
| Manual offset commits | Acknowledges events after successful persistence |
| Database transactions | Maintains consistency across event, incident, and job creation |
| Idempotent writes | Prevents duplicate database side effects during replay |
| Dead-letter topic | Isolates invalid events from normal processing |
| JSONB event storage | Supports flexible event payloads and SQL queries |
| PostgreSQL and pgvector | Combines operational and future semantic data storage |
| Durable investigation jobs | Separates ingestion from future long-running AI inference |
| Manifest-driven ingestion | Provides explicit document identity and metadata |
| SHA-256 hashing | Supports document change detection and incremental indexing |
| Separate indexing and retrieval | Avoids repeated document indexing during query processing |
| Modular RAG package | Supports independent testing and component reuse |
| Smaller embedding baseline | Establishes a cost-effective starting point for evaluation |
| Docker Compose | Ensures reproducible local infrastructure |

## Repository Structure

```text
opspilot-ai/
│
├── src/
│   └── opspilot/
│       ├── __init__.py
│       ├── config.py
│       ├── events.py
│       ├── producer.py
│       ├── consumer.py
│       ├── etl.py
│       │
│       └── rag/
│           ├── __init__.py
│           ├── models.py
│           └── ingestion.py
│
├── migrations/
│   └── 001_initial_schema.sql
│
├── data/
│   ├── sample_data/
│   │   ├── customers_ok.csv
│   │   └── customers_bad.csv
│   │
│   └── runbooks/
│       ├── manifest.json
│       ├── schema_mismatch.md
│       ├── invalid_customer_id.md
│       └── data_quality_error.md
│
├── docker-compose.yml
├── pyproject.toml
├── .env.example
├── .gitignore
└── README.md
```

### Module Responsibilities

| File | Responsibility |
|---|---|
| config.py | Environment configuration and database connections |
| events.py | Pydantic event contracts and validation rules |
| producer.py | Kafka event publication and delivery confirmation |
| consumer.py | Event consumption, persistence, and incident detection |
| etl.py | Source extraction, validation, transformation, and loading |
| rag/models.py | Pydantic document and metadata schemas |
| rag/ingestion.py | Manifest parsing, document loading, validation, and hashing |
| runbooks/manifest.json | Knowledge document registration and metadata |
| 001_initial_schema.sql | PostgreSQL schema and database constraints |
| docker