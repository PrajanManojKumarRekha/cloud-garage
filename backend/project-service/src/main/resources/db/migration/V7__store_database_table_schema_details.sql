ALTER TABLE database_tables
    ADD COLUMN columns JSONB NOT NULL DEFAULT '[]'::jsonb,
    ADD COLUMN foreign_keys JSONB NOT NULL DEFAULT '[]'::jsonb;
