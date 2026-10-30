"""Startup picks up queued and retrying diagnosis jobs, but never blocks or breaks startup."""

import time
from unittest.mock import AsyncMock, MagicMock

import pytest
from fastapi.testclient import TestClient

from app.config import Settings


@pytest.fixture
def make_app():
    def build(runner):
        from app.main import create_app
        application = create_app(Settings(
            app_name="diagnosis-service-test",
            environment="dev-local",
            gemini_api_key="test-only-gemini",
            openai_api_key="test-only-openai",
        ))
        application.state.job_runner = runner
        return application
    return build


def _wait_until(condition, seconds=2.0):
    deadline = time.monotonic() + seconds
    while time.monotonic() < deadline:
        if condition():
            return True
        time.sleep(0.01)
    return False


def test_startup_resumes_jobs_when_a_database_is_configured(monkeypatch, make_app):
    monkeypatch.setenv("DIAGNOSIS_DATABASE_URL", "postgresql+psycopg://user:pass@localhost/test_db")
    runner = MagicMock()
    runner.resume_jobs = AsyncMock(return_value=[])

    with TestClient(make_app(runner)) as client:
        assert _wait_until(lambda: runner.resume_jobs.await_count == 1)
        assert client.get("/health").json() == {"status": "UP"}


def test_startup_skips_resume_without_a_database(monkeypatch, make_app):
    monkeypatch.delenv("DIAGNOSIS_DATABASE_URL", raising=False)
    runner = MagicMock()
    runner.resume_jobs = AsyncMock(return_value=[])

    with TestClient(make_app(runner)) as client:
        time.sleep(0.1)
        assert client.get("/health").json() == {"status": "UP"}

    runner.resume_jobs.assert_not_called()


def test_a_failing_resume_does_not_stop_startup(monkeypatch, make_app, caplog):
    monkeypatch.setenv("DIAGNOSIS_DATABASE_URL", "postgresql+psycopg://user:pass@localhost/test_db")
    runner = MagicMock()
    runner.resume_jobs = AsyncMock(side_effect=RuntimeError("database down"))

    with TestClient(make_app(runner)) as client:
        assert _wait_until(lambda: runner.resume_jobs.await_count == 1)
        assert client.get("/health").json() == {"status": "UP"}

    assert any("Could not resume" in record.message for record in caplog.records)


def test_a_runner_that_cannot_be_built_does_not_stop_startup(monkeypatch, caplog):
    monkeypatch.setenv("DIAGNOSIS_DATABASE_URL", "postgresql+psycopg://user:pass@localhost/test_db")
    monkeypatch.setattr("app.main.build_job_runner", MagicMock(side_effect=RuntimeError("no database")))
    from app.main import create_app
    application = create_app(Settings(
        app_name="diagnosis-service-test",
        environment="dev-local",
        gemini_api_key="test-only-gemini",
        openai_api_key="test-only-openai",
    ))

    with TestClient(application) as client:
        assert _wait_until(lambda: any("Could not resume" in r.message for r in caplog.records))
        assert client.get("/health").json() == {"status": "UP"}
