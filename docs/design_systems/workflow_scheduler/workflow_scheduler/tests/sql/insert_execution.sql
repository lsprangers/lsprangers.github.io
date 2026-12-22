INSERT INTO job_executions (run_id, job_id, event_id, status, requested_at)
VALUES (%(run_id)s, %(job_id)s, %(event_id)s, %(status)s, NOW());
