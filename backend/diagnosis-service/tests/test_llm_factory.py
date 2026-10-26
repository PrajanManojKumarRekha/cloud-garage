"""Configuration-driven client selection without real provider calls."""

import pytest
from pydantic import ValidationError

from app.config import Settings
from app.llm.client import LlmClient
from app.llm.factory import create_llm_client
from app.llm.fallback import FallbackLlmClient
from app.llm.mock import MockLlmClient
from app.llm.providers.gemini import GeminiProvider
from app.llm.providers.openai import OpenAIProvider


@pytest.fixture(autouse=True)
def clear_llm_environment(monkeypatch):
    monkeypatch.delenv("DIAGNOSIS_LLM_PROVIDER", raising=False)


def test_default_configuration_selects_fallback_client():
    settings = Settings()

    client = create_llm_client(settings)

    assert settings.llm_provider == "fallback"
    assert isinstance(client, FallbackLlmClient)
    assert isinstance(client.primary, GeminiProvider)
    assert isinstance(client.secondary, OpenAIProvider)


def test_app_automatically_uses_fallback_client():
    from app.main import create_app

    application = create_app()

    assert isinstance(application.state.llm_client, FallbackLlmClient)


@pytest.mark.parametrize("provider", ["mock", "openai", "unknown", "", "MOCK"])
def test_unsupported_provider_is_rejected(provider):
    with pytest.raises(ValidationError):
        Settings(
            llm_provider=provider,
            gemini_api_key="test-placeholder",
            openai_api_key="test-placeholder",
        )


@pytest.mark.asyncio
async def test_same_caller_accepts_another_implementation():
    async def request_text(client: LlmClient) -> str:
        return await client.complete("Prompt")

    assert await request_text(MockLlmClient("simulated response")) == "simulated response"
