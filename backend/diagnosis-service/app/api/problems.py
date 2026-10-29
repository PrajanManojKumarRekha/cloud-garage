"""RFC 9457 Problem Details for HTTP API error responses."""

from dataclasses import dataclass
from typing import Optional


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
