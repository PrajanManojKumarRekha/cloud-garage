"""Tests for GET /diagnoses/{id} endpoint (single diagnosis read)."""

import pytest
from uuid import uuid4, UUID
from datetime import datetime, timezone
from unittest.mock import AsyncMock, MagicMock
from fastapi.testclient import TestClient

from app.api.project_service import ServiceUnavailableException
from app.api.dependencies import get_project_service, get_db
from app.storage.models import Diagnosis
from app.config import Settings


@pytest.fixture
def test_settings(monkeypatch):
    """Create test settings."""
    # Set database URL for tests (in-memory SQLite is not compatible with PostgreSQL dialects)
    # We'll mock database operations anyway, so this just needs to be a valid format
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


@pytest.fixture
def diagnosis_id():
    """Consistent test diagnosis UUID."""
    return str(uuid4())


@pytest.fixture
def sample_diagnosis(owner_id, project_id, diagnosis_id):
    """Create a sample Diagnosis object (not persisted)."""
    return Diagnosis(
        id=UUID(diagnosis_id),
        project_id=UUID(project_id),
        owner_id=UUID(owner_id),
        status="SPEC_DRAFT",
        request_payload={"prompt": "Make my API faster"},
        analysis_context=None,
        draft_spec_payload=None,
        completed_at=None,
        created_at=datetime.now(timezone.utc),
        updated_at=datetime.now(timezone.utc),
    )


def test_get_diagnosis_success(client, app, owner_id, project_id, diagnosis_id, sample_diagnosis):
    """Successful diagnosis retrieval returns 200 with diagnosis data."""
    # Setup: Mock Project Service to return valid project
    mock_service = AsyncMock()
    mock_service.get_project = AsyncMock(return_value={"id": project_id})
    app.dependency_overrides[get_project_service] = lambda: mock_service

    # Mock database session
    mock_db = MagicMock()
    mock_query = MagicMock()
    mock_query.filter.return_value.first.return_value = sample_diagnosis
    mock_db.query.return_value = mock_query

    async def mock_get_db():
        yield mock_db

    app.dependency_overrides[get_db] = mock_get_db

    # Request with valid identity header
    response = client.get(
        f"/api/v1/projects/{project_id}/diagnoses/{diagnosis_id}",
        headers={"X-User-Id": owner_id}
    )

    assert response.status_code == 200
    data = response.json()
    assert data["id"] == diagnosis_id
    assert data["project_id"] == project_id
    assert data["owner_id"] == owner_id
    assert data["status"] == "SPEC_DRAFT"
    assert data["request_payload"] == {"prompt": "Make my API faster"}


def test_get_diagnosis_not_found(client, app, owner_id, project_id, diagnosis_id):
    """404 when diagnosis doesn't exist."""
    # Setup: Mock Project Service to return valid project
    mock_service = AsyncMock()
    mock_service.get_project = AsyncMock(return_value={"id": project_id})
    app.dependency_overrides[get_project_service] = lambda: mock_service

    # Mock database query returning None
    mock_db = MagicMock()
    mock_query = MagicMock()
    mock_query.filter.return_value.first.return_value = None
    mock_db.query.return_value = mock_query

    async def mock_get_db():
        yield mock_db

    app.dependency_overrides[get_db] = mock_get_db

    response = client.get(
        f"/api/v1/projects/{project_id}/diagnoses/{diagnosis_id}",
        headers={"X-User-Id": owner_id}
    )

    assert response.status_code == 404
    assert response.json()["status"] == 404
    assert "Diagnosis not found" in response.json()["detail"]


def test_get_diagnosis_project_not_found(client, app, owner_id, project_id, diagnosis_id):
    """404 when user doesn't own the project."""
    # Setup: Mock Project Service to return 404 (not found or not owned)
    mock_service = AsyncMock()
    mock_service.get_project = AsyncMock(return_value=None)
    app.dependency_overrides[get_project_service] = lambda: mock_service

    response = client.get(
        f"/api/v1/projects/{project_id}/diagnoses/{diagnosis_id}",
        headers={"X-User-Id": owner_id}
    )

    assert response.status_code == 404
    assert "Project not found" in response.json()["detail"]


def test_get_diagnosis_project_service_unavailable(client, app, owner_id, project_id, diagnosis_id):
    """503 when Project Service is unavailable."""
    # Setup: Mock Project Service to raise ServiceUnavailableException
    mock_service = AsyncMock()
    mock_service.get_project = AsyncMock(side_effect=ServiceUnavailableException("Timeout"))
    app.dependency_overrides[get_project_service] = lambda: mock_service

    response = client.get(
        f"/api/v1/projects/{project_id}/diagnoses/{diagnosis_id}",
        headers={"X-User-Id": owner_id}
    )

    assert response.status_code == 503
    assert response.json()["status"] == 503
    assert "Project Service unavailable" in response.json()["detail"]


def test_get_diagnosis_missing_identity_header(client, project_id, diagnosis_id):
    """401 when X-User-Id header is missing."""
    response = client.get(f"/api/v1/projects/{project_id}/diagnoses/{diagnosis_id}")

    assert response.status_code == 401
    assert "Missing" in response.json()["detail"]


def test_get_diagnosis_invalid_uuid_format(client, project_id, diagnosis_id):
    """401 when X-User-Id has invalid UUID format."""
    response = client.get(
        f"/api/v1/projects/{project_id}/diagnoses/{diagnosis_id}",
        headers={"X-User-Id": "not-a-uuid"}
    )

    assert response.status_code == 401
    assert "Invalid" in response.json()["detail"]


def test_get_diagnosis_invalid_diagnosis_id_format(client, app, owner_id, project_id):
    """404 when diagnosis_id is not a valid UUID."""
    # Mock project service to return valid project
    mock_service = AsyncMock()
    mock_service.get_project = AsyncMock(return_value={"id": project_id})
    app.dependency_overrides[get_project_service] = lambda: mock_service

    # Don't need to mock db since the UUID parse will fail before querying

    response = client.get(
        f"/api/v1/projects/{project_id}/diagnoses/not-a-uuid",
        headers={"X-User-Id": owner_id}
    )

    assert response.status_code == 404
    assert "Diagnosis not found" in response.json()["detail"]


def test_get_diagnosis_wrong_project_ownership(client, app, owner_id, project_id, diagnosis_id):
    """404 when diagnosis exists but belongs to different project."""
    different_project_id = str(uuid4())

    # Setup: Mock Project Service to return the request project
    mock_service = AsyncMock()
    mock_service.get_project = AsyncMock(return_value={"id": project_id})
    app.dependency_overrides[get_project_service] = lambda: mock_service

    # Mock database with diagnosis from different project
    # Query filters by project_id, owner_id, and diagnosis_id, so returns None
    mock_db = MagicMock()
    mock_query = MagicMock()
    mock_query.filter.return_value.first.return_value = None
    mock_db.query.return_value = mock_query

    async def mock_get_db():
        yield mock_db

    app.dependency_overrides[get_db] = mock_get_db

    response = client.get(
        f"/api/v1/projects/{project_id}/diagnoses/{diagnosis_id}",
        headers={"X-User-Id": owner_id}
    )

    assert response.status_code == 404
    assert "Diagnosis not found" in response.json()["detail"]
