SELECT id, run_id, event_type
FROM event_queue
WHERE processed_at IS NULL
ORDER BY id
LIMIT 1
FOR UPDATE SKIP LOCKED;
