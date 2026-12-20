SELECT downstream_job_id
FROM job_dependencies
WHERE upstream_job_id = %(job_id)s
ORDER BY downstream_job_id;
