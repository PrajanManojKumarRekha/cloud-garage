"""Tests for POST /projects/{projectId}/diagnoses/{diagnosisId}/confirm-spec."""

import pytest
from datetime import datetime, timezone
from uuid import UUID, uuid4
from unittest.mock import AsyncMock, MagicMock
from fastapi.testclient import TestClient

from app.api.dependencies import get_db, get_job_runner, get_project_service
from app.config import Settings
from app.api.project_service import ServiceUnavailableException
from app.jobs import JobMessage, JobRefused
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
def wired(app, db, runner, project_service):
    async def fake_get_db():
        yield db

    app.dependency_overrides[get_db] = fake_get_db
    app.dependency_overrides[get_job_runner] = lambda: runner
    app.dependency_overrides[get_project_service] = lambda: project_service


def _confirm(client, project_id, diagnosis_id, owner_id=None):
    headers = {"X-User-Id": owner_id} if owner_id else {}
    return client.post(f"/api/v1/projects/{project_id}/diagnoses/{diagnosis_id}/confirm-spec", headers=headers)


def test_confirm_locks_the_spec_stores_the_context_internally_and_returns_the_new_state(
    client, wired, runner, diagnosis, owner_id, project_id, diagnosis_id
):
    response = _confirm(client, project_id, diagnosis_id, owner_id)

    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "SPEC_LOCKED"
    assert data["job"] == {"status": "QUEUED", "error_code": None, "error_message": None, "next_retry_at": None}
    assert "analysis_context" not in data
    assert diagnosis.analysis_context == {"files": [], "project": CONTEXT}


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
    assert "unexpected form" in response.json()["detail"]
    runner.confirm_spec.assert_not_called()


def test_too_many_components_is_422(client, wired, project_service, runner, owner_id, project_id, diagnosis_id):
    many = [{"id": f"id-{n}", "name": f"Component {n}"} for n in range(51)]
    project_service.get_project_context.return_value = dict(CONTEXT, components=many)

    response = _confirm(client, project_id, diagnosis_id, owner_id)

    assert response.status_code == 422
    assert "at most 50" in response.json()["detail"]
    runner.confirm_spec.assert_not_called()
