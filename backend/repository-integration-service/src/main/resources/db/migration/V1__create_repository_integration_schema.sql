-- Tables moved out of Project Service (dropped there in its V6, SCRUM-115).
-- project_id and owner_user_id refer to Project Service and User Service records, so they are
-- plain UUIDs without foreign keys across service boundaries.

CREATE TABLE oauth_states (
    state          VARCHAR(128) PRIMARY KEY,
    project_id     UUID NOT NULL,
    owner_user_id  UUID NOT NULL,
    provider       VARCHAR(50) NOT NULL
        CHECK (provider IN ('GITHUB', 'BITBUCKET')),
    expires_at     TIMESTAMPTZ NOT NULL,
    created_at     TIMESTAMPTZ NOT NULL DEFAULT now()
);

-- Lets expired sign-in attempts be deleted without a full scan.
CREATE INDEX idx_oauth_states_expires_at ON oauth_states (expires_at);

CREATE TABLE project_integrations (
    integration_id  UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    project_id      UUID NOT NULL,
    provider        VARCHAR(50) NOT NULL
        CHECK (provider IN ('GITHUB', 'BITBUCKET')),
    status          VARCHAR(50) NOT NULL DEFAULT 'ACTIVE'
        CHECK (status IN ('ACTIVE', 'INACTIVE')),
    created_at      TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at      TIMESTAMPTZ NOT NULL DEFAULT now(),
    -- Reconnecting reuses the row, so its integration_id (the credential key) stays stable.
    CONSTRAINT uq_project_integrations_project_id_provider UNIQUE (project_id, provider)
);

CREATE TABLE code_repositories (
    repository_id   UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    project_id      UUID NOT NULL,
    provider        VARCHAR(50) NOT NULL
        CHECK (provider IN ('GITHUB', 'BITBUCKET')),
    name            VARCHAR(255) NOT NULL,
    repository_url  VARCHAR(2048) NOT NULL,
    default_branch  VARCHAR(255) NOT NULL DEFAULT 'main',
    created_at      TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at      TIMESTAMPTZ NOT NULL DEFAULT now(),
    -- One linked repository per provider per project; linking again updates this row in place,
    -- so project_components.repository_id in Project Service keeps pointing at it.
    CONSTRAINT uq_code_repositories_project_id_provider UNIQUE (project_id, provider)
);
