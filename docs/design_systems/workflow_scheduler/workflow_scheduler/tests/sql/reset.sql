TRUNCATE TABLE event_queue, outbox, job_executions, job_dependencies, jobs RESTART IDENTITY CASCADE;
