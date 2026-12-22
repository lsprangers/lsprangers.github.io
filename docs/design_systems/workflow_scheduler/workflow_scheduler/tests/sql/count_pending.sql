SELECT COUNT(*) AS count FROM job_executions
WHERE job_id = %(job_id)s AND status IN ('QUEUED', 'DISPATCHING');
