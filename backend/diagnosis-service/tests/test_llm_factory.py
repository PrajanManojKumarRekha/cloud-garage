"""Verify fallback wiring and startup validation without provider calls."""

import os
import subprocess
import sys

import pytest
from pydantic import ValidationError

from app.config import Settings
from app.llm.client import LlmClient
from app.llm.factory import create_llm_client
from app.llm.fallback import FallbackLlmClient
from app.llm.mock import MockLlmClient


def test_factory_wires_provider_settings():
    settings = Settings(
        gemini_model="test-primary", openai_model="test-secondary",
        llm_timeout_per_provider=10, llm_timeout_overall=20,
    )
    client = create_llm_client(settings)

    assert isinstance(client, FallbackLlmClient)
    assert client.primary.provider_name == "gemini"
    assert client.secondary.provider_name == "openai"
    assert client.primary.api_key == "test-only-gemini"
    assert client.secondary.api_key == "test-only-openai"
    assert client.primary.model_id == "test-primary"
    assert client.secondary.model_id == "test-secondary"
    assert client.timeout_per_provider == 10
    assert client.timeout_overall == 20
    assert client.secondary.request_timeout == 10


@pytest.mark.asyncio
async def test_app_uses_fallback_client():
    from app.main import create_app

    application = create_app()
    client = application.state.llm_client
    assert isinstance(client, FallbackLlmClient)
    assert await client.complete("Prompt") == "gemini test response"
    assert client.last_provider_used == "gemini"


@pytest.mark.parametrize("provider", ["unknown", "", "MOCK", "mock", "openai"])
def test_unsupported_provider_is_rejected(provider):
    with pytest.raises(ValidationError) as error:
        Settings(llm_provider=provider)
    assert "llm_provider" in {item["loc"][0] for item in error.value.errors()}


@pytest.mark.parametrize(
    "missing", ["DIAGNOSIS_GEMINI_API_KEY", "DIAGNOSIS_OPENAI_API_KEY"]
)
def test_missing_credentials_stop_real_app_startup(missing):
    # A fresh interpreter uses real startup code, without pytest's factory patches.
    environment = dict(os.environ)
    environment.pop(missing, None)
    result = subprocess.run(
        [sys.executable, "-c", "from app.main import app"],
        env=environment, capture_output=True, text=True, timeout=30,
    )
    assert result.returncode != 0
    assert "ValidationError" in result.stderr
    assert missing.removeprefix("DIAGNOSIS_").lower() in result.stderr


@pytest.mark.asyncio
async def test_same_caller_accepts_another_implementation():
    class TestClient(LlmClient):
        async def complete(self, prompt: str) -> str:
            return f"test substitute: {prompt}"

    async def request_text(client: LlmClient) -> str:
        return await client.complete("Prompt")

    assert await request_text(TestClient()) == "test substitute: Prompt"
    assert await request_text(MockLlmClient("simulated response")) == "simulated response"
    assert await request_text(create_llm_client(Settings())) == "gemini test response"
