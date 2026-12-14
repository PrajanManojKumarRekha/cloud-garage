"""FastAPI dependency injection for HTTP handlers."""

import asyncio
import os
from typing import Generator

from fastapi import Request
from sqlalchemy.orm import Session

from app.api.identity import current_owner
from app.api.project_service import ProjectServiceClient
from app.api.repository_service import DEFAULT_REPOSITORY_SERVICE_URI, RepositoryServiceClient
from app.jobs import InProcessJobRunner
from app.sandbox.setup import build_sandbox_runner
from app.storage.database import create_database_engine, create_session_factory

_session_factory = None


def _get_session_factory():
    """Lazily initialize the session factory on first use."""
    global _session_factory
    if _session_factory is None:
        engine = create_database_engine()
        _session_factory = create_session_factory(engine)
    return _session_factory


def get_session_factory():
    """The shared session factory, for work that runs outside a request (cleanup tasks)."""
    return _get_session_factory()


async def get_db() -> Generator[Session, None, None]:
    """
    Provide a SQLAlchemy session for the request.

    SQLAlchemy sessions are synchronous and can block the event loop.
    This dependency runs the session creation in a worker thread and
    ensures cleanup after the handler returns.

    Yields:
        SQLAlchemy Session bound to the current request
    """
    def _create_session():
        """Create session in thread."""
        factory = _get_session_factory()
        return factory()

    # Create session in worker thread (don't block event loop)
    session = await asyncio.to_thread(_create_session)

    try:
        yield session
    finally:
        # Ensure session is closed after handler
        await asyncio.to_thread(session.close)


async def get_project_service() -> ProjectServiceClient:
    """
    Provide a Project Service HTTP client for the request.

    Returns a new client instance for each request with configured timeout.
    The client uses async HTTP (httpx.AsyncClient) internally.

    Returns:
        ProjectServiceClient configured with base URL and timeout
    """
    base_url = os.getenv(
        "PROJECT_SERVICE_URI",
        "http://project-service:8080"
    )
    return ProjectServiceClient(base_url=base_url, timeout=5.0)


async def get_repository_service() -> RepositoryServiceClient:
    """
    Provide a Repository Integration Service client for the request: the source of a project's linked
    repositories and their files.

    REPOSITORY_SERVICE_URI says where it is; INTERNAL_API_SECRET is the shared secret its /internal
    endpoints require (without it no repository is read and the diagnosis gets a warning).
    """
    return RepositoryServiceClient(
        base_url=os.getenv("REPOSITORY_SERVICE_URI") or DEFAULT_REPOSITORY_SERVICE_URI,
        internal_secret=os.getenv("INTERNAL_API_SECRET"),
    )


def build_job_runner(application) -> InProcessJobRunner:
    """The one in-process job runner for an app, built on first use (needs the database)."""
    state = application.state
    if getattr(state, "job_runner", None) is None:
        sessions = _get_session_factory()
        # No simulated runner: without a sandbox runner (DIAGNOSIS_SANDBOX_BACKEND) results are "not measured".
        state.job_runner = InProcessJobRunner(
            sessions, state.llm_client, None, sandbox_runner=build_sandbox_runner(sessions)
        )
    return state.job_runner


def get_job_runner(request: Request) -> InProcessJobRunner:
    return build_job_runner(request.app)


def get_job_dispatcher(request: Request):
    """Return the optional Service Bus dispatcher; None selects the SCRUM-88 local runner."""
    return getattr(request.app.state, "job_dispatcher", None)
