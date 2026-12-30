-- Start a database transaction.
BEGIN;

-- Store the customer records loaded by the ETL pipeline.
CREATE TABLE IF NOT EXISTS customers (

    -- Each customer has a unique identifier.
    customer_id BIGINT PRIMARY KEY,

    -- Customer name cannot be NULL.
    customer_name TEXT NOT NULL,

    -- Customer email address.
    email TEXT NOT NULL,

    -- Track when the customer record was last updated.
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);


-- Store every validated Kafka execution event.
CREATE TABLE IF NOT EXISTS pipeline_events (

    -- Prevent the same event from being inserted twice.
    event_id UUID PRIMARY KEY,

    -- Connect events belonging to the same pipeline run.
    run_id UUID NOT NULL,

    -- Identify which pipeline generated the event.
    pipeline_id TEXT NOT NULL,

    -- Restrict events to supported lifecycle stages.
    event_type TEXT NOT NULL CHECK (
        event_type IN (
            'pipeline.started',
            'pipeline.succeeded',
            'pipeline.failed'
        )
    ),

    -- Timestamp when the source event occurred.
    event_time TIMESTAMPTZ NOT NULL,

    -- Store the complete event as JSON.
    payload JSONB NOT NULL,

    -- Track when the consumer stored the event.
    received_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);


-- Improve queries for events belonging to a pipeline run.
CREATE INDEX IF NOT EXISTS idx_pipeline_events_run
ON pipeline_events (run_id, event_time DESC);


-- Store failed pipeline incidents.
CREATE TABLE IF NOT EXISTS incidents (

    incident_id UUID PRIMARY KEY,

    -- Allow only one incident per pipeline run.
    run_id UUID NOT NULL UNIQUE,

    -- Associate the incident with the actual failure event.
    failure_event_id UUID NOT NULL UNIQUE
        REFERENCES pipeline_events(event_id),

    pipeline_id TEXT NOT NULL,

    error_code TEXT NOT NULL,

    error_message TEXT NOT NULL,

    -- Maintain incident lifecycle status.
    status TEXT NOT NULL DEFAULT 'OPEN'
        CHECK (status IN ('OPEN', 'RESOLVED')),

    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);


-- Durable queue for the future AI investigation worker.
CREATE TABLE IF NOT EXISTS investigation_jobs (

    job_id UUID PRIMARY KEY,

    -- Each incident receives only one investigation job.
    incident_id UUID NOT NULL UNIQUE
        REFERENCES incidents(incident_id),

    status TEXT NOT NULL DEFAULT 'PENDING'
        CHECK (
            status IN (
                'PENDING',
                'RUNNING',
                'COMPLETED',
                'FAILED'
            )
        ),

    attempts INTEGER NOT NULL DEFAULT 0,

    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);


-- Show the latest known event for each pipeline run.
CREATE OR REPLACE VIEW pipeline_runs AS

SELECT DISTINCT ON (run_id)

    run_id,
    pipeline_id,
    event_type AS latest_event,
    event_time AS latest_event_time

FROM pipeline_events

ORDER BY
    run_id,
    event_time DESC,
    received_at DESC,
    event_id DESC;


-- Save all schema changes.
COMMIT;