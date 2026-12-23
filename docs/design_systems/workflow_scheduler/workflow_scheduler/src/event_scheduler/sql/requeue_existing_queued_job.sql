-- This looks to find all jobs apart of a recently completed job 
--  who are queued and re-insert them into the event queue for processing
WITH RECURSIVE connected(job_id) AS (
    SELECT %(job_id)s::uuid

    UNION

    SELECT
        CASE
            WHEN d.upstream_job_id = c.job_id
                THEN d.downstream_job_id
            ELSE d.upstream_job_id
        END
    FROM connected c
    JOIN job_dependencies d
      ON d.upstream_job_id = c.job_id
      OR d.downstream_job_id = c.job_id
)
INSERT INTO event_queue (
    run_id,
    event_type,
    created_at
)
SELECT
    e.run_id,
    'DISPATCH_REQUESTED',
    NOW()
FROM job_executions e
JOIN connected c ON c.job_id = e.job_id
WHERE e.status = 'QUEUED';
