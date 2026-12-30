
# OpsPilot AI

### Real-Time Agentic AI Platform for Data Operations and Incident Investigation

![Python](https://img.shields.io/badge/Python-3776AB?style=flat-square&logo=python&logoColor=white)
![Kafka](https://img.shields.io/badge/Apache%20Kafka-231F20?style=flat-square&logo=apachekafka)
![PostgreSQL](https://img.shields.io/badge/PostgreSQL-4169E1?style=flat-square&logo=postgresql&logoColor=white)
![Docker](https://img.shields.io/badge/Docker-2496ED?style=flat-square&logo=docker&logoColor=white)
![Pydantic](https://img.shields.io/badge/Pydantic-E92063?style=flat-square)
![Status](https://img.shields.io/badge/Status-Active%20Development-orange?style=flat-square)
![Phase 1](https://img.shields.io/badge/Phase%201-Completed-success?style=flat-square)
![Phase 2](https://img.shields.io/badge/Phase%202-In%20Progress-blue?style=flat-square)

## Project Overview

OpsPilot AI is an event-driven platform designed to automate data pipeline incident detection, root cause investigation, and evidence-based remediation recommendations.

The target architecture combines real-time data streaming, operational databases, retrieval-augmented generation (RAG), and agentic AI orchestration to reduce manual investigation efforts in enterprise data operations.

The current implementation includes a working ETL pipeline, real-time incident detection, durable investigation jobs, and a structured RAG document ingestion foundation.

## Business Problem

Enterprise data engineering teams spend significant time manually investigating pipeline failures, reviewing operational logs, searching technical documentation, and identifying root causes.

OpsPilot AI aims to reduce these manual activities by automatically capturing operational failures, retrieving relevant technical knowledge, and generating evidence-supported investigation reports.

## System Architecture

```mermaid
flowchart TD

    subgraph P1["Phase 1 - Real-Time Incident Processing"]

        A["Source CSV Data"] --> B["Python ETL Pipeline"]

        B -->|Valid Records| C[("PostgreSQL Customer Data")]

        B --> D["Pydantic Event Validation"]
        D --> E["Kafka Producer"]
        E --> F["Kafka - pipeline.events"]
        F --> G["Kafka Consumer"]

        G --> H{"Valid Event and Key?"}

        H -->|No| I["Dead Letter Topic"]
        H -->|Yes| J[("Pipeline Events")]

        J --> K{"Pipeline Failed?"}
        K -->|Yes| L[("Incidents")]
        L --> M[("Investigation Jobs")]
        K -->|No| N["Normal Event Recorded"]

    end

    subgraph P2["Phase 2 - RAG Knowledge System"]

        O["Operational Runbooks"]
        P["Document Manifest"]
        Q["Python Document Ingestion"]
        R["Pydantic Metadata Validation"]
        S["SHA-256 Content Hashing"]
        T["Validated Document Objects"]

        O --> Q
        P --> Q
        Q --> R
        R --> S
        S --> T

        T -.-> U["Token-aware Chunking"]
        U --> V["Embedding Model"]
        V --> W[("PostgreSQL - pgvector")]

    end

    subgraph P3["Planned AI Investigation Layer"]

        X["LangGraph Investigation Worker"]
        Y["Hybrid Retrieval"]
        Z["Read-only SQL Tools"]
        AA["LLM Root Cause Analysis"]
        AB["Evidence Verification"]
        AC["Human Review"]
        AD["FastAPI and SSE"]
        AE["Real-time Dashboard"]

        X --> Y
        X --> Z
        Y <--> W
        Y --> AA
        Z --> AA
        AA --> AB
        AB --> AC
        AB --> AD
        AD --> AE

    end

    M -.-> X

    classDef implemented fill:#dcfce7,stroke:#16a34a,color:#14532d;
    classDef streaming fill:#dbeafe,stroke:#2563eb,color:#1e3a8a;
    classDef planned fill:#ede9fe,stroke:#7c3aed,color:#4c1d95;

    class A,B,C,D,G,H,I,J,K,L,M,N implemented;
    class E,F streaming;
    class O,P,Q,R,S,T implemented;
    class U,V,W,X,Y,Z,AA,AB,AC,AD,AE planned;
```

**Green and blue:** Implemented components.

**Purple:** Planned retrieval, AI investigation, and application components.

## Real-Time Event Processing

```mermaid
sequenceDiagram

    participant ETL as Python ETL
    participant Kafka as Apache Kafka
    participant Consumer as Kafka Consumer
    participant DB as PostgreSQL

    ETL->>Kafka: Publish pipeline.started
    Kafka-->>ETL: Delivery acknowledgment

    Kafka->>Consumer: Deliver start event
    Consumer->>DB: Persist event
    DB-->>Consumer: Transaction committed
    Consumer->>Kafka: Commit offset

    ETL->>ETL: Validate source data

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

The SQL migration contains the complete database schema.

## Key Features

### Phase 1 - Real-Time Incident Processing

- Python ETL pipeline and CSV schema validation.
- Apache Kafka producer and consumer.
- Pydantic lifecycle event contracts.
- Kafka delivery acknowledgments.
- PostgreSQL transactional persistence.
- Automatic pipeline failure detection.
- Incident creation and investigation job queuing.
- Idempotent event processing.
- Manual Kafka offset management.
- Dead-letter topic handling.
- Docker Compose infrastructure.

### Phase 2 - RAG Knowledge Foundation

- Structured operational troubleshooting runbooks.
- Manifest-driven document ingestion.
- Pydantic document metadata validation.
- Stable document identifiers.
- SHA-256 content fingerprinting.
- Duplicate document ID and filename detection.
- Source path validation.
- Command-line document ingestion and inspection.
- Embedding model selection for future retrieval.

For detailed implementation information, see the [RAG module documentation](src/opspilot/rag/README.md).

### Upcoming Capabilities

- Token-aware document chunking.
- Embedding generation and caching.
- PostgreSQL pgvector storage.
- HNSW vector indexing.
- Hybrid retrieval and reranking.
- LangGraph agent orchestration.
- Read-only SQL investigation tools.
- Evidence-grounded LLM responses.
- Human-in-the-loop approval.
- FastAPI and server-sent events.
- Real-time incident dashboard.
- LLM evaluation and observability.
- CI/CD and cloud deployment.

## Technology Stack

| Layer | Technology | Purpose | Status |
|---|---|---|---|
| Programming | Python | Application development | Implemented |
| Streaming | Apache Kafka | Event-driven processing | Implemented |
| Kafka Client | confluent-kafka | Producer and consumer | Implemented |
| Database | PostgreSQL | Operational data | Implemented |
| Database Driver | Psycopg | Database connectivity | Implemented |
| Validation | Pydantic | Events and document metadata | Implemented |
| Configuration | python-dotenv | Environment configuration | Implemented |
| Knowledge Source | Markdown and JSON | Operational runbooks | Implemented |
| Document Hashing | SHA-256 | Document change detection | Implemented |
| Infrastructure | Docker Compose | Local infrastructure | Implemented |
| Embedding Model | text-embedding-3-small | Semantic representation | Selected |
| Vector Database | pgvector | Similarity search | Extension ready |
| RAG | Hybrid Retrieval | Knowledge retrieval | In progress |
| Orchestration | LangGraph | Agent workflows | Planned |
| Backend | FastAPI | REST APIs | Planned |
| Streaming API | SSE | Live application updates | Planned |
| Evaluation | LangSmith and Python | Tracing and evaluation | Planned |
| CI/CD | GitHub Actions | Automated testing | Planned |

## Engineering Design Decisions

| Decision | Rationale |
|---|---|
| Event-driven architecture | Decouple ETL execution from AI investigation |
| Kafka message keys | Preserve event ordering within individual runs |
| Manual offset commits | Acknowledge events after durable processing |
| PostgreSQL transactions | Maintain consistent event and incident records |
| Unique event identifiers | Prevent duplicate processing side effects |
| Dead-letter topic | Isolate invalid events |
| Pydantic schemas | Enforce reliable data contracts |
| JSONB storage | Preserve flexible operational event payloads |
| Manifest-driven ingestion | Maintain consistent knowledge metadata |
| Stable document IDs | Enable source attribution and tracking |
| SHA-256 fingerprinting | Support future incremental re-indexing |
| PostgreSQL and pgvector | Combine relational and semantic storage |
| Separate investigation worker | Prevent long-running AI operations from blocking event ingestion |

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
│           ├── ingestion.py
│           └── README.md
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
├── migrations/
│   └── 001_initial_schema.sql
│
├── docker-compose.yml
├── pyproject.toml
├── .env.example
├── .gitignore
└── README.md
```

## Module Responsibilities

| Module | Responsibility |
|---|---|
| config.py | Environment configuration and database connectivity |
| events.py | Pydantic pipeline lifecycle events |
| producer.py | Kafka event publication |
| consumer.py | Event persistence and incident detection |
| etl.py | Customer data extraction, validation and loading |
| rag/models.py | Document and metadata validation contracts |
| rag/ingestion.py | Document loading, validation, and hashing |
| manifest.json | Runbook registry and metadata |
| 001_initial_schema.sql | PostgreSQL database schema |
| docker-compose.yml | Local infrastructure configuration |

## Getting Started

### Prerequisites

- Python 3.12 recommended
- Git
- Docker Desktop
- Docker Compose

No paid LLM API calls are required for the current implementation.

### 1. Clone the Repository

```bash
git clone https://github.com/molavades/opspilot-ai.git
cd opspilot-ai
```

### 2. Create a Virtual Environment

Windows PowerShell:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

### 3. Install Dependencies

```bash
python -m pip install -e .
```

### 4. Configure Environment Variables

```powershell
Copy-Item .env.example .env
```

Configure local credentials in `.env`. For an existing installation, retain the existing environment file.

### 5. Start Infrastructure

```bash
docker compose up -d
docker compose ps
```

### 6. Initialize PostgreSQL

```powershell
Get-Content -Raw .\migrations\001_initial_schema.sql | docker compose exec -T postgres psql -U opspilot -d opspilot -v ON_ERROR_STOP=1
```

```bash
docker compose exec postgres psql -U opspilot -d opspilot -c "CREATE EXTENSION IF NOT EXISTS vector;"
```

### 7. Create Kafka Topics

```bash
docker compose exec kafka /opt/kafka/bin/kafka-topics.sh --bootstrap-server kafka:19092 --create --if-not-exists --topic pipeline.events --partitions 3 --replication-factor 1
```

```bash
docker compose exec kafka /opt/kafka/bin/kafka-topics.sh --bootstrap-server kafka:19092 --create --if-not-exists --topic pipeline.dlq --partitions 1 --replication-factor 1
```

### 8. Start the Consumer

Terminal 1:

```bash
python -m opspilot.consumer
```

### 9. Execute the ETL Pipeline

Terminal 2:

```bash
python -m opspilot.etl --file data/sample_data/customers_ok.csv
```

Simulate a failure:

```bash
python -m opspilot.etl --file data/sample_data/customers_bad.csv
```

### 10. Execute Knowledge Document Ingestion

```bash
python -m opspilot.rag.ingestion
```

Inspect a specific runbook:

```bash
python -m opspilot.rag.ingestion --show RB-001
```

The current ingestion module loads and validates documents in memory. Embedding generation and vector persistence will be implemented in subsequent steps.

## Demonstrated Use Case

### Customer Schema Mismatch

Expected source schema:

```text
customer_id, customer_name, email
```

Incoming source schema:

```text
client_id, customer_name, email
```

The ETL pipeline identifies the missing mandatory column and publishes a structured failure event.

The consumer automatically creates:

- A pipeline failure event.
- An incident record.
- A pending AI investigation job.

The corresponding troubleshooting runbook, RB-001, is available in the knowledge base for future semantic retrieval.

### Observed Consumer Output

```text
Listening to Kafka topic: pipeline.events
Event stored: pipeline.started
Incident created; investigation job queued
Event stored: pipeline.started
Event stored: pipeline.succeeded
```

The incident identifier has been omitted.

### Document Ingestion Example

```text
Loaded 3 document(s).
RB-001 | SCHEMA_MISMATCH
RB-002 | INVALID_CUSTOMER_ID
RB-003 | DATA_QUALITY_ERROR
```

The actual ingestion output also includes character counts and content hash prefixes.

## Reliability and Fault Handling

| Failure Scenario | Handling Strategy |
|---|---|
| Source schema mismatch | Structured failure event |
| Invalid Kafka event | Dead-letter topic |
| Duplicate event | Idempotent database persistence |
| Duplicate incident | Unique run ID constraint |
| Database failure | Avoid committing the Kafka offset |
| Consumer restart | Resume from committed offsets |
| Invalid document metadata | Pydantic validation error |
| Duplicate runbook ID | Reject invalid manifest |
| Empty runbook | Reject document ingestion |
| Invalid document path | Restrict access to knowledge directory |
| Updated document | Calculate updated content fingerprint |

The application implements at-least-once event consumption with idempotent database writes, rather than claiming end-to-end exactly-once processing.

## Evaluation Strategy

| Metric | Purpose | Status |
|---|---|---|
| Event-to-incident latency | Real-time processing performance | Pending benchmark |
| Event throughput | Processing capacity | Pending benchmark |
| Replay correctness | Duplicate prevention | Pending formal benchmark |
| Document ingestion correctness | Metadata and content validation | Smoke-tested |
| Content hash stability | Deterministic document fingerprints | Verification available |
| Recall@K | Relevant evidence retrieval | Planned |
| Mean Reciprocal Rank | Retrieval ranking quality | Planned |
| Root cause accuracy | Diagnosis correctness | Planned |
| Groundedness | Evidence-supported answers | Planned |
| P95 investigation latency | End-to-end performance | Planned |
| Cost per investigation | Model usage efficiency | Planned |

Actual benchmark results will be added as evaluation components are implemented.

## Security and Governance

### Current Controls

- Environment-based configuration.
- Git exclusion of credentials.
- Pydantic input validation.
- Parameterized SQL statements.
- Transactional database writes.
- Document path validation.
- Synthetic operational data.

### Planned Controls

- Read-only agent tools.
- Prompt injection protection.
- Sensitive data redaction.
- Evidence verification.
- Human approval.
- Execution timeouts and token budgets.
- AI audit logging.

## Development Roadmap

| Phase | Description | Status |
|---|---|---|
| Phase 1 | Infrastructure, ETL, Kafka and incident processing | Completed |
| Phase 2.1 | RAG fundamentals, document ingestion and model selection | Implemented |
| Phase 2.2 | Tokenization, chunking and embedding generation | Next |
| Phase 2.3 | PostgreSQL pgvector storage | Planned |
| Phase 2.4 | Semantic and hybrid retrieval | Planned |
| Phase 2.5 | Retrieval evaluation | Planned |
| Phase 3 | LangGraph agentic investigation | Planned |
| Phase 4 | FastAPI and real-time dashboard | Planned |
| Phase 5 | Evaluation and observability | Planned |
| Phase 6 | CI/CD and cloud deployment | Planned |

## Known Limitations

- Single-node Kafka infrastructure is designed for local development.
- Source data and runbooks are synthetic.
- Database writes and Kafka publication are separate operations.
- Document ingestion currently operates in memory.
- Embedding generation and vector retrieval are under development.
- AI investigation jobs are queued but not yet executed.
- Cloud deployment and formal benchmarks are pending.

## Author

**Snehal Shivaji Molavade**

Data Engineering | AI Engineering | Generative AI | LLM Engineering

Master of Science in Information Systems  
Northeastern University, Boston

[GitHub Profile](https://github.com/molavades)
