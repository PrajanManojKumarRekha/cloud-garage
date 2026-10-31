"""Startup picks up queued and retrying diagnosis jobs, but never blocks or breaks startup."""

import asyncio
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


def _wait_until(condition, seconds=15.0):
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


def test_after_resuming_jobs_the_service_keeps_sweeping_up_stored_code(monkeypatch, make_app):
    from app import main

    monkeypatch.setenv("DIAGNOSIS_DATABASE_URL", "postgresql+psycopg://user:pass@localhost/test_db")
    events = []
    sweeping = AsyncMock(side_effect=lambda factory: events.append("sweep"))
    monkeypatch.setattr(main, "keep_sweeping", sweeping)
    monkeypatch.setattr(main, "get_session_factory", lambda: "factory")
    runner = MagicMock()

    async def slow_resume():
        events.append("resume started")
        await asyncio.sleep(0.2)
        events.append("resume finished")
        return []

    runner.resume_jobs = slow_resume

    with TestClient(make_app(runner)):
        assert _wait_until(lambda: "sweep" in events)

    assert events == ["resume started", "resume finished", "sweep"]
    sweeping.assert_awaited_once_with("factory")


def test_a_failing_resume_does_not_stop_the_sweeping(monkeypatch, make_app):
    from app import main

    monkeypatch.setenv("DIAGNOSIS_DATABASE_URL", "postgresql+psycopg://user:pass@localhost/test_db")
    sweeping = AsyncMock()
    monkeypatch.setattr(main, "keep_sweeping", sweeping)
    monkeypatch.setattr(main, "get_session_factory", lambda: "factory")
    runner = MagicMock()
    runner.resume_jobs = AsyncMock(side_effect=RuntimeError("boom"))

    with TestClient(make_app(runner)):
        assert _wait_until(lambda: sweeping.await_count == 1)


def test_without_a_database_nothing_is_swept(monkeypatch, make_app):
    from app import main

    monkeypatch.delenv("DIAGNOSIS_DATABASE_URL", raising=False)
    sweeping = AsyncMock()
    monkeypatch.setattr(main, "keep_sweeping", sweeping)

    with TestClient(make_app(MagicMock())):
        time.sleep(0.1)

    sweeping.assert_not_called()
