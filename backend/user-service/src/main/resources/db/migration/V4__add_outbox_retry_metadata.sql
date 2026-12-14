ALTER TABLE outbox_events
    ADD COLUMN next_attempt_at TIMESTAMPTZ,
    ADD COLUMN last_error VARCHAR(255);

CREATE INDEX idx_outbox_events_ready
    ON outbox_events (next_attempt_at, created_at)
    WHERE published_at IS NULL;
