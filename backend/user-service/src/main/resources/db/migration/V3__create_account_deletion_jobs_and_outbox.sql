CREATE TABLE account_deletion_jobs (
    id           UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id      UUID NOT NULL,
    status       VARCHAR(20) NOT NULL DEFAULT 'PENDING',
    requested_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    CONSTRAINT uq_account_deletion_jobs_user_id UNIQUE (user_id),
    CONSTRAINT chk_account_deletion_jobs_status CHECK (status IN ('PENDING'))
);

CREATE TABLE outbox_events (
    id               UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    aggregate_type   VARCHAR(100) NOT NULL,
    aggregate_id     UUID NOT NULL,
    event_type       VARCHAR(150) NOT NULL,
    payload          JSONB NOT NULL,
    created_at       TIMESTAMPTZ NOT NULL DEFAULT now(),
    published_at     TIMESTAMPTZ,
    publish_attempts INTEGER NOT NULL DEFAULT 0,
    CONSTRAINT chk_outbox_events_publish_attempts CHECK (publish_attempts >= 0),
    CONSTRAINT uq_outbox_events_deletion_requested UNIQUE (aggregate_id, event_type)
);

CREATE INDEX idx_outbox_events_unpublished
    ON outbox_events (created_at)
    WHERE published_at IS NULL;
