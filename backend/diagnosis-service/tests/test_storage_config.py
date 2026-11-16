"""Connection configuration does not require real credentials or a database."""

import pytest
from sqlalchemy import event

from app.storage.database import (
    DATABASE_SCHEMA,
    configure_schema_for_transaction,
    create_database_engine,
)


@pytest.mark.parametrize("value", ["", "bad-url-secret", "sqlite:///unused.db", "postgresql://localhost/test"])
def test_invalid_database_url_is_rejected_without_exposing_value(value):
    """A RuntimeError, not a ValueError: this is a misconfiguration, not bad client input."""
    with pytest.raises(RuntimeError) as error:
        create_database_engine(value)
    assert "DIAGNOSIS_DATABASE_URL" in str(error.value)
    if value:
        assert value not in str(error.value)


def test_database_url_is_only_required_when_storage_is_requested(monkeypatch):
    monkeypatch.delenv("DIAGNOSIS_DATABASE_URL", raising=False)
    with pytest.raises(RuntimeError, match="required"):
        create_database_engine()


def test_engine_creation_does_not_connect(monkeypatch):
    monkeypatch.setenv("DIAGNOSIS_DATABASE_URL", "postgresql+psycopg://test:unused@127.0.0.1:1/test")
    engine = create_database_engine()
    try:
        assert engine.url.database == "test"
        assert engine.url.drivername == "postgresql+psycopg"
        assert engine.hide_parameters is True
        assert event.contains(engine, "begin", configure_schema_for_transaction)
    finally:
        engine.dispose()


class _SchemaCheckResult:
    def __init__(self, value):
        self.value = value

    def one(self):
        return self.value


class _SchemaCheckConnection:
    def __init__(self, value):
        self.value = value
        self.statements = []

    def exec_driver_sql(self, statement):
        self.statements.append(statement)

    def execute(self, statement, parameters):
        self.statements.append((str(statement), parameters))
        return _SchemaCheckResult(self.value)


def test_schema_is_selected_and_verified_per_transaction():
    connection = _SchemaCheckConnection((DATABASE_SCHEMA, 123, True))

    configure_schema_for_transaction(connection)

    assert connection.statements[0] == f"SET LOCAL search_path TO {DATABASE_SCHEMA}"
    assert connection.statements[1][1] == {"schema": DATABASE_SCHEMA}
    assert "has_schema_privilege" in connection.statements[1][0]


@pytest.mark.parametrize(
    "schema_state",
    [
        (None, None, False),
        (DATABASE_SCHEMA, None, True),
        (DATABASE_SCHEMA, 123, False),
    ],
)
def test_schema_selection_fails_safely_when_missing_or_inaccessible(schema_state):
    with pytest.raises(RuntimeError, match="create it and grant the service role USAGE"):
        configure_schema_for_transaction(_SchemaCheckConnection(schema_state))
