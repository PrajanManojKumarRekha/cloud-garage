CREATE TABLE oauth_states (
    state          VARCHAR(128) PRIMARY KEY,
    project_id     UUID NOT NULL REFERENCES projects (project_id),
    owner_user_id  UUID NOT NULL,
    provider       VARCHAR(50) NOT NULL
        CHECK (provider IN ('github', 'bitbucket')),
    expires_at     TIMESTAMPTZ NOT NULL,
    created_at     TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE INDEX idx_oauth_states_expires_at ON oauth_states (expires_at);
