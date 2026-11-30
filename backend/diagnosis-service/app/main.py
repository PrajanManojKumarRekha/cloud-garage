"""FastAPI application entry point for the Diagnosis Service."""

import asyncio
import logging
import os
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from sqlalchemy.exc import SQLAlchemyError
from starlette.exceptions import HTTPException

from app.api import problems
from app.api.dependencies import build_job_runner, get_session_factory
from app.api.internal import router as internal_router
from app.api.raw_code import keep_sweeping, run_and_clean
from app.api.routes import router as diagnoses_router
from app.config import Settings
from app.logging_setup import configure_logging
from app.health import router as health_router
from app.jobs.service_bus import (
    ServiceBusJobDispatcher,
    ServiceBusJobWorker,
    create_service_bus_client,
)
from app.llm.factory import create_llm_client
from app.scoring.api import router as scoring_router

logger = logging.getLogger(__name__)


def _validation_path(loc: tuple) -> str:
    """FastAPI's error location, e.g. ("body", "runs", 0, "metrics"), as one dotted path string."""
    parts: list[str] = []
    for part in loc:
        if isinstance(part, int):
            parts[-1] = f"{parts[-1]}[{part}]"
        else:
            parts.append(str(part))
    return ".".join(parts)


async def _resume_jobs(application: FastAPI) -> None:
    try:
        await build_job_runner(application).resume_jobs()
    except Exception:
        logger.exception("Could not resume queued or retrying diagnosis jobs at startup")


async def _clean_up_raw_code(resumed: asyncio.Task) -> None:
    # Wait until resumed jobs have settled (they still need their files), then sweep up for good.
    await asyncio.wait({resumed})
    await keep_sweeping(get_session_factory())


async def _execute_service_bus_message(application: FastAPI, message):
    runner = build_job_runner(application)
    await runner.validate_message(message)
    if message.kind == "runExperiment":
        return await run_and_clean(
            runner, message.job_id, message.diagnosis_id, get_session_factory()
        )
    return await runner.run_until_settled(message.job_id)


async def _recover_service_bus_jobs(dispatcher: ServiceBusJobDispatcher) -> None:
    while True:
        try:
            await dispatcher.recover_pending()
        except SQLAlchemyError as error:
            logger.warning(
                "Diagnosis Service Bus pending-job recovery failed (%s)",
                type(error).__name__,
            )
        await asyncio.sleep(dispatcher.recovery_interval_seconds)


async def _stop_tasks(tasks: list[asyncio.Task]) -> None:
    for task in tasks:
        if not task.done():
            task.cancel()
    if tasks:
        await asyncio.gather(*tasks, return_exceptions=True)


@asynccontextmanager
async def _lifespan(application: FastAPI):
    # Settle jobs left queued or retrying by a restart, without delaying startup, then keep removing
    # stored repository code that no run needs any more. Skipped when no database is configured, so a
    # health-only deployment still starts.
    configure_logging()
    settings = application.state.settings
    tasks: list[asyncio.Task] = []
    database_configured = bool(os.getenv("DIAGNOSIS_DATABASE_URL"))

    if settings.service_bus_enabled:
        if not database_configured:
            raise RuntimeError(
                "Service Bus diagnosis processing requires DIAGNOSIS_DATABASE_URL."
            )

        client, credential = create_service_bus_client(settings)
        try:
            async with client:
                runner = build_job_runner(application)
                dispatcher = ServiceBusJobDispatcher(
                    client,
                    settings.service_bus_queue_name,
                    runner,
                )
                application.state.job_dispatcher = dispatcher
                worker = ServiceBusJobWorker(
                    client,
                    settings.service_bus_queue_name,
                    lambda message: _execute_service_bus_message(application, message),
                    settings.service_bus_concurrency,
                    settings.service_bus_lock_renewal_seconds,
                )
                tasks = [
                    asyncio.create_task(_recover_service_bus_jobs(dispatcher)),
                    asyncio.create_task(worker.run_forever()),
                    asyncio.create_task(keep_sweeping(get_session_factory())),
                ]
                try:
                    yield
                finally:
                    await _stop_tasks(tasks)
        finally:
            application.state.job_dispatcher = None
            if credential is not None:
                await credential.close()
        return

    if database_configured:
        resumed = asyncio.create_task(_resume_jobs(application))
        tasks = [resumed, asyncio.create_task(_clean_up_raw_code(resumed))]
    try:
        yield
    finally:
        await _stop_tasks(tasks)


def create_app(settings: Settings | None = None) -> FastAPI:
    """Build an app from supplied settings or the current environment."""
    if settings is None:
        settings = Settings()

    docs_enabled = settings.environment in ("dev-local", "dev")
    application = FastAPI(
        title=settings.app_name,
        docs_url="/docs" if docs_enabled else None,
        redoc_url="/redoc" if docs_enabled else None,
        openapi_url="/openapi.json" if docs_enabled else None,
        lifespan=_lifespan,
    )
    application.include_router(health_router)
    application.include_router(scoring_router)
    application.include_router(diagnoses_router)
    application.include_router(internal_router)
    application.state.llm_client = create_llm_client(settings)
    application.state.settings = settings
    application.state.job_dispatcher = None

    # Register error handlers for RFC 9457 problem details
    @application.exception_handler(ValueError)
    async def handle_validation_error(request, exc):
        """400 Bad Request for validation errors."""
        problem = problems.bad_request(str(exc))
        return JSONResponse(
            status_code=400,
            content=problem.to_dict(),
            media_type="application/problem+json"
        )

    @application.exception_handler(RequestValidationError)
    async def handle_request_validation_error(request, exc):
        """422 Unprocessable Content for request validation errors, each bad field listed under `errors`."""
        errors = [
            {"path": _validation_path(error["loc"]), "message": error["msg"].removeprefix("Value error, ")}
            for error in exc.errors()
        ]
        problem = problems.unprocessable("The request is invalid.")
        return JSONResponse(
            status_code=422,
            content={**problem.to_dict(), "errors": errors},
            media_type="application/problem+json"
        )

    # Registered on Starlette's own HTTPException, not fastapi.HTTPException: Starlette's router
    # raises the former directly for an unmatched route (404) or wrong method (405), and Starlette
    # looks up handlers by walking the raised exception's own MRO, which only reaches a *base* class.
    @application.exception_handler(HTTPException)
    async def handle_http_exception(request, exc):
        """RFC 9457 problem details for every HTTPException; a structured {"message", "problems"}
        detail (e.g. the scoring endpoint) keeps its field-level problems under `errors`."""
        detail = exc.detail
        if isinstance(detail, dict):
            problem = problems.from_status(exc.status_code, detail.get("message", ""))
            content = problem.to_dict()
            if "problems" in detail:
                content["errors"] = detail["problems"]
        else:
            problem = problems.from_status(exc.status_code, str(detail))
            content = problem.to_dict()

        return JSONResponse(
            status_code=exc.status_code,
            content=content,
            headers=exc.headers,
            media_type="application/problem+json"
        )

    @application.exception_handler(Exception)
    async def handle_unexpected_error(request, exc):
        """500 Internal Server Error for unexpected exceptions."""
        # Log the error (not shown here)
        # Never expose internal details to client
        problem = problems.internal_error()
        return JSONResponse(
            status_code=500,
            content=problem.to_dict(),
            media_type="application/problem+json"
        )

    return application


app = create_app()
