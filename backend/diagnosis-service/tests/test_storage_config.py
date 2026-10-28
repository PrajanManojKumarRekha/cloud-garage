"""Connection configuration does not require real credentials or a database."""

import pytest

from app.storage.database import create_database_engine


@pytest.mark.parametrize("value", ["", "bad-url-secret", "sqlite:///unused.db", "postgresql://localhost/test"])
def test_invalid_database_url_is_rejected_without_exposing_value(value):
    with pytest.raises(ValueError) as error:
        create_database_engine(value)
    assert "DIAGNOSIS_DATABASE_URL" in str(error.value)
    if value:
        assert value not in str(error.value)


def test_database_url_is_only_required_when_storage_is_requested(monkeypatch):
    monkeypatch.delenv("DIAGNOSIS_DATABASE_URL", raising=False)
    with pytest.raises(ValueError, match="required"):
        create_database_engine()


def test_engine_creation_does_not_connect(monkeypatch):
    monkeypatch.setenv("DIAGNOSIS_DATABASE_URL", "postgresql+psycopg://test:unused@127.0.0.1:1/test")
    engine = create_database_engine()
    try:
        assert engine.url.database == "test"
        assert engine.hide_parameters is True
    finally:
        engine.dispose()
