UPDATE event_queue
SET processed_at = NOW()
WHERE id = %(event_id)s;
