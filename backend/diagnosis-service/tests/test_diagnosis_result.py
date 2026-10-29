"""Tests for GET /projects/{projectId}/diagnoses/{diagnosisId}/result."""

import pytest
from uuid import uuid4, UUID
from datetime import datetime, timezone
from unittest.mock import AsyncMock, MagicMock
from fastapi.testclient import TestClient

from app.api.project_service import ServiceUnavailableException
from app.api.dependencies import get_project_service, get_db
from app.config import Settings
from app.storage.models import Diagnosis
from app.storage.results import ResultStorageError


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


def _diagnosis(owner_id, project_id, diagnosis_id, status):
    now = datetime.now(timezone.utc)
    return Diagnosis(
        id=UUID(diagnosis_id), project_id=UUID(project_id), owner_id=UUID(owner_id),
        status=status, request_payload={"goal": "faster"},
        completed_at=now if status == "COMPLETED" else None,
        created_at=now, updated_at=now,
    )


def _wire(app, project_id, diagnosis=None, project="ok"):
    service = AsyncMock()
    if project == "ok":
        service.get_project = AsyncMock(return_value={"id": project_id})
    elif project == "missing":
        service.get_project = AsyncMock(return_value=None)
    else:
        service.get_project = AsyncMock(side_effect=ServiceUnavailableException("Timeout"))
    app.dependency_overrides[get_project_service] = lambda: service

    db = MagicMock()
    db.query.return_value.filter.return_value.first.return_value = diagnosis

    async def fake_get_db():
        yield db

    app.dependency_overrides[get_db] = fake_get_db


def _get(client, project_id, diagnosis_id, owner_id=None):
    headers = {"X-User-Id": owner_id} if owner_id else {}
    return client.get(f"/api/v1/projects/{project_id}/diagnoses/{diagnosis_id}/result", headers=headers)


def test_result_success(client, app, monkeypatch, owner_id, project_id, diagnosis_id):
    stored = {"specHash": "sha256:" + "a" * 64, "label": "synthetic workload"}
    _wire(app, project_id, _diagnosis(owner_id, project_id, diagnosis_id, "COMPLETED"))
    monkeypatch.setattr("app.api.routes.get_diagnosis_result", lambda db, did: stored)

    response = _get(client, project_id, diagnosis_id, owner_id)

    assert response.status_code == 200
    assert response.json() == stored


@pytest.mark.parametrize("status", ["SPEC_DRAFT", "SPEC_LOCKED", "RUNNING", "FAILED"])
def test_result_not_completed_returns_409_with_status(
    client, app, monkeypatch, owner_id, project_id, diagnosis_id, status
):
    _wire(app, project_id, _diagnosis(owner_id, project_id, diagnosis_id, status))
    reader = MagicMock()
    monkeypatch.setattr("app.api.routes.get_diagnosis_result", reader)

    response = _get(client, project_id, diagnosis_id, owner_id)

    assert response.status_code == 409
    assert status in response.json()["detail"]
    reader.assert_not_called()


def test_result_diagnosis_not_found(client, app, owner_id, project_id, diagnosis_id):
    _wire(app, project_id, None)
    response = _get(client, project_id, diagnosis_id, owner_id)
    assert response.status_code == 404
    assert "Diagnosis not found" in response.json()["detail"]


def test_result_invalid_diagnosis_id(client, app, owner_id, project_id):
    _wire(app, project_id, None)
    response = _get(client, project_id, "not-a-uuid", owner_id)
    assert response.status_code == 404


def test_result_project_not_found(client, app, owner_id, project_id, diagnosis_id):
    _wire(app, project_id, project="missing")
    response = _get(client, project_id, diagnosis_id, owner_id)
    assert response.status_code == 404
    assert "Project not found" in response.json()["detail"]


def test_result_project_service_unavailable(client, app, owner_id, project_id, diagnosis_id):
    _wire(app, project_id, project="down")
    response = _get(client, project_id, diagnosis_id, owner_id)
    assert response.status_code == 503


def test_result_missing_identity(client, project_id, diagnosis_id):
    response = _get(client, project_id, diagnosis_id)
    assert response.status_code == 401


def test_result_completed_but_missing_row_is_500(
    client, app, monkeypatch, owner_id, project_id, diagnosis_id
):
    _wire(app, project_id, _diagnosis(owner_id, project_id, diagnosis_id, "COMPLETED"))
    monkeypatch.setattr("app.api.routes.get_diagnosis_result", lambda db, did: None)
    response = _get(client, project_id, diagnosis_id, owner_id)
    assert response.status_code == 500
    assert "Stored result" in response.json()["detail"]


def test_result_corrupt_stored_data_is_500_not_400(
    client, app, monkeypatch, owner_id, project_id, diagnosis_id
):
    _wire(app, project_id, _diagnosis(owner_id, project_id, diagnosis_id, "COMPLETED"))

    def broken(db, did):
        raise ResultStorageError("secret internal detail")

    monkeypatch.setattr("app.api.routes.get_diagnosis_result", broken)
    response = _get(client, project_id, diagnosis_id, owner_id)
    assert response.status_code == 500
    assert "secret internal detail" not in response.text
