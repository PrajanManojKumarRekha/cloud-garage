"""Liveness endpoint for the Diagnosis Service."""

from fastapi import APIRouter

router = APIRouter()


@router.get("/health")
async def health() -> dict[str, str]:
    """Confirm that the app can receive and answer a request."""
    return {"status": "UP"}
