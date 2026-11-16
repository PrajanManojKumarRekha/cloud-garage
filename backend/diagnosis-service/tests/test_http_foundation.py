"""Tests for HTTP foundation: identity parsing, Project Service calls, error handling."""

import pytest
import httpx
from unittest.mock import patch, AsyncMock, MagicMock
from fastapi import HTTPException, Query
from fastapi.testclient import TestClient

from app.api.identity import current_owner
from app.api.problems import (
    bad_request,
    not_found,
    service_unavailable,
    internal_error,
)
from app.api.project_service import ProjectServiceClient, ServiceUnavailableException
from app.config import Settings


# Fixtures
@pytest.fixture
def test_settings():
    """Create test settings."""
    return Settings(
        app_name="diagnosis-service-test",
        environment="dev-local",
        gemini_api_key="test-only-gemini",
        openai_api_key="test-only-openai",
    )


@pytest.fixture
def app(test_settings):
    """Create FastAPI app for testing."""
    # Import here (after conftest) to ensure test settings apply
    from app.main import create_app
    return create_app(test_settings)


@pytest.fixture
def client(app):
    """Create test client."""
    return TestClient(app)


@pytest.fixture
def mock_project_service():
    """Create a mock ProjectServiceClient."""
    return AsyncMock(spec=ProjectServiceClient)


# Identity parsing tests
@pytest.mark.asyncio
async def test_current_owner_valid_uuid():
    """Valid UUID header should return the owner ID."""
    valid_uuid = "f1e2d3c4-b5a6-4978-8765-432109876543"
    result = await current_owner(x_user_id=valid_uuid)
    assert result == valid_uuid


@pytest.mark.asyncio
async def test_current_owner_missing_header():
    """Missing X-User-Id header should raise 401."""
    with pytest.raises(HTTPException) as exc_info:
        await current_owner(x_user_id=None)

    assert exc_info.value.status_code == 401
    assert "Missing" in exc_info.value.detail


@pytest.mark.asyncio
async def test_current_owner_invalid_uuid_format():
    """Invalid UUID format should raise 401."""
    with pytest.raises(HTTPException) as exc_info:
        await current_owner(x_user_id="not-a-uuid")

    assert exc_info.value.status_code == 401
    assert "Invalid" in exc_info.value.detail


@pytest.mark.asyncio
async def test_current_owner_partial_uuid():
    """Partial UUID should raise 401."""
    with pytest.raises(HTTPException) as exc_info:
        await current_owner(x_user_id="f1e2d3c4-b5a6-4978")

    assert exc_info.value.status_code == 401


# Problem details tests
def test_bad_request_problem_detail():
    """Bad request should return 400 with correct structure."""
    detail = "Invalid spec format"
    problem = bad_request(detail)

    assert problem.status == 400
    assert problem.title == "Bad Request"
    assert problem.detail == detail
    assert "type" in problem.to_dict()


def test_not_found_problem_detail():
    """Not found should return 404."""
    problem = not_found("Project not found")

    assert problem.status == 404
    assert problem.title == "Not Found"
    dict_form = problem.to_dict()
    assert dict_form["status"] == 404


def test_service_unavailable_problem_detail():
    """Service unavailable should return 503."""
    problem = service_unavailable()

    assert problem.status == 503
    assert problem.title == "Service Unavailable"


def test_internal_error_problem_detail():
    """Internal error should return 500 without exposure."""
    problem = internal_error()

    assert problem.status == 500
    assert problem.title == "Internal Server Error"
    # Should not expose details
    assert "database" not in problem.detail.lower()


# Project Service client tests
@pytest.mark.asyncio
async def test_project_service_get_project_success():
    """Successful project retrieval should return project dict."""
    client = ProjectServiceClient(base_url="http://project-service:8080")

    mock_response = MagicMock()
    mock_response.status_code = 200
    mock_response.json.return_value = {
        "id": "proj-123",
        "name": "Test Project",
        "owner_id": "f1e2d3c4-b5a6-4978-8765-432109876543"
    }

    with patch("httpx.AsyncClient.get", new_callable=AsyncMock) as mock_get:
        mock_get.return_value = mock_response

        result = await client.get_project("proj-123", "f1e2d3c4-b5a6-4978-8765-432109876543")

        assert result is not None
        assert result["id"] == "proj-123"
        mock_get.assert_called_once()


@pytest.mark.asyncio
async def test_project_service_get_project_not_found():
    """404 response should return None (user doesn't own project)."""
    client = ProjectServiceClient(base_url="http://project-service:8080")

    mock_response = MagicMock()
    mock_response.status_code = 404

    with patch("httpx.AsyncClient.get", new_callable=AsyncMock) as mock_get:
        mock_get.return_value = mock_response

        result = await client.get_project("proj-123", "f1e2d3c4-b5a6-4978-8765-432109876543")

        assert result is None


@pytest.mark.asyncio
async def test_project_service_get_project_unavailable():
    """503 response should raise ServiceUnavailableException."""
    client = ProjectServiceClient(base_url="http://project-service:8080")

    mock_response = MagicMock()
    mock_response.status_code = 503

    with patch("httpx.AsyncClient.get", new_callable=AsyncMock) as mock_get:
        mock_get.return_value = mock_response

        with pytest.raises(ServiceUnavailableException):
            await client.get_project("proj-123", "f1e2d3c4-b5a6-4978-8765-432109876543")


@pytest.mark.asyncio
async def test_project_service_get_project_timeout():
    """Timeout exception should raise ServiceUnavailableException after retry."""
    client = ProjectServiceClient(base_url="http://project-service:8080", timeout=0.1)

    with patch("httpx.AsyncClient.get", new_callable=AsyncMock) as mock_get:
        mock_get.side_effect = httpx.TimeoutException("Request timeout")

        with pytest.raises(ServiceUnavailableException) as exc_info:
            await client.get_project("proj-123", "f1e2d3c4-b5a6-4978-8765-432109876543")

        assert "timeout" in str(exc_info.value).lower()
        # Should have retried once
        assert mock_get.call_count == 2


@pytest.mark.asyncio
async def test_project_service_get_project_connection_error():
    """Connection error should be retried, then raise ServiceUnavailableException."""
    client = ProjectServiceClient(base_url="http://project-service:8080")

    with patch("httpx.AsyncClient.get", new_callable=AsyncMock) as mock_get:
        mock_get.side_effect = httpx.ConnectError("Connection refused")

        with pytest.raises(ServiceUnavailableException) as exc_info:
            await client.get_project("proj-123", "f1e2d3c4-b5a6-4978-8765-432109876543")

        # Should have retried once
        assert mock_get.call_count == 2


# Health endpoint tests (existing, should still work)
def test_health_endpoint(client):
    """Health endpoint should return UP regardless of identity."""
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "UP"}


# Structured error details become a problem body, their field-level problems kept under `errors`
def test_dict_error_detail_becomes_a_problem_body_with_errors(app):
    @app.get("/_test/structured-error")
    def structured_error():
        raise HTTPException(422, {"message": "bad input", "problems": [{"path": "a", "message": "b"}]})

    response = TestClient(app).get("/_test/structured-error")

    assert response.status_code == 422
    assert response.headers["content-type"].startswith("application/problem+json")
    body = response.json()
    assert body["title"] == "Unprocessable Content"
    assert body["detail"] == "bad input"
    assert body["errors"] == [{"path": "a", "message": "b"}]


def test_string_error_detail_still_uses_the_problem_body(app):
    @app.get("/_test/plain-error")
    def plain_error():
        raise HTTPException(409, "already running")

    response = TestClient(app).get("/_test/plain-error")

    assert response.status_code == 409
    assert response.headers["content-type"].startswith("application/problem+json")
    assert response.json()["detail"] == "already running"
    assert response.json()["title"] == "Conflict"


def test_a_status_without_a_specific_title_still_gets_the_right_one(app):
    """Previously fell through to a mislabeled 500 body; any status now gets its own real title."""
    @app.get("/_test/rate-limited")
    def rate_limited():
        raise HTTPException(429, "slow down")

    response = TestClient(app).get("/_test/rate-limited")

    assert response.status_code == 429
    body = response.json()
    assert body["status"] == 429
    assert body["title"] == "Too Many Requests"
    assert body["detail"] == "slow down"


def test_an_http_exception_keeps_its_headers(app):
    @app.get("/_test/rate-limited-with-header")
    def rate_limited_with_header():
        raise HTTPException(429, "slow down", headers={"Retry-After": "30"})

    response = TestClient(app).get("/_test/rate-limited-with-header")

    assert response.status_code == 429
    assert response.headers["retry-after"] == "30"


def test_an_unmatched_route_still_uses_the_problem_body(client):
    """Starlette's router raises its own HTTPException for this, not fastapi's; both must be caught."""
    response = client.get("/_test/no-such-route")

    assert response.status_code == 404
    assert response.headers["content-type"].startswith("application/problem+json")
    body = response.json()
    assert body["title"] == "Not Found"
    assert body["status"] == 404


def test_a_wrong_method_still_uses_the_problem_body(client):
    response = client.delete("/health")

    assert response.status_code == 405
    assert response.headers["content-type"].startswith("application/problem+json")
    assert response.json()["title"] == "Method Not Allowed"


def test_a_misconfiguration_is_a_500_not_a_400(app):
    """A RuntimeError (e.g. a missing DB config) is our fault, not the client's; must not be a 400."""
    @app.get("/_test/misconfigured")
    def misconfigured():
        raise RuntimeError("DIAGNOSIS_DATABASE_URL is required for database operations")

    response = TestClient(app, raise_server_exceptions=False).get("/_test/misconfigured")

    assert response.status_code == 500
    body = response.json()
    assert body["title"] == "Internal Server Error"
    assert "DATABASE_URL" not in body["detail"]


def test_a_request_validation_error_lists_the_bad_field(app):
    @app.get("/_test/validated")
    def validated(count: int = Query(..., ge=1)):
        return {"count": count}

    response = TestClient(app).get("/_test/validated", params={"count": 0})

    assert response.status_code == 422
    body = response.json()
    assert body["title"] == "Unprocessable Content"
    assert body["errors"] == [{"path": "query.count", "message": "Input should be greater than or equal to 1"}]


# Project context lookup shares the project lookup's rules
@pytest.mark.asyncio
async def test_project_service_get_project_context_uses_the_context_url_and_identity():
    client = ProjectServiceClient(base_url="http://project-service:8080")
    response = MagicMock()
    response.status_code = 200
    response.json.return_value = {"project": {"id": "p"}, "components": []}

    with patch("httpx.AsyncClient.get", new_callable=AsyncMock) as mock_get:
        mock_get.return_value = response
        result = await client.get_project_context("proj-123", "f1e2d3c4-b5a6-4978-8765-432109876543")

    assert result == {"project": {"id": "p"}, "components": []}
    assert mock_get.call_args.args[0] == "http://project-service:8080/api/v1/projects/proj-123/context"
    assert mock_get.call_args.kwargs["headers"] == {"X-User-Id": "f1e2d3c4-b5a6-4978-8765-432109876543"}


@pytest.mark.asyncio
async def test_project_service_get_project_context_not_owned_returns_none():
    client = ProjectServiceClient(base_url="http://project-service:8080")
    response = MagicMock()
    response.status_code = 404

    with patch("httpx.AsyncClient.get", new_callable=AsyncMock) as mock_get:
        mock_get.return_value = response
        assert await client.get_project_context("proj-123", "f1e2d3c4-b5a6-4978-8765-432109876543") is None


@pytest.mark.asyncio
async def test_project_service_get_project_context_unavailable_is_retried_then_raised():
    client = ProjectServiceClient(base_url="http://project-service:8080")

    with patch("httpx.AsyncClient.get", new_callable=AsyncMock) as mock_get:
        mock_get.side_effect = httpx.ConnectError("Connection refused")
        with pytest.raises(ServiceUnavailableException):
            await client.get_project_context("proj-123", "f1e2d3c4-b5a6-4978-8765-432109876543")
        assert mock_get.call_count == 2


@pytest.mark.asyncio
async def test_project_service_get_project_context_503_is_not_retried():
    client = ProjectServiceClient(base_url="http://project-service:8080")
    response = MagicMock()
    response.status_code = 503

    with patch("httpx.AsyncClient.get", new_callable=AsyncMock) as mock_get:
        mock_get.return_value = response
        with pytest.raises(ServiceUnavailableException):
            await client.get_project_context("proj-123", "f1e2d3c4-b5a6-4978-8765-432109876543")
        mock_get.assert_called_once()
