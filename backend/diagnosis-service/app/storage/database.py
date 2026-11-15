"""Explicit, lazy PostgreSQL connections for storage and migrations."""

import os

from sqlalchemy import Connection, Engine, create_engine, event, text
from sqlalchemy.engine import make_url
from sqlalchemy.orm import sessionmaker

DATABASE_SCHEMA = "diagnosis_service"


def configure_schema_for_transaction(connection: Connection) -> None:
    """Select and verify the service schema for the current transaction."""
    connection.exec_driver_sql(f"SET LOCAL search_path TO {DATABASE_SCHEMA}")
    schema, namespace, has_usage = connection.execute(
        text(
            "SELECT current_schema(), to_regnamespace(:schema), "
            "has_schema_privilege(current_user, :schema, 'USAGE')"
        ),
        {"schema": DATABASE_SCHEMA},
    ).one()
    if schema != DATABASE_SCHEMA or namespace is None or not has_usage:
        raise RuntimeError(
            f"Diagnosis database schema '{DATABASE_SCHEMA}' is missing or inaccessible; "
            "have a database administrator create it and grant the service role USAGE."
        )


def create_database_engine(url: str | None = None) -> Engine:
    """Create a connection pool; no database connection is opened until use.

    No implicit database, credentials, .env loading, or app startup dependency.
    Call engine.dispose() when its owner shuts down.
    """
    value = url if url is not None else os.environ.get("DIAGNOSIS_DATABASE_URL")
    if not value or not value.strip():
        raise RuntimeError("DIAGNOSIS_DATABASE_URL is required for database operations")
    try:
        parsed = make_url(value)
    except Exception:
        raise RuntimeError("DIAGNOSIS_DATABASE_URL must be a valid PostgreSQL URL") from None
    if parsed.drivername != "postgresql+psycopg" or not parsed.database:
        raise RuntimeError("DIAGNOSIS_DATABASE_URL must use postgresql+psycopg and name a database")
    engine = create_engine(
        parsed, pool_pre_ping=True, hide_parameters=True, connect_args={"connect_timeout": 5}
    )
    event.listen(engine, "begin", configure_schema_for_transaction)
    return engine


def create_session_factory(engine: Engine) -> sessionmaker:
    """Call factory.begin() for a session that commits or rolls back as a unit.

    This API is synchronous: future async HTTP/worker code must run it in a
    worker thread or introduce an async database API rather than block its loop.
    """
    return sessionmaker(bind=engine, expire_on_commit=False)
