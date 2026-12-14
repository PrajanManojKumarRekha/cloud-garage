-- Repository integration tables move to Repository Integration Service (SCRUM-115 / SCRUM-118).
-- project_components.repository_id remains as an opaque reference without a local FK.

ALTER TABLE project_components
    DROP CONSTRAINT IF EXISTS project_components_repository_id_fkey;

DROP TABLE IF EXISTS oauth_states;
DROP TABLE IF EXISTS project_integrations;
DROP TABLE IF EXISTS code_repositories;
