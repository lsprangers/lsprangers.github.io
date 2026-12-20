SELECT job_id
FROM job_executions
WHERE run_id = %(run_id)s
  AND status = 'COMPLETED';
