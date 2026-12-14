"""Tests for POST /projects/{projectId}/diagnoses/{diagnosisId}/confirm-spec."""

import pytest
from datetime import datetime, timezone
from uuid import UUID, uuid4
from unittest.mock import AsyncMock, MagicMock
from fastapi.testclient import TestClient

from app.api.dependencies import get_db, get_job_dispatcher, get_job_runner, get_project_service, get_repository_service
from app.config import Settings
from app.api.project_service import ServiceUnavailableException
from app.api.job_context import stored_warnings
from app.api.repository_file_gatherer import (
    CREDENTIAL_UNAVAILABLE, FileContents, FileListing, FileSourceError, ListedFile,
)
from app.jobs import JobMessage, JobRefused
from app.jobs.service_bus import JobPublicationError
from app.storage.models import Diagnosis

A = "11111111-1111-4111-8111-111111111111"
B = "22222222-2222-4222-8222-222222222222"
CONTEXT = {
    "project": {"name": "Shop", "description": "Online store", "architectureType": "microservices"},
    "repositories": [],
    "components": [{"id": A, "name": "Checkout API", "componentType": "SERVICE"},
                   {"id": B, "name": "Orders DB", "componentType": "DATABASE"}],
    "relationships": [],
    "databaseMetadata": [],
}
DRAFT = {"schemaVersion": "1.0", "name": "draft"}


@pytest.fixture
def app(monkeypatch):
    monkeypatch.setenv("DIAGNOSIS_DATABASE_URL", "postgresql+psycopg://user:pass@localhost/test_db")
    from app.main import create_app
    return create_app(Settings(
        app_name="diagnosis-service-test",
        environment="dev-local",
        gemini_api_key="test-only-gemini",
        openai_api_key="test-only-openai",
    ))


@pytest.fixture
def client(app):
    return TestClient(app)


@pytest.fixture(autouse=True)
def clear_overrides(app):
    yield
    app.dependency_overrides.clear()


@pytest.fixture(autouse=True)
def no_database(monkeypatch):
    """The confirm tests have no database: record the clean-up instead of running it."""
    events = []
    monkeypatch.setattr("app.api.routes.get_session_factory", lambda: "factory")
    monkeypatch.setattr(
        "app.api.raw_code.purge_raw_code", lambda factory, diagnosis_id: events.append(("purge", diagnosis_id)) or 1
    )
    return events


@pytest.fixture
def owner_id():
    return str(uuid4())


@pytest.fixture
def project_id():
    return str(uuid4())


@pytest.fixture
def diagnosis_id():
    return str(uuid4())


@pytest.fixture
def diagnosis(owner_id, project_id, diagnosis_id):
    now = datetime.now(timezone.utc)
    return Diagnosis(
        id=UUID(diagnosis_id), project_id=UUID(project_id), owner_id=UUID(owner_id), status="SPEC_DRAFT",
        request_payload={"goal": "Make checkout faster"}, draft_spec_payload=dict(DRAFT),
        created_at=now, updated_at=now,
    )


@pytest.fixture
def db(diagnosis):
    session = MagicMock()
    query = session.query.return_value.filter.return_value
    query.first.return_value = diagnosis
    query.with_for_update.return_value.first.return_value = diagnosis
    return session


@pytest.fixture
def runner(diagnosis):
    fake = MagicMock()

    def lock(session, diagnosis_id):
        diagnosis.status = "SPEC_LOCKED"
        return JobMessage(uuid4(), diagnosis_id, "runExperiment")

    fake.confirm_spec.side_effect = lock
    fake.run_until_settled = AsyncMock()
    return fake


@pytest.fixture
def project_service():
    fake = MagicMock()
    fake.get_project_context = AsyncMock(return_value=CONTEXT)
    return fake


@pytest.fixture
def repository_service():
    """The Repository Integration Service: by default the project has no linked repository."""
    fake = MagicMock()
    fake.list_repositories = AsyncMock(return_value=[])
    return fake


@pytest.fixture
def wired(app, db, runner, project_service, repository_service):
    async def fake_get_db():
        yield db

    app.dependency_overrides[get_db] = fake_get_db
    app.dependency_overrides[get_job_runner] = lambda: runner
    app.dependency_overrides[get_project_service] = lambda: project_service
    app.dependency_overrides[get_repository_service] = lambda: repository_service


def _confirm(client, project_id, diagnosis_id, owner_id=None):
    headers = {"X-User-Id": owner_id} if owner_id else {}
    return client.post(f"/api/v1/projects/{project_id}/diagnoses/{diagnosis_id}/confirm-spec", headers=headers)


def test_confirm_publishes_to_service_bus_when_configured(
    client, wired, app, diagnosis, runner, owner_id, project_id, diagnosis_id
):
    dispatcher = MagicMock()
    dispatcher.publish = AsyncMock()
    app.dependency_overrides[get_job_dispatcher] = lambda: dispatcher

    response = _confirm(client, project_id, diagnosis_id, owner_id)

    assert response.status_code == 200
    dispatcher.publish.assert_awaited_once()
    assert dispatcher.publish.await_args.args[0].kind == "runExperiment"
    assert runner.run_until_settled.await_count == 0


def test_confirm_reports_pending_delivery_when_publication_fails(
    client, wired, app, diagnosis, owner_id, project_id, diagnosis_id
):
    dispatcher = MagicMock()
    dispatcher.publish = AsyncMock(side_effect=JobPublicationError("unavailable"))
    app.dependency_overrides[get_job_dispatcher] = lambda: dispatcher

    response = _confirm(client, project_id, diagnosis_id, owner_id)

    assert response.status_code == 200
    assert response.json()["job"]["status"] == "QUEUED"
    assert any("worker-queue delivery is pending" in warning for warning in response.json()["warnings"])


def test_confirm_locks_the_spec_stores_the_context_internally_and_returns_the_new_state(
    client, wired, runner, diagnosis, owner_id, project_id, diagnosis_id
):
    response = _confirm(client, project_id, diagnosis_id, owner_id)

    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "SPEC_LOCKED"
    assert data["job"] == {"status": "QUEUED", "error_code": None, "error_message": None, "next_retry_at": None}
    assert "analysis_context" not in data
    no_repository = "The project has no linked repository, so the analysis uses project details only."
    assert data["warnings"] == [no_repository]
    empty_coverage = {"fetchedFiles": 0, "shownFiles": [], "omittedPaths": [], "partialPaths": []}
    assert data["source_coverage"] == empty_coverage
    assert diagnosis.analysis_context == {
        "files": [], "filesRead": [], "project": CONTEXT, "warnings": [no_repository],
        "sourceCoverage": empty_coverage,
    }


def test_confirm_exposes_partial_source_locations_without_returning_source(
    client, wired, diagnosis, owner_id, project_id, diagnosis_id, monkeypatch,
):
    from app.api.repository_file_gatherer import GatheredFiles

    content = "def private_source_marker():\n    return database.query()\n" * 1000
    gathered = GatheredFiles(files=[{"path": "src/orders.py", "content": content}], warnings=[])
    fetch = AsyncMock(return_value=gathered)
    monkeypatch.setattr("app.api.routes.gather_repository_files", fetch)

    response = _confirm(client, project_id, diagnosis_id, owner_id)

    assert response.status_code == 200
    data = response.json()
    assert data["source_coverage"]["shownFiles"][0]["path"] == "src/orders.py"
    assert data["source_coverage"]["partialPaths"] == ["src/orders.py"]
    assert any("Source coverage:" in warning for warning in data["warnings"])
    assert "private_source_marker" not in response.text
    assert fetch.call_args.kwargs["goal"] == diagnosis.request_payload["goal"]


def test_the_context_is_saved_before_the_spec_is_locked_and_the_run_starts_after_commit(
    client, wired, db, runner, diagnosis, owner_id, project_id, diagnosis_id
):
    order = []
    original = runner.confirm_spec.side_effect

    def lock(session, did):
        order.append(("lock", diagnosis.analysis_context is not None))
        return original(session, did)

    runner.confirm_spec.side_effect = lock
    db.commit.side_effect = lambda: order.append(("commit", None))
    runner.run_until_settled.side_effect = lambda job_id: order.append(("run", None))

    assert _confirm(client, project_id, diagnosis_id, owner_id).status_code == 200

    assert order == [("lock", True), ("commit", None), ("run", None)]
    assert runner.confirm_spec.call_args.args[0] is db


def test_the_database_connection_is_released_before_the_network_call(
    client, wired, db, project_service, owner_id, project_id, diagnosis_id
):
    events = []
    db.rollback.side_effect = lambda: events.append("rollback")
    project_service.get_project_context.side_effect = lambda *a: (events.append("network"), CONTEXT)[1]

    assert _confirm(client, project_id, diagnosis_id, owner_id).status_code == 200

    assert events == ["rollback", "network"]


@pytest.mark.parametrize("status", ["SPEC_LOCKED", "RUNNING", "COMPLETED", "FAILED"])
def test_a_diagnosis_that_is_not_waiting_for_confirmation_is_409_without_calling_project_service(
    client, wired, diagnosis, project_service, runner, owner_id, project_id, diagnosis_id, status
):
    diagnosis.status = status

    response = _confirm(client, project_id, diagnosis_id, owner_id)

    assert response.status_code == 409
    assert status in response.json()["detail"]
    project_service.get_project_context.assert_not_called()
    runner.confirm_spec.assert_not_called()


def test_a_draft_that_is_not_ready_is_409(client, wired, diagnosis, project_service, runner, owner_id, project_id, diagnosis_id):
    diagnosis.draft_spec_payload = None

    response = _confirm(client, project_id, diagnosis_id, owner_id)

    assert response.status_code == 409
    assert "not ready" in response.json()["detail"]
    project_service.get_project_context.assert_not_called()
    runner.confirm_spec.assert_not_called()


def test_a_diagnosis_that_changed_while_waiting_is_409_and_nothing_is_saved(
    client, wired, db, diagnosis, runner, owner_id, project_id, diagnosis_id
):
    locked_version = MagicMock(status="SPEC_LOCKED", draft_spec_payload=dict(DRAFT))
    db.query.return_value.filter.return_value.with_for_update.return_value.first.return_value = locked_version

    response = _confirm(client, project_id, diagnosis_id, owner_id)

    assert response.status_code == 409
    runner.confirm_spec.assert_not_called()
    db.commit.assert_not_called()


def test_a_refused_job_is_409_and_rolls_back(client, wired, db, runner, owner_id, project_id, diagnosis_id):
    runner.confirm_spec.side_effect = JobRefused("this diagnosis already has an active job")

    response = _confirm(client, project_id, diagnosis_id, owner_id)

    assert response.status_code == 409
    assert "active job" in response.json()["detail"]
    db.commit.assert_not_called()
    runner.run_until_settled.assert_not_called()


def test_unknown_or_foreign_diagnosis_is_404(client, wired, db, project_service, owner_id, project_id, diagnosis_id):
    db.query.return_value.filter.return_value.first.return_value = None

    response = _confirm(client, project_id, diagnosis_id, owner_id)

    assert response.status_code == 404
    assert "Diagnosis not found" in response.json()["detail"]
    project_service.get_project_context.assert_not_called()


def test_invalid_diagnosis_id_is_404(client, wired, owner_id, project_id):
    response = _confirm(client, project_id, "not-a-uuid", owner_id)
    assert response.status_code == 404


def test_a_project_that_is_not_theirs_is_404_and_nothing_is_locked(
    client, wired, project_service, runner, owner_id, project_id, diagnosis_id
):
    project_service.get_project_context.return_value = None

    response = _confirm(client, project_id, diagnosis_id, owner_id)

    assert response.status_code == 404
    assert "Project not found" in response.json()["detail"]
    runner.confirm_spec.assert_not_called()


def test_project_service_down_is_503_and_nothing_is_locked(
    client, wired, project_service, runner, owner_id, project_id, diagnosis_id
):
    project_service.get_project_context.side_effect = ServiceUnavailableException("down")

    response = _confirm(client, project_id, diagnosis_id, owner_id)

    assert response.status_code == 503
    assert "Project Service unavailable" in response.json()["detail"]
    runner.confirm_spec.assert_not_called()


def test_a_project_without_components_is_422_with_a_clear_message_and_nothing_is_locked(
    client, wired, project_service, db, runner, owner_id, project_id, diagnosis_id
):
    project_service.get_project_context.return_value = dict(CONTEXT, components=[])

    response = _confirm(client, project_id, diagnosis_id, owner_id)

    assert response.status_code == 422
    assert "Add at least one component" in response.json()["detail"]
    runner.confirm_spec.assert_not_called()
    db.commit.assert_not_called()
    runner.run_until_settled.assert_not_called()


def test_missing_identity_is_401(client, wired, project_id, diagnosis_id):
    assert _confirm(client, project_id, diagnosis_id).status_code == 401


def test_the_old_confirm_path_is_gone(client, wired, owner_id, project_id, diagnosis_id):
    response = client.post(f"/api/v1/projects/{project_id}/diagnoses/{diagnosis_id}/spec/confirm",
                           headers={"X-User-Id": owner_id})
    assert response.status_code in (404, 405)


@pytest.mark.parametrize("bad", [[], "text", {"components": [{"id": A, "name": "x"}]},
                                 {"project": {"id": "p"}, "components": [{"id": A, "name": "x"}]}])
def test_an_unexpected_project_shape_is_422_and_nothing_is_locked(
    client, wired, project_service, runner, owner_id, project_id, diagnosis_id, bad
):
    project_service.get_project_context.return_value = bad

    response = _confirm(client, project_id, diagnosis_id, owner_id)

    assert response.status_code == 422
    body = response.json()
    assert "unexpected form" in body["detail"]
    assert body["title"] == "Unprocessable Content"
    assert body["status"] == 422
    runner.confirm_spec.assert_not_called()


def test_too_many_components_is_422(client, wired, project_service, runner, owner_id, project_id, diagnosis_id):
    many = [{"id": f"id-{n}", "name": f"Component {n}"} for n in range(51)]
    project_service.get_project_context.return_value = dict(CONTEXT, components=many)

    response = _confirm(client, project_id, diagnosis_id, owner_id)

    assert response.status_code == 422
    assert "at most 50" in response.json()["detail"]
    runner.confirm_spec.assert_not_called()


# --- repository files, warnings and clean-up ---

REPO = "33333333-3333-4333-8333-333333333333"
LINKED = [{"id": REPO, "name": "shop", "repositoryUrl": "https://github.com/acme/shop", "provider": "github",
           "defaultBranch": "main"}]
# Project Service's context as it is now: components point at REPO, but repositories are not listed; the
# Repository Integration Service lists them.
CONTEXT_WITH_REPOSITORY = {
    **{key: value for key, value in CONTEXT.items() if key != "repositories"},
    "components": [dict(c, repositoryId=REPO, sourcePath="src") for c in CONTEXT["components"]],
}


def serve_files(repository_service, files, events=None):
    """Make the fake Repository Integration Service link REPO and answer file calls from {path: text}."""
    async def list_repositories(project_id, owner_id):
        if events is not None:
            events.append("repositories")
        return LINKED

    async def list_files(project_id, repository_id, owner_id):
        if events is not None:
            events.append("list")
        return FileListing([ListedFile(path, len(text)) for path, text in files.items()])

    async def read_files(project_id, repository_id, owner_id, paths):
        if events is not None:
            events.append("read")
        return FileContents({path: files[path] for path in paths}, {})

    repository_service.list_repositories = AsyncMock(side_effect=list_repositories)
    repository_service.list_files = AsyncMock(side_effect=list_files)
    repository_service.read_files = AsyncMock(side_effect=read_files)


def test_confirm_stores_the_repository_code_for_the_run_and_keeps_only_the_paths_in_the_answer(
    client, wired, project_service, repository_service, diagnosis, owner_id, project_id, diagnosis_id
):
    project_service.get_project_context.return_value = CONTEXT_WITH_REPOSITORY
    serve_files(repository_service, {"src/app.py": "print('hi')", "README.md": "outside the source folder"})

    response = _confirm(client, project_id, diagnosis_id, owner_id)

    assert response.status_code == 200
    stored = diagnosis.analysis_context
    assert stored["files"] == [{"path": "src/app.py", "content": "print('hi')"}]
    assert stored["filesRead"] == [{"repositoryId": REPO, "paths": ["src/app.py"]}]
    assert stored["warnings"] == []
    assert stored["project"] == CONTEXT_WITH_REPOSITORY
    assert response.json()["warnings"] == []
    assert "print('hi')" not in response.text and "filesRead" not in response.text
    repository_service.list_repositories.assert_awaited_once_with(project_id, owner_id)
    repository_service.list_files.assert_awaited_once_with(project_id, REPO, owner_id)


def test_a_repository_that_needs_reconnecting_is_a_warning_and_the_diagnosis_still_goes_ahead(
    client, wired, runner, project_service, repository_service, diagnosis, owner_id, project_id, diagnosis_id
):
    project_service.get_project_context.return_value = CONTEXT_WITH_REPOSITORY
    repository_service.list_repositories.return_value = LINKED
    repository_service.list_files = AsyncMock(side_effect=FileSourceError(CREDENTIAL_UNAVAILABLE))

    response = _confirm(client, project_id, diagnosis_id, owner_id)

    assert response.status_code == 200 and response.json()["status"] == "SPEC_LOCKED"
    warning = response.json()["warnings"][0]
    assert 'Files from "shop"' in warning and "Reconnect the repository" in warning
    assert diagnosis.analysis_context["files"] == [] and diagnosis.analysis_context["filesRead"] == []
    runner.run_until_settled.assert_awaited_once()


def test_an_unexpected_failure_while_reading_files_never_blocks_the_confirm(
    client, wired, runner, project_service, repository_service, diagnosis, owner_id, project_id, diagnosis_id
):
    project_service.get_project_context.return_value = CONTEXT_WITH_REPOSITORY
    repository_service.list_repositories.return_value = LINKED
    repository_service.list_files = AsyncMock(side_effect=RuntimeError("boom"))

    response = _confirm(client, project_id, diagnosis_id, owner_id)

    assert response.status_code == 200
    assert response.json()["warnings"] == [
        "Repository files could not be read, so the analysis uses project details only."
    ]
    runner.run_until_settled.assert_awaited_once()


def test_files_are_read_before_the_diagnosis_is_locked(
    client, wired, runner, project_service, repository_service, owner_id, project_id, diagnosis_id
):
    events = []
    project_service.get_project_context.side_effect = lambda *a: (events.append("context"), CONTEXT_WITH_REPOSITORY)[1]
    serve_files(repository_service, {"src/app.py": "x = 1"}, events)
    original = runner.confirm_spec.side_effect
    runner.confirm_spec.side_effect = lambda session, diagnosis_id: (events.append("lock"), original(session, diagnosis_id))[1]

    _confirm(client, project_id, diagnosis_id, owner_id)

    assert events == ["context", "repositories", "list", "read", "lock"]


def test_the_stored_code_is_removed_right_after_the_run(
    client, wired, runner, no_database, diagnosis, owner_id, project_id, diagnosis_id
):
    runner.run_until_settled.side_effect = lambda job_id: no_database.append(("run", job_id))

    _confirm(client, project_id, diagnosis_id, owner_id)

    assert [event[0] for event in no_database] == ["run", "purge"]
    assert no_database[1][1] == diagnosis.id


def test_the_stored_code_is_removed_even_when_the_run_blows_up(
    app, wired, runner, no_database, diagnosis, owner_id, project_id, diagnosis_id
):
    runner.run_until_settled.side_effect = RuntimeError("database went away")

    _confirm(TestClient(app, raise_server_exceptions=False), project_id, diagnosis_id, owner_id)

    assert no_database == [("purge", diagnosis.id)]


def test_the_draft_job_started_by_create_is_not_wrapped_in_a_clean_up():
    import inspect
    from app.api import routes

    source = inspect.getsource(routes.create_diagnosis)
    assert "run_until_settled" in source and "run_and_clean" not in source  # no code exists yet at that point


@pytest.mark.parametrize("value, expected", [
    (None, []), ({}, []), ("nope", []), ({"warnings": None}, []), ({"warnings": "x"}, []),
    ({"warnings": ["a", 1, None, "b"]}, ["a", "b"]), ({"warnings": ["only"]}, ["only"]),
])
def test_stored_warnings_copes_with_anything_in_the_database(value, expected):
    assert stored_warnings(value) == expected
