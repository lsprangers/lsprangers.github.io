INSERT INTO event_queue (run_id, event_type, created_at)
VALUES (%(run_id)s, 'UNRECOGNIZED_EVENT', NOW());
