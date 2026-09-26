CREATE EXTENSION IF NOT EXISTS pgcrypto;

CREATE TABLE projects (
    project_id        UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    owner_user_id     UUID NOT NULL,
    name              VARCHAR(255) NOT NULL,
    description       TEXT,
    architecture_type VARCHAR(50) NOT NULL DEFAULT 'unknown'
        CHECK (architecture_type IN ('monolith', 'microservices', 'serverless', 'hybrid', 'unknown')),
    created_at        TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at        TIMESTAMPTZ NOT NULL DEFAULT now(),
    deleted_at        TIMESTAMPTZ
);

CREATE INDEX idx_projects_owner_user_id ON projects (owner_user_id);

CREATE TABLE code_repositories (
    repository_id    UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    project_id       UUID NOT NULL REFERENCES projects (project_id),
    name              VARCHAR(255) NOT NULL,
    repository_url    VARCHAR(2048) NOT NULL,
    provider          VARCHAR(50) NOT NULL
        CHECK (provider IN ('github', 'gitlab', 'bitbucket')),
    default_branch    VARCHAR(255) NOT NULL DEFAULT 'main',
    created_at        TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at        TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE INDEX idx_code_repositories_project_id ON code_repositories (project_id);

CREATE TABLE project_components (
    component_id    UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    project_id      UUID NOT NULL REFERENCES projects (project_id),
    repository_id   UUID REFERENCES code_repositories (repository_id),
    name            VARCHAR(255) NOT NULL,
    description     TEXT,
    component_type  VARCHAR(50) NOT NULL
        CHECK (component_type IN ('service', 'frontend', 'gateway', 'worker', 'database', 'other')),
    technology      VARCHAR(100),
    source_path     VARCHAR(1024),
    created_at      TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at      TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE INDEX idx_project_components_project_id ON project_components (project_id);
CREATE INDEX idx_project_components_repository_id ON project_components (repository_id);

CREATE TABLE environments (
    environment_id    UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    project_id        UUID NOT NULL REFERENCES projects (project_id),
    name              VARCHAR(255) NOT NULL,
    environment_type  VARCHAR(50) NOT NULL
        CHECK (environment_type IN ('production', 'staging', 'development', 'other')),
    cloud_provider    VARCHAR(50)
        CHECK (cloud_provider IN ('aws', 'azure', 'gcp', 'on_prem', 'other')),
    created_at        TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at        TIMESTAMPTZ NOT NULL DEFAULT now(),
    CONSTRAINT uq_environments_project_id_name UNIQUE (project_id, name)
);

CREATE INDEX idx_environments_project_id ON environments (project_id);

CREATE TABLE project_integrations (
    integration_id        UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    project_id            UUID NOT NULL REFERENCES projects (project_id),
    integration_type      VARCHAR(50) NOT NULL
        CHECK (integration_type IN ('source_control', 'logs', 'metrics', 'traces', 'cloud', 'other')),
    provider              VARCHAR(100) NOT NULL,
    external_resource_id  VARCHAR(512),
    status                VARCHAR(50) NOT NULL DEFAULT 'active'
        CHECK (status IN ('active', 'inactive', 'error')),
    created_at            TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at            TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE INDEX idx_project_integrations_project_id ON project_integrations (project_id);

CREATE TABLE component_relationships (
    relationship_id      UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    project_id           UUID NOT NULL REFERENCES projects (project_id),
    source_component_id  UUID NOT NULL REFERENCES project_components (component_id),
    target_component_id  UUID NOT NULL REFERENCES project_components (component_id),
    relationship_type    VARCHAR(50) NOT NULL
        CHECK (relationship_type IN ('http', 'grpc', 'depends_on', 'publishes_to', 'other')),
    created_at           TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at           TIMESTAMPTZ NOT NULL DEFAULT now(),
    CONSTRAINT chk_component_relationships_no_self_reference
        CHECK (source_component_id <> target_component_id),
    CONSTRAINT uq_component_relationships_edge
        UNIQUE (source_component_id, target_component_id, relationship_type)
);

CREATE INDEX idx_component_relationships_project_id ON component_relationships (project_id);
CREATE INDEX idx_component_relationships_source_component_id ON component_relationships (source_component_id);
CREATE INDEX idx_component_relationships_target_component_id ON component_relationships (target_component_id);

-- Not populated by any feature yet. Reserved for the Diagnosis Service, which will need to know
-- which environment(s) a specific component is actually deployed into, rather than assuming every
-- component in a project runs in every one of that project's environments.
CREATE TABLE component_environments (
    component_environment_id  UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    component_id              UUID NOT NULL REFERENCES project_components (component_id),
    environment_id            UUID NOT NULL REFERENCES environments (environment_id),
    created_at                TIMESTAMPTZ NOT NULL DEFAULT now(),
    CONSTRAINT uq_component_environments_pair UNIQUE (component_id, environment_id)
);

CREATE INDEX idx_component_environments_component_id ON component_environments (component_id);
CREATE INDEX idx_component_environments_environment_id ON component_environments (environment_id);
