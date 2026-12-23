SELECT run_id, job_id, event_id, status, requested_at, lease_expires_at
FROM job_executions
WHERE run_id = %(run_id)s;