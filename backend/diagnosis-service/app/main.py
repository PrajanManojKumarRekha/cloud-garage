"""FastAPI application entry point for the Diagnosis Service."""

from fastapi import FastAPI

from app.config import Settings


def create_app(settings: Settings | None = None) -> FastAPI:
    """Build an app from supplied settings or the current environment."""
    if settings is None:
        settings = Settings()

    docs_enabled = settings.environment == "dev"
    return FastAPI(
        title=settings.app_name,
        docs_url="/docs" if docs_enabled else None,
        redoc_url="/redoc" if docs_enabled else None,
        openapi_url="/openapi.json" if docs_enabled else None,
    )


app = create_app()
