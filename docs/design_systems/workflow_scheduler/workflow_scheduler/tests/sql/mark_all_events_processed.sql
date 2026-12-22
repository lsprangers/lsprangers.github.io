UPDATE event_queue SET processed_at = NOW() WHERE processed_at IS NULL;
