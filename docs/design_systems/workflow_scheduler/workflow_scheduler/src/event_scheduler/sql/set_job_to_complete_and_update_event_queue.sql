WITH completed AS (
    UPDATE job_executions
    SET status = 'COMPLETED'
    WHERE run_id = %(run_id)s
      AND status = 'RUNNING'
    RETURNING run_id
)
INSERT INTO event_queue (
    run_id,
    event_type,
    created_at
)
SELECT
    run_id,
    'EXECUTION_COMPLETED',
    NOW()
FROM completed
RETURNING run_id;
