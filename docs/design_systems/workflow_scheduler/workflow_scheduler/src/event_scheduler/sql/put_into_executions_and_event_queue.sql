
-- Insert a new row into job executions. If the job
--  or event exists already, just do nothing
WITH inserted AS (
    INSERT INTO job_executions (
        run_id,
        job_id,
        event_id,
        status,
        requested_at
    )
    VALUES (
        gen_random_uuid(),
        %(job_id)s,
        %(event_id)s,
        'QUEUED',
        NOW()
    )
    -- if already exists, do nothing
    ON CONFLICT (event_id) DO NOTHING
    RETURNING run_id
),
scheduled AS (
    INSERT INTO event_queue (
        run_id,
        event_type,
        created_at
    )
    SELECT
        run_id,
        'DISPATCH_REQUESTED',
        NOW()
    FROM inserted
    RETURNING run_id
)
SELECT run_id FROM scheduled;
