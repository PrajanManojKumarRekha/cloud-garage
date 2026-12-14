"""HTTP behavior and async handler contract for the liveness endpoint."""

import inspect

import pytest
from httpx import ASGITransport, AsyncClient

from app.config import Settings
from app.health import health


@pytest.mark.asyncio
@pytest.mark.parametrize("environment", ["dev-local", "dev", "prod"])
async def test_health_returns_up_in_each_environment(environment):
    from app.main import create_app

    application = create_app(Settings(environment=environment))

    async with AsyncClient(
        transport=ASGITransport(app=application), base_url="http://test"
    ) as client:
        response = await client.get("/health")

    assert response.status_code == 200
    assert response.json() == {"status": "UP"}
    assert response.headers["content-type"] == "application/json"


def test_health_handler_is_async():
    assert inspect.iscoroutinefunction(health)
