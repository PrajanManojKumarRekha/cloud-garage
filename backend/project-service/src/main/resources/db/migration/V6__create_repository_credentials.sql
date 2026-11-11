-- Store encrypted OAuth credentials for persistent access across restarts.
-- Separate table (not "normal" project_service tables per sprint 2 design).
-- Tokens are encrypted at rest; decryption happens only when needed in memory.
--
-- SCRUM-114: OAuth credentials were being lost on container restart because
-- they were stored only in InMemoryCredentialStore. This table enables persistence.

CREATE TABLE repository_credentials (
    integration_id UUID PRIMARY KEY,

    -- OAuth access token (required): AES-256-GCM encrypted, base64-encoded
    access_token_encrypted TEXT NOT NULL,

    -- OAuth refresh token (optional): AES-256-GCM encrypted, base64-encoded
    -- Some providers (e.g., GitHub) don't provide refresh tokens
    refresh_token_encrypted TEXT,

    -- Token expiration time (optional): when the access token expires
    -- Some providers (e.g., GitHub personal tokens) don't expire
    expires_at TIMESTAMP WITH TIME ZONE,

    -- Audit timestamps
    created_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT now(),
    updated_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT now(),

    -- Foreign key to project_integrations: credential belongs to one integration
    -- ON DELETE CASCADE: if integration is deleted, its credential is too
    CONSTRAINT fk_repository_credentials_integration
        FOREIGN KEY (integration_id)
        REFERENCES project_integrations(integration_id)
        ON DELETE CASCADE
);

-- Index for fast lookups during credential refresh
CREATE INDEX idx_repository_credentials_updated_at
    ON repository_credentials(updated_at);
