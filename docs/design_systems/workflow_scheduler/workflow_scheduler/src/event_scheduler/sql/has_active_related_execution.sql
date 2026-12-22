-- checks the requested job, all its transitive ancestors, 
--  and all its transitive descendants, but excludes sibling jobs
-- A --> B  -->
--              G
-- C --     --> 
-- A can run by itself, or with C
-- B can run by itself, or with C
-- C can run by itself, or with A or B separately, but not together
-- G can only run by itself

-- This SQL essentially finds all ancestor and descendant 
--  nodes, but doesn't include the entire component


WITH RECURSIVE
ancestors(job_id) AS (
    SELECT %(job_id)s::uuid

    UNION

    SELECT d.upstream_job_id
    FROM job_dependencies d
    JOIN ancestors a
      ON d.downstream_job_id = a.job_id
),
descendants(job_id) AS (
    SELECT %(job_id)s::uuid

    UNION

    SELECT d.downstream_job_id
    FROM job_dependencies d
    JOIN descendants c
      ON d.upstream_job_id = c.job_id
),
related AS (
    SELECT job_id FROM ancestors
    UNION
    SELECT job_id FROM descendants
)
SELECT EXISTS (
    SELECT 1
    FROM job_executions e
    JOIN related r ON e.job_id = r.job_id
    WHERE e.status IN ('DISPATCHING', 'RUNNING')
) AS blocked;
