"""RFC 9457 Problem Details for HTTP API error responses."""

from dataclasses import dataclass
from http import HTTPStatus
from typing import Optional, Callable


@dataclass
class ProblemDetail:
    """RFC 9457 Problem Details for HTTP APIs.

    Standard error response format that includes:
    - type: URI identifying the error type
    - title: Human-readable summary
    - status: HTTP status code
    - detail: Human-readable explanation
    """
    type: str
    title: str
    status: int
    detail: str

    def to_dict(self) -> dict:
        """Convert to JSON-serializable dict."""
        return {
            "type": self.type,
            "title": self.title,
            "status": self.status,
            "detail": self.detail,
        }


def bad_request(detail: str) -> ProblemDetail:
    """400 Bad Request error response."""
    return ProblemDetail(
        type="https://garage-api.example.com/errors/bad-request",
        title="Bad Request",
        status=400,
        detail=detail,
    )


def unauthorized(detail: str) -> ProblemDetail:
    """401 Unauthorized error response."""
    return ProblemDetail(
        type="https://garage-api.example.com/errors/unauthorized",
        title="Unauthorized",
        status=401,
        detail=detail,
    )


def unprocessable(detail: str) -> ProblemDetail:
    """422 Unprocessable Content error response; callers may add an `errors` list to its dict."""
    return ProblemDetail(
        type="https://garage-api.example.com/errors/unprocessable-content",
        title="Unprocessable Content",
        status=422,
        detail=detail,
    )


def not_found(detail: str) -> ProblemDetail:
    """404 Not Found error response."""
    return ProblemDetail(
        type="https://garage-api.example.com/errors/not-found",
        title="Not Found",
        status=404,
        detail=detail,
    )


def conflict(detail: str) -> ProblemDetail:
    """409 Conflict error response."""
    return ProblemDetail(
        type="https://garage-api.example.com/errors/conflict",
        title="Conflict",
        status=409,
        detail=detail,
    )


def service_unavailable(detail: str = "A required service is temporarily unavailable") -> ProblemDetail:
    """503 Service Unavailable error response."""
    return ProblemDetail(
        type="https://garage-api.example.com/errors/service-unavailable",
        title="Service Unavailable",
        status=503,
        detail=detail,
    )


def internal_error(detail: str = "An unexpected error occurred") -> ProblemDetail:
    """500 Internal Server Error response (no details exposed)."""
    return ProblemDetail(
        type="https://garage-api.example.com/errors/internal-error",
        title="Internal Server Error",
        status=500,
        detail=detail,
    )


_BUILDERS: dict[int, Callable[[str], ProblemDetail]] = {
    400: bad_request,
    401: unauthorized,
    404: not_found,
    409: conflict,
    422: unprocessable,
    503: service_unavailable,
}


def from_status(status: int, detail: str) -> ProblemDetail:
    """The ProblemDetail for any HTTP status code: a specific builder's shape when one exists above,
    otherwise a generic one titled from the status code itself (e.g. 429 -> "Too Many Requests")."""
    builder = _BUILDERS.get(status)
    if builder is not None:
        return builder(detail)
    return ProblemDetail(
        type=f"https://garage-api.example.com/errors/http-{status}",
        title=HTTPStatus(status).phrase,
        status=status,
        detail=detail,
    )
