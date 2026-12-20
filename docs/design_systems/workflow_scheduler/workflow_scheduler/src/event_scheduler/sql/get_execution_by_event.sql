SELECT run_id, job_id, status
FROM job_executions
WHERE event_id = %(event_id)s;
