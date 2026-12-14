ALTER TABLE account_deletion_jobs
    DROP CONSTRAINT chk_account_deletion_jobs_status,
    DROP CONSTRAINT uq_account_deletion_jobs_user_id,
    ADD COLUMN updated_at TIMESTAMPTZ,
    ADD COLUMN processing_started_at TIMESTAMPTZ,
    ADD COLUMN completed_at TIMESTAMPTZ,
    ADD COLUMN failed_at TIMESTAMPTZ,
    ADD COLUMN failure_code VARCHAR(100);

UPDATE account_deletion_jobs
SET updated_at = requested_at
WHERE updated_at IS NULL;

ALTER TABLE account_deletion_jobs
    ALTER COLUMN updated_at SET DEFAULT now(),
    ALTER COLUMN updated_at SET NOT NULL,
    ADD CONSTRAINT chk_account_deletion_jobs_status
        CHECK (status IN ('PENDING', 'PROCESSING', 'COMPLETED', 'FAILED')),
    ADD CONSTRAINT chk_account_deletion_jobs_failure_code
        CHECK (failure_code IS NULL OR failure_code ~ '^[A-Z0-9_]+$'),
    ADD CONSTRAINT chk_account_deletion_jobs_terminal_state
        CHECK (
            (status = 'COMPLETED' AND completed_at IS NOT NULL
                AND failed_at IS NULL AND failure_code IS NULL)
            OR (status = 'FAILED' AND failed_at IS NOT NULL
                AND failure_code IS NOT NULL AND completed_at IS NULL)
            OR (status = 'PENDING' AND processing_started_at IS NULL
                AND completed_at IS NULL AND failed_at IS NULL AND failure_code IS NULL)
            OR (status = 'PROCESSING' AND processing_started_at IS NOT NULL
                AND completed_at IS NULL AND failed_at IS NULL AND failure_code IS NULL)
        );

CREATE UNIQUE INDEX uq_account_deletion_jobs_active_user
    ON account_deletion_jobs (user_id)
    WHERE status IN ('PENDING', 'PROCESSING');

CREATE INDEX idx_account_deletion_jobs_user_requested
    ON account_deletion_jobs (user_id, requested_at DESC);

CREATE INDEX idx_account_deletion_jobs_status_updated
    ON account_deletion_jobs (status, updated_at);
