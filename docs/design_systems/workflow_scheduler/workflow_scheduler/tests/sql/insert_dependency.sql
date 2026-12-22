INSERT INTO job_dependencies (upstream_job_id, downstream_job_id)
VALUES (%(upstream)s, %(downstream)s);
