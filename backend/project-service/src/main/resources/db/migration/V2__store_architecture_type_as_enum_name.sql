ALTER TABLE projects
    DROP CONSTRAINT projects_architecture_type_check;

UPDATE projects
SET architecture_type = UPPER(architecture_type);

ALTER TABLE projects
    ALTER COLUMN architecture_type SET DEFAULT 'UNKNOWN',
    ADD CONSTRAINT projects_architecture_type_check
        CHECK (architecture_type IN ('MONOLITH', 'MICROSERVICES', 'SERVERLESS', 'HYBRID', 'UNKNOWN'));
