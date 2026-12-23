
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
SELECT j.job_id
FROM jobs j
JOIN connected c ON c.job_id = j.job_id
ORDER BY j.job_id
FOR UPDATE OF j;
