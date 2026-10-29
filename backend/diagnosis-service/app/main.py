"""FastAPI application entry point for the Diagnosis Service."""

from fastapi import FastAPI

from app.config import Settings
from app.health import router as health_router
from app.llm.factory import create_llm_client
from app.scoring.api import router as scoring_router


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
    )
    application.include_router(health_router)
    application.include_router(scoring_router)
    application.state.llm_client = create_llm_client(settings)
    return application


app = create_app()
