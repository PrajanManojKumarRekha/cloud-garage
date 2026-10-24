"""Configuration defaults, environment overrides, and app startup behavior."""

import os
import subprocess
import sys

import pytest
from httpx import ASGITransport, AsyncClient
from pydantic import ValidationError

from app.config import Settings


@pytest.fixture(autouse=True)
def clear_service_environment(monkeypatch):
    """Keep each test independent of the developer's shell configuration."""
    for name in (
        "DIAGNOSIS_ENVIRONMENT",
        "DIAGNOSIS_APP_NAME",
        "DIAGNOSIS_LLM_PROVIDER",
        "DIAGNOSIS_LLM_MOCK_RESPONSE",
    ):
        monkeypatch.delenv(name, raising=False)


def test_defaults_support_local_development():
    settings = Settings()

    assert settings.environment == "dev-local"
    assert settings.app_name == "Garage Diagnosis Service"


def test_environment_variables_override_defaults(monkeypatch):
    monkeypatch.setenv("DIAGNOSIS_ENVIRONMENT", "prod")
    monkeypatch.setenv("DIAGNOSIS_APP_NAME", "Production Diagnosis")

    settings = Settings()

    assert settings.environment == "prod"
    assert settings.app_name == "Production Diagnosis"


@pytest.mark.parametrize("environment", ["staging", "", "DEV"])
def test_invalid_environment_is_rejected(monkeypatch, environment):
    monkeypatch.setenv("DIAGNOSIS_ENVIRONMENT", environment)

    with pytest.raises(ValidationError) as error:
        Settings()

    assert error.value.errors()[0]["loc"] == ("environment",)


@pytest.mark.parametrize("app_name", ["", "   "])
def test_blank_app_name_is_rejected(monkeypatch, app_name):
    monkeypatch.setenv("DIAGNOSIS_APP_NAME", app_name)

    with pytest.raises(ValidationError) as error:
        Settings()

    assert error.value.errors()[0]["loc"] == ("app_name",)


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "environment,docs_enabled", [("dev-local", True), ("dev", True), ("prod", False)]
)
async def test_app_uses_environment_settings(monkeypatch, environment, docs_enabled):
    from app.main import create_app

    monkeypatch.setenv("DIAGNOSIS_ENVIRONMENT", environment)
    monkeypatch.setenv("DIAGNOSIS_APP_NAME", "Configured Diagnosis")

    application = create_app()
    assert application.title == "Configured Diagnosis"
    async with AsyncClient(
        transport=ASGITransport(app=application), base_url="http://test"
    ) as client:
        for path in ("/docs", "/redoc", "/openapi.json"):
            response = await client.get(path)
            assert response.status_code == (200 if docs_enabled else 404)


def test_settings_can_be_supplied_directly():
    from app.main import create_app

    settings = Settings(environment="prod", app_name="Supplied Diagnosis")

    assert create_app(settings).title == "Supplied Diagnosis"


def test_invalid_environment_stops_app_import():
    environment = dict(os.environ, DIAGNOSIS_ENVIRONMENT="invalid")

    result = subprocess.run(
        [sys.executable, "-c", "from app.main import app"],
        env=environment,
        capture_output=True,
        text=True,
        timeout=10,
    )

    assert result.returncode != 0
    assert "ValidationError" in result.stderr
    assert "environment" in result.stderr
