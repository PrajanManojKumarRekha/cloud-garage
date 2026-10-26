CREATE TABLE database_tables (
    database_table_id     UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    database_component_id UUID NOT NULL REFERENCES project_components (component_id),
    table_name            VARCHAR(255) NOT NULL,
    schema_name           VARCHAR(255),
    description           TEXT,
    created_at            TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at            TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE INDEX idx_database_tables_database_component_id
    ON database_tables (database_component_id);
