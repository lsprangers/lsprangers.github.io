
WITH reserved AS (
    UPDATE job_executions
    SET status = 'DISPATCHING'
    WHERE run_id = %(run_id)s
      AND status = 'QUEUED'
    RETURNING run_id
)
INSERT INTO outbox (
    execution_id,
    event_type,
    created_at
)
SELECT
    run_id,
    'DISPATCH_JOB',
    NOW()
FROM reserved
RETURNING execution_id;
