CREATE TABLE IF NOT EXISTS jobs (
    job_id UUID PRIMARY KEY,
    name TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS job_dependencies (
    upstream_job_id UUID NOT NULL REFERENCES jobs(job_id),
    downstream_job_id UUID NOT NULL REFERENCES jobs(job_id),
    PRIMARY KEY (upstream_job_id, downstream_job_id),
    CHECK (upstream_job_id <> downstream_job_id)
);

CREATE TABLE IF NOT EXISTS job_executions (
    run_id UUID PRIMARY KEY,
    job_id UUID NOT NULL REFERENCES jobs(job_id),
    event_id UUID NOT NULL UNIQUE,
    status TEXT NOT NULL DEFAULT 'QUEUED'
        CHECK (status IN (
            'QUEUED',
            'DISPATCHING',
            'RUNNING',
            'COMPLETED',
            'FAILED'
        )),
    requested_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    lease_expires_at TIMESTAMPTZ
);

CREATE TABLE IF NOT EXISTS event_queue (
    id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    run_id UUID NOT NULL REFERENCES job_executions(run_id),
    event_type TEXT NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    processed_at TIMESTAMPTZ
);

CREATE TABLE IF NOT EXISTS outbox (
    id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    execution_id UUID NOT NULL REFERENCES job_executions(run_id),
    event_type TEXT NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    processed_at TIMESTAMPTZ
);

CREATE INDEX IF NOT EXISTS idx_job_dependencies_downstream
    ON job_dependencies(downstream_job_id);

CREATE INDEX IF NOT EXISTS idx_job_executions_job_status
    ON job_executions(job_id, status);

CREATE INDEX IF NOT EXISTS idx_event_queue_pending
    ON event_queue(id)
    WHERE processed_at IS NULL;

CREATE INDEX IF NOT EXISTS idx_outbox_pending
    ON outbox(id)
    WHERE processed_at IS NULL;