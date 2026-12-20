WITH inserted AS (
    INSERT INTO job_executions (
        run_id,
        job_id,
        event_id,
        status,
        requested_at
    )
    SELECT
        gen_random_uuid(),
        %(job_id)s,
        %(event_id)s,
        'QUEUED',
        NOW()
    WHERE NOT EXISTS (
        SELECT 1
        FROM job_executions
        WHERE job_id = %(job_id)s
          --ignore a downstream job if one is already queued
          AND status IN ('QUEUED', 'DISPATCHING')
    )
    ON CONFLICT (event_id) DO NOTHING
    RETURNING run_id
)
INSERT INTO event_queue (
    run_id,
    event_type,
    created_at
)
SELECT
    run_id,
    'DISPATCH_REQUESTED',
    NOW()
FROM inserted;
