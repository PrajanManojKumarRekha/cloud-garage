"""Tests for POST /diagnoses endpoint (create new diagnosis)."""

import pytest
from uuid import uuid4, UUID
from unittest.mock import AsyncMock, MagicMock
from fastapi.testclient import TestClient

from app.api.project_service import ServiceUnavailableException
from app.api.dependencies import get_project_service, get_db
from app.config import Settings


@pytest.fixture
def test_settings(monkeypatch):
    """Create test settings."""
    import os
    monkeypatch.setenv("DIAGNOSIS_DATABASE_URL", "postgresql+psycopg://user:pass@localhost/test_db")

    return Settings(
        app_name="diagnosis-service-test",
        environment="dev-local",
        gemini_api_key="test-only-gemini",
        openai_api_key="test-only-openai",
    )


@pytest.fixture
def app(test_settings):
    """Create FastAPI app for testing."""
    from app.main import create_app
    return create_app(test_settings)


@pytest.fixture
def client(app):
    """Create test client."""
    return TestClient(app)


@pytest.fixture(autouse=True)
def clear_overrides(app):
    """Clear dependency overrides after each test."""
    yield
    app.dependency_overrides.clear()


@pytest.fixture
def owner_id():
    """Consistent test owner UUID."""
    return str(uuid4())


@pytest.fixture
def project_id():
    """Consistent test project UUID."""
    return str(uuid4())


def test_create_diagnosis_success(client, app, owner_id, project_id):
    """Successful diagnosis creation returns 201 with SPEC_DRAFT status."""
    # Setup: Mock Project Service to return valid project
    mock_service = AsyncMock()
    mock_service.get_project = AsyncMock(return_value={"id": project_id})
    app.dependency_overrides[get_project_service] = lambda: mock_service

    # Mock database session (mocked add/commit/refresh are no-ops)
    mock_db = MagicMock()

    async def mock_get_db():
        yield mock_db

    app.dependency_overrides[get_db] = mock_get_db

    # Make request
    request_payload = {"prompt": "Make my API faster"}
    response = client.post(
        f"/api/v1/projects/{project_id}/diagnoses",
        json={"request_payload": request_payload},
        headers={"X-User-Id": owner_id}
    )

    assert response.status_code == 201
    data = response.json()
    assert data["status"] == "SPEC_DRAFT"
    assert data["request_payload"] == request_payload
    assert data["project_id"] == project_id
    assert data["owner_id"] == owner_id
    assert data["analysis_context"] is None
    assert data["draft_spec_payload"] is None
    assert data["completed_at"] is None
    assert "id" in data
    assert "created_at" in data
    assert "updated_at" in data


def test_create_diagnosis_empty_request_payload(client, app, owner_id, project_id):
    """422 when request_payload is empty dict (Pydantic validation error)."""
    # Setup: Mock Project Service
    mock_service = AsyncMock()
    mock_service.get_project = AsyncMock(return_value={"id": project_id})
    app.dependency_overrides[get_project_service] = lambda: mock_service

    # Mock database session
    mock_db = MagicMock()

    async def mock_get_db():
        yield mock_db

    app.dependency_overrides[get_db] = mock_get_db

    response = client.post(
        f"/api/v1/projects/{project_id}/diagnoses",
        json={"request_payload": {}},
        headers={"X-User-Id": owner_id}
    )

    assert response.status_code == 422
    assert "request_payload" in str(response.json()["detail"]).lower()


def test_create_diagnosis_missing_identity_header(client, project_id):
    """401 when X-User-Id header is missing."""
    response = client.post(
        f"/api/v1/projects/{project_id}/diagnoses",
        json={"request_payload": {"prompt": "test"}}
    )

    assert response.status_code == 401
    assert "Missing" in response.json()["detail"]


def test_create_diagnosis_project_not_found(client, app, owner_id, project_id):
    """404 when user doesn't own the project."""
    # Setup: Mock Project Service to return None (not found or not owned)
    mock_service = AsyncMock()
    mock_service.get_project = AsyncMock(return_value=None)
    app.dependency_overrides[get_project_service] = lambda: mock_service

    response = client.post(
        f"/api/v1/projects/{project_id}/diagnoses",
        json={"request_payload": {"prompt": "test"}},
        headers={"X-User-Id": owner_id}
    )

    assert response.status_code == 404
    assert "Project not found" in response.json()["detail"]


def test_create_diagnosis_project_service_unavailable(client, app, owner_id, project_id):
    """503 when Project Service is unavailable."""
    # Setup: Mock Project Service to raise ServiceUnavailableException
    mock_service = AsyncMock()
    mock_service.get_project = AsyncMock(side_effect=ServiceUnavailableException("Timeout"))
    app.dependency_overrides[get_project_service] = lambda: mock_service

    response = client.post(
        f"/api/v1/projects/{project_id}/diagnoses",
        json={"request_payload": {"prompt": "test"}},
        headers={"X-User-Id": owner_id}
    )

    assert response.status_code == 503
    assert "Project Service unavailable" in response.json()["detail"]
