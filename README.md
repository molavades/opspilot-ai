
# OpsPilot AI

### Real-Time Agentic AI Platform for Data Operations and Incident Investigation

![Python](https://img.shields.io/badge/Python-3776AB?style=flat-square&logo=python&logoColor=white)
![Apache Kafka](https://img.shields.io/badge/Apache%20Kafka-231F20?style=flat-square&logo=apachekafka&logoColor=white)
![PostgreSQL](https://img.shields.io/badge/PostgreSQL-4169E1?style=flat-square&logo=postgresql&logoColor=white)
![Docker](https://img.shields.io/badge/Docker-2496ED?style=flat-square&logo=docker&logoColor=white)
![Pydantic](https://img.shields.io/badge/Pydantic-E92063?style=flat-square)
![Status](https://img.shields.io/badge/Status-Active%20Development-orange?style=flat-square)
![Phase](https://img.shields.io/badge/Phase%201-Implemented-success?style=flat-square)

## Project Overview

OpsPilot AI is an event-driven platform designed to automate data pipeline incident detection, root cause investigation, and evidence-based remediation recommendations.

The platform combines real-time data streaming, operational databases, retrieval-augmented generation (RAG), and agentic AI orchestration to reduce manual investigation efforts in enterprise data operations.

The current implementation provides a working real-time ETL and incident detection foundation. AI investigation capabilities are being developed incrementally.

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

    subgraph P1["Phase 1 - Implemented"]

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

    subgraph P2["Future AI Investigation Layer"]

        P["LangGraph Investigation Worker"]
        Q["Hybrid RAG Retrieval"]
        R[("PostgreSQL and pgvector")]
        S["Read-only SQL Tools"]
        T["LLM Root Cause Analysis"]
        U["Evidence Verification"]
        V["Human Review"]
        W["FastAPI and SSE"]
        X["Real-time Dashboard"]

        P --> Q
        P --> S
        Q <--> R
        Q --> T
        S --> T
        T --> U
        U --> V
        U --> W
        W --> X

    end

    N -.-> P

    classDef implemented fill:#dcfce7,stroke:#16a34a,color:#14532d;
    classDef streaming fill:#dbeafe,stroke:#2563eb,color:#1e3a8a;
    classDef planned fill:#ede9fe,stroke:#7c3aed,color:#4c1d95;

    class A,B,C,D,E,H,I,J,K,L,M,N,O implemented;
    class F,G streaming;
    class P,Q,R,S,T,U,V,W,X planned;
```

**Green and blue:** Implemented Phase 1 components.

**Purple:** Planned AI, retrieval, and application components.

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

The diagram shows the primary database entities and their relationships. The SQL migration contains the complete schema.

## Key Features

### Implemented - Phase 1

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

### Upcoming AI Capabilities

- Document ingestion and semantic chunking.
- Embedding model integration.
- PostgreSQL pgvector similarity search.
- Hybrid semantic and keyword retrieval.
- LangGraph agent orchestration.
- Read-only operational SQL tools.
- Evidence-grounded LLM diagnosis.
- Hallucination prevention and response validation.
- Human-in-the-loop approval.
- FastAPI backend and SSE streaming.
- Real-time incident dashboard.
- LLM evaluation and observability.
- CI/CD and cloud deployment.

## Technology Stack

| Layer | Technology | Purpose | Status |
|---|---|---|---|
| Programming | Python | Application and ETL development | Implemented |
| Event Streaming | Apache Kafka | Real-time event communication | Implemented |
| Kafka Client | confluent-kafka | Event publishing and consumption | Implemented |
| Database | PostgreSQL | Operational data and incident storage | Implemented |
| Database Driver | Psycopg | Python database connectivity | Implemented |
| Validation | Pydantic | Typed event contracts | Implemented |
| Configuration | python-dotenv | Environment configuration | Implemented |
| Infrastructure | Docker Compose | Local service orchestration | Implemented |
| Vector Database | pgvector | Semantic vector retrieval | Infrastructure ready |
| RAG | Hybrid Retrieval | Operational knowledge retrieval | Planned |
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
| Pydantic schemas | Validates event contracts between services |
| UUID event identifiers | Supports duplicate event detection |
| Manual offset commits | Acknowledges events after successful persistence |
| Database transactions | Maintains consistency across event, incident, and job creation |
| Idempotent writes | Prevents duplicate database side effects during replay |
| Dead-letter topic | Isolates invalid events from normal processing |
| JSONB event storage | Supports flexible event payloads and SQL queries |
| PostgreSQL and pgvector | Combines operational and future semantic data storage |
| Durable investigation jobs | Separates ingestion from future long-running AI inference |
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
│       └── etl.py
│
├── migrations/
│   └── 001_initial_schema.sql
│
├── data/
│   └── sample_data/
│       ├── customers_ok.csv
│       └── customers_bad.csv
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
| 001_initial_schema.sql | PostgreSQL schema and database constraints |
| docker-compose.yml | PostgreSQL and Kafka infrastructure |
| pyproject.toml | Python packaging and dependency management |

The repository structure will evolve as additional application modules, automated tests, evaluation datasets, and deployment configurations are implemented.

## Getting Started

### Prerequisites

- Python 3.12 recommended
- Git
- Docker Desktop
- Docker Compose

An LLM API key is not required for the Phase 1 implementation.

### 1. Clone the repository

```bash
git clone https://github.com/molavades/opspilot-ai.git
cd opspilot-ai
```

### 2. Create a Python virtual environment

Windows PowerShell:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

### 3. Install dependencies

```bash
python -m pip install -e .
```

### 4. Configure environment variables

```powershell
Copy-Item .env.example .env
```

Configure local development credentials in `.env`.

For an existing installation, retain the existing `.env` rather than overwriting it.

Never commit actual credentials or API keys to GitHub.

### 5. Start infrastructure

```bash
docker compose up -d
docker compose ps
```

### 6. Initialize the database

Windows PowerShell:

```powershell
Get-Content -Raw .\migrations\001_initial_schema.sql | docker compose exec -T postgres psql -U opspilot -d opspilot -v ON_ERROR_STOP=1
```

Enable the pgvector extension:

```bash
docker compose exec postgres psql -U opspilot -d opspilot -c "CREATE EXTENSION IF NOT EXISTS vector;"
```

### 7. Create Kafka topics

```bash
docker compose exec kafka /opt/kafka/bin/kafka-topics.sh --bootstrap-server kafka:19092 --create --if-not-exists --topic pipeline.events --partitions 3 --replication-factor 1
```

```bash
docker compose exec kafka /opt/kafka/bin/kafka-topics.sh --bootstrap-server kafka:19092 --create --if-not-exists --topic pipeline.dlq --partitions 1 --replication-factor 1
```

### 8. Start the Kafka consumer

Terminal 1:

```bash
python -m opspilot.consumer
```

### 9. Execute a successful pipeline

Terminal 2:

```bash
python -m opspilot.etl --file data/sample_data/customers_ok.csv
```

### 10. Simulate a pipeline failure

```bash
python -m opspilot.etl --file data/sample_data/customers_bad.csv
```

The malformed customer file intentionally contains a schema mismatch.

The consumer detects the failure, creates an incident, and queues an investigation job.

## Demonstrated Use Case

### Source Schema Mismatch

The customer ingestion pipeline expects the following source schema:

```text
customer_id, customer_name, email
```

The source system introduces an unexpected schema change:

```text
client_id, customer_name, email
```

The ETL pipeline detects the missing mandatory field and publishes a structured failure event.

The Kafka consumer processes the event and automatically creates:

- A pipeline execution event.
- A pipeline incident.
- A pending AI investigation job.

### Observed Consumer Output

```text
Listening to Kafka topic: pipeline.events
Event stored: pipeline.started
Incident created; investigation job queued
Event stored: pipeline.started
Event stored: pipeline.succeeded
```

The generated incident identifier has been omitted from this example.

This demonstrates automatic incident creation from an executing ETL pipeline, rather than manually generating an incident record.

## Reliability and Fault Handling

| Failure Scenario | Handling Strategy |
|---|---|
| Invalid source schema | ETL validation and structured failure event |
| Malformed Kafka message | Dead-letter topic |
| Duplicate event | Unique event ID and idempotent persistence |
| Duplicate incident | Unique pipeline run constraint |
| Database transaction failure | Do not commit the Kafka offset |
| Consumer restart | Resume from committed offsets |
| Kafka publication failure | Delivery acknowledgment and exception handling |
| Future AI service failure | Preserve queued investigation job |

The system uses at-least-once event consumption with idempotent database writes. It does not claim end-to-end exactly-once processing.

## Evaluation and Performance Metrics

The following metrics will be measured as the corresponding capabilities are developed.

| Metric | Purpose | Current Status |
|---|---|---|
| Event-to-incident latency | Measure real-time processing delay | Pending benchmark |
| Event throughput | Measure processing capacity | Pending benchmark |
| Replay correctness | Verify duplicate prevention | Pending formal benchmark |
| Retrieval Recall@K | Measure relevant document retrieval | Planned |
| Root cause accuracy | Evaluate AI diagnosis quality | Planned |
| Groundedness | Evaluate evidence-supported responses | Planned |
| P95 investigation latency | Measure end-to-end AI performance | Planned |
| Token cost per investigation | Evaluate LLM efficiency | Planned |

Actual benchmark results will be published after testing. No unverified performance results are claimed.

## Security and Governance

### Current Controls

- Environment-based configuration.
- Git exclusion of local credentials.
- Pydantic event validation.
- Parameterized SQL statements.
- Database constraints and transactions.
- Synthetic demonstration data.

### Planned Controls

- Read-only agent database permissions.
- Prompt injection protection.
- Sensitive data redaction.
- Evidence verification.
- Human approval before remediation.
- AI execution timeouts.
- Usage limits and audit logging.

## Development Roadmap

| Phase | Description | Status |
|---|---|---|
| Phase 1 | Infrastructure, ETL, Kafka, and incident processing | Completed |
| Phase 2 | Document ingestion, embeddings, and RAG | Next |
| Phase 3 | LangGraph agentic investigation | Planned |
| Phase 4 | FastAPI and real-time dashboard | Planned |
| Phase 5 | Evaluation, testing, and observability | Planned |
| Phase 6 | CI/CD and cloud deployment | Planned |

## Known Limitations

- Single-node Kafka infrastructure is intended for local development.
- Source data is synthetic.
- Database writes and Kafka publication are separate operations; a transactional outbox is a future enhancement.
- AI investigations are currently queued, not executed.
- Automated integration tests and formal performance benchmarks are under development.
- Cloud deployment has not yet been completed.

## Project Objectives

This project demonstrates practical engineering across:

- Data Engineering
- Real-Time Streaming Systems
- Distributed System Design
- Generative AI
- Retrieval-Augmented Generation
- Agentic AI
- LLMOps
- Software Engineering
- Production-Oriented AI Architecture

## Author

### Snehal Shivaji Molavade

Data Engineering | AI Engineering | Generative AI | LLM Engineering

Master of Science in Information Systems  
Northeastern University, Boston

[GitHub Profile](https://github.com/molavades)
