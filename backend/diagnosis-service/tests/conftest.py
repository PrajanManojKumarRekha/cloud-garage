"""Isolate unit tests from developer credentials and external providers."""

import os
import socket

import pytest

from app.llm.client import LlmClient


class TestProvider(LlmClient):
    """A constructor-compatible provider substitute used only by tests."""

    __test__ = False

    def __init__(self, api_key: str, model: str, provider_name: str):
        self.api_key = api_key
        self.model_id = model
        self.provider_name = provider_name

    async def complete(self, prompt: str) -> str:
        return f"{self.provider_name} test response"


@pytest.fixture(autouse=True)
def isolated_service(monkeypatch):
    """Apply before app imports; never load .env or use real provider clients."""
    for name in tuple(os.environ):
        if name.startswith("DIAGNOSIS_"):
            monkeypatch.delenv(name)
    monkeypatch.setenv("DIAGNOSIS_GEMINI_API_KEY", "test-only-gemini")
    monkeypatch.setenv("DIAGNOSIS_OPENAI_API_KEY", "test-only-openai")

    def block_network(*args, **kwargs):
        raise AssertionError("Unit tests must not open network connections")

    monkeypatch.setattr(socket.socket, "connect", block_network)
    monkeypatch.setattr(socket.socket, "connect_ex", block_network)

    from app.llm import factory

    monkeypatch.setattr(
        factory, "GeminiProvider",
        lambda api_key, model: TestProvider(api_key, model, "gemini"),
    )
    monkeypatch.setattr(
        factory, "OpenAIProvider",
        lambda api_key, model: TestProvider(api_key, model, "openai"),
    )
