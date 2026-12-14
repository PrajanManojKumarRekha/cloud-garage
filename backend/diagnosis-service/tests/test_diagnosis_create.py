"""Tests for POST /projects/{projectId}/diagnoses (create a diagnosis and queue its draft job)."""

from unittest.mock import AsyncMock, MagicMock
from uuid import UUID, uuid4

import pytest
from fastapi.testclient import TestClient

from app.api.dependencies import (
    get_db,
    get_job_dispatcher,
    get_job_runner,
    get_project_service,
)
from app.api.project_service import ServiceUnavailableException
from app.config import Settings
from app.jobs import JobMessage, JobRefused
from app.jobs.service_bus import JobPublicationError
from app.spec.prompting import MAX_GOAL_CHARS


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
def db():
    return MagicMock()


@pytest.fixture
def runner():
    fake = MagicMock()
    fake.enqueue.side_effect = lambda session, diagnosis_id: JobMessage(uuid4(), diagnosis_id, "draftSpec")
    fake.run_until_settled = AsyncMock()
    return fake


@pytest.fixture
def wired(app, project_id, db, runner):
    service = AsyncMock()
    service.get_project = AsyncMock(return_value={"id": project_id})
    app.dependency_overrides[get_project_service] = lambda: service

    async def fake_get_db():
        yield db

    app.dependency_overrides[get_db] = fake_get_db
    app.dependency_overrides[get_job_runner] = lambda: runner
    return service


def _post(client, project_id, payload, owner_id=None):
    headers = {"X-User-Id": owner_id} if owner_id else {}
    return client.post(f"/api/v1/projects/{project_id}/diagnoses", json={"request_payload": payload}, headers=headers)


def test_create_diagnosis_success(client, wired, owner_id, project_id):
    payload = {"goal": "Make my API faster"}

    response = _post(client, project_id, payload, owner_id)

    assert response.status_code == 201
    data = response.json()
    assert data["status"] == "SPEC_DRAFT"
    assert data["request_payload"] == payload
    assert data["project_id"] == project_id
    assert data["owner_id"] == owner_id
    assert "analysis_context" not in data
    assert data["draft_spec_payload"] is None
    assert data["completed_at"] is None
    assert data["warnings"] == []
    assert data["job"] == {"status": "QUEUED", "error_code": None, "error_message": None, "next_retry_at": None}


def test_create_queues_a_job_then_starts_it_after_commit(client, wired, db, runner, owner_id, project_id):
    order = []
    runner.enqueue.side_effect = lambda session, diagnosis_id: (
        order.append("enqueue") or JobMessage(uuid4(), diagnosis_id, "draftSpec"))
    db.commit.side_effect = lambda: order.append("commit")
    runner.run_until_settled.side_effect = lambda job_id: order.append("run")

    response = _post(client, project_id, {"goal": "Make my API faster"}, owner_id)

    assert response.status_code == 201
    assert order == ["enqueue", "commit", "run"]
    queued_diagnosis_id = runner.enqueue.call_args.args[1]
    assert str(queued_diagnosis_id) == response.json()["id"]
    assert runner.enqueue.call_args.args[0] is db
    runner.run_until_settled.assert_awaited_once()


def test_create_publishes_to_service_bus_when_configured(
    client, wired, app, runner, owner_id, project_id
):
    dispatcher = MagicMock()
    dispatcher.publish = AsyncMock()
    app.dependency_overrides[get_job_dispatcher] = lambda: dispatcher

    response = _post(client, project_id, {"goal": "Make my API faster"}, owner_id)

    assert response.status_code == 201
    dispatcher.publish.assert_awaited_once()
    assert (
        dispatcher.publish.await_args.args[0].diagnosis_id
        == UUID(response.json()["id"])
    )
    runner.run_until_settled.assert_not_awaited()


def test_create_reports_pending_delivery_when_publication_fails(
    client, wired, app, runner, owner_id, project_id
):
    dispatcher = MagicMock()
    dispatcher.publish = AsyncMock(side_effect=JobPublicationError("unavailable"))
    app.dependency_overrides[get_job_dispatcher] = lambda: dispatcher

    response = _post(client, project_id, {"goal": "Make my API faster"}, owner_id)

    assert response.status_code == 201
    assert response.json()["job"]["status"] == "QUEUED"
    assert any(
        "worker-queue delivery is pending" in warning
        for warning in response.json()["warnings"]
    )
    runner.run_until_settled.assert_not_awaited()


def test_job_is_not_started_when_commit_fails(app, wired, db, runner, owner_id, project_id):
    db.commit.side_effect = RuntimeError("database down")

    response = TestClient(app, raise_server_exceptions=False).post(
        f"/api/v1/projects/{project_id}/diagnoses",
        json={"request_payload": {"goal": "Make my API faster"}},
        headers={"X-User-Id": owner_id},
    )

    assert response.status_code == 500
    runner.run_until_settled.assert_not_called()


def test_refused_job_returns_409_and_rolls_back(client, wired, db, runner, owner_id, project_id):
    runner.enqueue.side_effect = JobRefused("this diagnosis already has an active job")

    response = _post(client, project_id, {"goal": "Make my API faster"}, owner_id)

    assert response.status_code == 409
    assert "active job" in response.json()["detail"]
    db.rollback.assert_called_once()
    db.commit.assert_not_called()
    runner.run_until_settled.assert_not_called()


@pytest.mark.parametrize("payload", [
    {},
    {"prompt": "Make my API faster"},
    {"goal": ""},
    {"goal": "   "},
    {"goal": 5},
    {"goal": "x" * (MAX_GOAL_CHARS + 1)},
])
def test_bad_goal_returns_422_and_creates_nothing(client, wired, db, runner, owner_id, project_id, payload):
    response = _post(client, project_id, payload, owner_id)

    assert response.status_code == 422
    assert "goal" in str(response.json()["errors"])
    db.add.assert_not_called()
    runner.enqueue.assert_not_called()


def test_goal_at_the_limit_is_accepted(client, wired, owner_id, project_id):
    response = _post(client, project_id, {"goal": "x" * MAX_GOAL_CHARS}, owner_id)
    assert response.status_code == 201


def test_other_payload_fields_are_kept(client, wired, owner_id, project_id):
    payload = {"goal": "Make my API faster", "note": "focus on checkout"}
    response = _post(client, project_id, payload, owner_id)
    assert response.status_code == 201
    assert response.json()["request_payload"] == payload


def test_create_diagnosis_missing_identity_header(client, wired, project_id):
    response = _post(client, project_id, {"goal": "test"})
    assert response.status_code == 401
    assert "Missing" in response.json()["detail"]


def test_create_diagnosis_project_not_found(client, wired, runner, owner_id, project_id):
    wired.get_project = AsyncMock(return_value=None)
    response = _post(client, project_id, {"goal": "test"}, owner_id)
    assert response.status_code == 404
    assert "Project not found" in response.json()["detail"]
    runner.enqueue.assert_not_called()


def test_create_diagnosis_project_service_unavailable(client, wired, runner, owner_id, project_id):
    wired.get_project = AsyncMock(side_effect=ServiceUnavailableException("Timeout"))
    response = _post(client, project_id, {"goal": "test"}, owner_id)
    assert response.status_code == 503
    assert "Project Service unavailable" in response.json()["detail"]
    runner.enqueue.assert_not_called()


SANDBOX = {
    "repositoryId": "33333333-3333-4333-8333-333333333333", "port": 8000, "healthPath": "/health",
    "requests": [{"method": "GET", "path": "/orders", "expectStatus": 200}],
}


def test_a_sandbox_target_is_kept_with_the_goal(client, wired, owner_id, project_id):
    payload = {"goal": "Make my API faster", "sandbox": SANDBOX}

    response = _post(client, project_id, payload, owner_id)

    assert response.status_code == 201
    assert response.json()["request_payload"] == payload


@pytest.mark.parametrize("sandbox, field", [
    ({**SANDBOX, "port": 0}, "sandbox.port"),
    ({**SANDBOX, "requests": [{"method": "GET", "path": "orders", "expectStatus": 200}]}, "sandbox.requests[0].path"),
    ({key: value for key, value in SANDBOX.items() if key != "healthPath"}, "sandbox"),
    ("run it with docker", "sandbox"),
], ids=["bad port", "bad request path", "missing health path", "not an object"])
def test_an_unusable_sandbox_target_returns_422_and_creates_nothing(client, wired, db, runner, owner_id, project_id,
                                                                    sandbox, field):
    response = _post(client, project_id, {"goal": "Make my API faster", "sandbox": sandbox}, owner_id)

    assert response.status_code == 422
    assert f"request_payload.{field}" in str(response.json()["errors"])
    db.add.assert_not_called()
    runner.enqueue.assert_not_called()


COMPONENT_ID = "11111111-1111-4111-8111-111111111111"


def test_component_target_is_saved_and_read_back(client, wired, db, owner_id, project_id):
    from app.storage.models import Diagnosis
    wired.get_project_context.return_value = {
        "components": [{"id": COMPONENT_ID, "repositoryId": SANDBOX["repositoryId"]}]}
    payload = {"goal": "Faster", "sandbox": dict(SANDBOX, componentId=COMPONENT_ID)}
    response = _post(client, project_id, payload, owner_id)
    assert response.status_code == 201
    assert response.json()["request_payload"] == payload
    wired.get_project_context.assert_awaited_once_with(project_id, owner_id)
    saved = db.add.call_args.args[0]
    assert saved.request_payload == payload
    diagnosis_query = MagicMock()
    diagnosis_query.filter.return_value.first.return_value = saved
    job_query = MagicMock()
    job_query.filter.return_value.order_by.return_value.first.return_value = None
    db.query.side_effect = lambda model: diagnosis_query if model is Diagnosis else job_query
    detail = client.get(f"/api/v1/projects/{project_id}/diagnoses/{response.json()['id']}",
                        headers={"X-User-Id": owner_id})
    assert detail.status_code == 200
    assert detail.json()["request_payload"] == payload


@pytest.mark.parametrize("components, field", [
    ([], "componentId"),
    ([{"id": str(uuid4()), "repositoryId": SANDBOX["repositoryId"]}], "componentId"),
    ([{"id": COMPONENT_ID, "repositoryId": str(uuid4())}], "repositoryId"),
    ([{"id": COMPONENT_ID, "repositoryId": None}], "repositoryId"),
])
def test_component_must_match_project_and_repository(client, wired, db, runner, owner_id, project_id,
                                                   components, field):
    wired.get_project_context.return_value = {"components": components}
    response = _post(client, project_id,
                     {"goal": "Faster", "sandbox": dict(SANDBOX, componentId=COMPONENT_ID)}, owner_id)
    assert response.status_code == 422
    assert f"request_payload.sandbox.{field}" in response.json()["detail"]
    db.add.assert_not_called()
    runner.enqueue.assert_not_called()


@pytest.mark.parametrize("context, status", [(None, 404), ({}, 503), ({"components": None}, 503),
                                             ({"components": [None]}, 503)])
def test_missing_component_context_creates_nothing(client, wired, db, runner, owner_id, project_id, context, status):
    wired.get_project_context.return_value = context
    response = _post(client, project_id,
                     {"goal": "Faster", "sandbox": dict(SANDBOX, componentId=COMPONENT_ID)}, owner_id)
    assert response.status_code == status
    db.add.assert_not_called()
    runner.enqueue.assert_not_called()


def test_component_context_outage_creates_nothing(client, wired, db, runner, owner_id, project_id):
    wired.get_project_context.side_effect = ServiceUnavailableException("timeout")
    response = _post(client, project_id,
                     {"goal": "Faster", "sandbox": dict(SANDBOX, componentId=COMPONENT_ID)}, owner_id)
    assert response.status_code == 503
    db.add.assert_not_called()
    runner.enqueue.assert_not_called()


def test_legacy_target_does_not_fetch_component_context(client, wired, owner_id, project_id):
    assert _post(client, project_id, {"goal": "Faster", "sandbox": SANDBOX}, owner_id).status_code == 201
    wired.get_project_context.assert_not_awaited()
