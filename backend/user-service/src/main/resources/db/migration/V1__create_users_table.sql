CREATE EXTENSION IF NOT EXISTS pgcrypto;

CREATE TABLE users (
    id           UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    auth0_issuer VARCHAR(2048) NOT NULL,
    auth0_sub    VARCHAR(255) NOT NULL,
    email        VARCHAR(320) NOT NULL,
    display_name VARCHAR(255) NOT NULL,
    created_at   TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at   TIMESTAMPTZ NOT NULL DEFAULT now(),
    CONSTRAINT uq_users_auth0_identity UNIQUE (auth0_issuer, auth0_sub)
);
