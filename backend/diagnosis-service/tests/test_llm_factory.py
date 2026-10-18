"""Configuration-driven client selection without real provider calls."""

import os
import subprocess
import sys

import pytest
from pydantic import ValidationError

from app.config import Settings
from app.llm.client import LlmClient
from app.llm.factory import create_llm_client
from app.llm.mock import MockLlmClient


@pytest.fixture(autouse=True)
def clear_llm_environment(monkeypatch):
    for name in ("DIAGNOSIS_LLM_PROVIDER", "DIAGNOSIS_LLM_MOCK_RESPONSE"):
        monkeypatch.delenv(name, raising=False)


@pytest.mark.asyncio
async def test_default_configuration_selects_mock():
    settings = Settings()

    client = create_llm_client(settings)

    assert settings.llm_provider == "mock"
    assert isinstance(client, MockLlmClient)
    assert await client.complete("Any prompt") == "simulated response"


@pytest.mark.asyncio
async def test_app_automatically_uses_configured_mock(monkeypatch):
    from app.main import create_app

    monkeypatch.setenv("DIAGNOSIS_LLM_PROVIDER", "mock")
    monkeypatch.setenv("DIAGNOSIS_LLM_MOCK_RESPONSE", '{"recommendations": []}')

    application = create_app()

    assert isinstance(application.state.llm_client, MockLlmClient)
    assert await application.state.llm_client.complete("Prompt") == '{"recommendations": []}'


@pytest.mark.parametrize("provider", ["unknown", "", "MOCK"])
def test_unsupported_provider_is_rejected(provider):
    with pytest.raises(ValidationError):
        Settings(llm_provider=provider)


def test_openai_selection_does_not_silently_use_mock():
    with pytest.raises(NotImplementedError, match="OpenAI.*not implemented"):
        create_llm_client(Settings(llm_provider="openai"))


def test_openai_selection_stops_app_startup():
    environment = dict(
        os.environ, DIAGNOSIS_ENVIRONMENT="dev", DIAGNOSIS_LLM_PROVIDER="openai"
    )
    result = subprocess.run(
        [sys.executable, "-c", "from app.main import app"],
        env=environment,
        capture_output=True,
        text=True,
        timeout=10,
    )

    assert result.returncode != 0
    assert "NotImplementedError" in result.stderr
    assert "OpenAI" in result.stderr


@pytest.mark.asyncio
async def test_same_caller_accepts_another_implementation():
    class TestClient(LlmClient):
        async def complete(self, prompt: str) -> str:
            return f"test substitute: {prompt}"

    async def request_text(client: LlmClient) -> str:
        return await client.complete("Prompt")

    assert await request_text(TestClient()) == "test substitute: Prompt"
    assert await request_text(create_llm_client(Settings())) == "simulated response"
