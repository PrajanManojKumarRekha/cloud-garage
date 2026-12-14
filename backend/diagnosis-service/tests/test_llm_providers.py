"""Tests for fallback coordinator and provider error handling."""

import asyncio
import pytest

from app.llm.client import LlmClient
from app.llm.fallback import FallbackLlmClient, LlmServiceUnavailable


class MockProvider(LlmClient):
    """Test provider that simulates various scenarios."""

    def __init__(self, name: str, behavior: str = "success", response: str = "test response"):
        """Initialize mock provider with behavior.

        Args:
            name: Provider name (e.g., "gemini", "openai").
            behavior: "success", "timeout", "connection_error", "rate_limit", "bad_request",
                      "unauthorized", "safety_refusal", "model_not_found", or "server_error".
            response: Response text if successful.
        """
        self.provider_name = name
        self.behavior = behavior
        self.response = response
        self.call_count = 0

    async def complete(self, prompt: str) -> str:
        """Simulate provider behavior."""
        self.call_count += 1

        if self.behavior == "success":
            return self.response
        elif self.behavior == "timeout":
            await asyncio.sleep(35)  # Longer than 30s timeout
            return self.response
        elif self.behavior == "connection_error":
            raise ConnectionError("Connection refused (eligible for fallback)")
        elif self.behavior == "rate_limit":
            raise Exception("HTTP 429: Too Many Requests (eligible for fallback)")
        elif self.behavior == "server_error":
            raise Exception("HTTP 500: Internal Server Error (eligible for fallback)")
        elif self.behavior == "bad_request":
            raise ValueError("HTTP 400: Bad Request (no fallback)")
        elif self.behavior == "unauthorized":
            raise ValueError("HTTP 401: Unauthorized (no fallback)")
        elif self.behavior == "safety_refusal":
            raise ValueError("Safety filter blocked prompt (no fallback)")
        elif self.behavior == "model_not_found":
            raise ValueError("HTTP 404: Model not found (no fallback)")
        else:
            raise RuntimeError(f"Unknown behavior: {self.behavior}")


@pytest.mark.asyncio
async def test_primary_success():
    """Primary provider succeeds on first try."""
    primary = MockProvider("gemini", "success", "Gemini response")
    secondary = MockProvider("openai", "success", "OpenAI response")
    fallback = FallbackLlmClient(primary, secondary)

    response = await fallback.complete("test prompt")

    assert response == "Gemini response"
    assert primary.call_count == 1
    assert secondary.call_count == 0
    assert fallback.last_provider_used == "gemini"


@pytest.mark.asyncio
async def test_fallback_on_timeout():
    """Primary times out; secondary succeeds."""
    primary = MockProvider("gemini", "timeout")
    secondary = MockProvider("openai", "success", "OpenAI response")
    fallback = FallbackLlmClient(primary, secondary, timeout_per_provider=1)

    response = await fallback.complete("test prompt")

    assert response == "OpenAI response"
    assert primary.call_count == 1
    assert secondary.call_count == 1
    assert fallback.last_provider_used == "openai"


@pytest.mark.asyncio
async def test_fallback_on_connection_error():
    """Primary connection fails; secondary succeeds."""
    primary = MockProvider("gemini", "connection_error")
    secondary = MockProvider("openai", "success", "OpenAI response")
    fallback = FallbackLlmClient(primary, secondary)

    response = await fallback.complete("test prompt")

    assert response == "OpenAI response"
    assert fallback.last_provider_used == "openai"


@pytest.mark.asyncio
async def test_fallback_on_rate_limit():
    """Primary rate limited; secondary succeeds."""
    primary = MockProvider("gemini", "rate_limit")
    secondary = MockProvider("openai", "success", "OpenAI response")
    fallback = FallbackLlmClient(primary, secondary)

    response = await fallback.complete("test prompt")

    assert response == "OpenAI response"
    assert fallback.last_provider_used == "openai"


@pytest.mark.asyncio
async def test_fallback_on_server_error():
    """Primary server error; secondary succeeds."""
    primary = MockProvider("gemini", "server_error")
    secondary = MockProvider("openai", "success", "OpenAI response")
    fallback = FallbackLlmClient(primary, secondary)

    response = await fallback.complete("test prompt")

    assert response == "OpenAI response"
    assert fallback.last_provider_used == "openai"


@pytest.mark.asyncio
async def test_no_fallback_on_bad_request():
    """Bad request from primary: no fallback, error propagates."""
    primary = MockProvider("gemini", "bad_request")
    secondary = MockProvider("openai", "success", "OpenAI response")
    fallback = FallbackLlmClient(primary, secondary)

    with pytest.raises(ValueError, match="Bad Request"):
        await fallback.complete("test prompt")

    assert primary.call_count == 1
    assert secondary.call_count == 0  # Never tried secondary


@pytest.mark.asyncio
async def test_no_fallback_on_unauthorized():
    """Invalid credentials: no fallback, error propagates."""
    primary = MockProvider("gemini", "unauthorized")
    secondary = MockProvider("openai", "success", "OpenAI response")
    fallback = FallbackLlmClient(primary, secondary)

    with pytest.raises(ValueError, match="Unauthorized"):
        await fallback.complete("test prompt")

    assert secondary.call_count == 0


@pytest.mark.asyncio
async def test_no_fallback_on_safety_refusal():
    """Safety refusal: no fallback, error propagates."""
    primary = MockProvider("gemini", "safety_refusal")
    secondary = MockProvider("openai", "success", "OpenAI response")
    fallback = FallbackLlmClient(primary, secondary)

    with pytest.raises(ValueError, match="Safety filter"):
        await fallback.complete("test prompt")

    assert secondary.call_count == 0


@pytest.mark.asyncio
async def test_no_fallback_on_model_not_found():
    """Model not found: no fallback, error propagates."""
    primary = MockProvider("gemini", "model_not_found")
    secondary = MockProvider("openai", "success", "OpenAI response")
    fallback = FallbackLlmClient(primary, secondary)

    with pytest.raises(ValueError, match="Model not found"):
        await fallback.complete("test prompt")

    assert secondary.call_count == 0


@pytest.mark.asyncio
async def test_both_providers_fail():
    """Both providers fail: service unavailable error."""
    primary = MockProvider("gemini", "timeout")
    secondary = MockProvider("openai", "timeout")
    fallback = FallbackLlmClient(primary, secondary, timeout_per_provider=1)

    with pytest.raises(LlmServiceUnavailable, match="unavailable"):
        await fallback.complete("test prompt")

    assert primary.call_count == 1
    assert secondary.call_count == 1


@pytest.mark.asyncio
async def test_overall_deadline_exceeded():
    """Overall deadline exceeded before fallback attempt."""
    primary = MockProvider("gemini", "timeout")
    secondary = MockProvider("openai", "success", "OpenAI response")
    fallback = FallbackLlmClient(
        primary, secondary, timeout_per_provider=5, timeout_overall=1
    )

    with pytest.raises(LlmServiceUnavailable, match="unavailable"):
        await fallback.complete("test prompt")


@pytest.mark.asyncio
async def test_secondary_fails_after_primary_times_out():
    """Primary times out, secondary fails with non-fallback error."""
    primary = MockProvider("gemini", "timeout")
    secondary = MockProvider("openai", "bad_request")
    fallback = FallbackLlmClient(primary, secondary, timeout_per_provider=1)

    with pytest.raises(ValueError, match="Bad Request"):
        await fallback.complete("test prompt")


@pytest.mark.asyncio
async def test_provider_attribution():
    """Provider attribution is recorded."""
    primary = MockProvider("gemini", "success", "Primary response")
    secondary = MockProvider("openai", "success", "Secondary response")
    fallback = FallbackLlmClient(primary, secondary)

    # First call: primary succeeds
    await fallback.complete("test 1")
    assert fallback.last_provider_used == "gemini"

    # Second call: primary fails, secondary succeeds
    primary.behavior = "connection_error"
    await fallback.complete("test 2")
    assert fallback.last_provider_used == "openai"



@pytest.mark.asyncio
async def test_openai_request_uses_the_configured_provider_budget(monkeypatch):
    from unittest.mock import MagicMock
    from app.llm.providers import openai

    client = MagicMock()
    client.chat.completions.create.return_value = MagicMock(
        choices=[MagicMock(message=MagicMock(content="valid response"))],
    )
    monkeypatch.setattr(openai, "OpenAI", lambda api_key: client)
    provider = openai.OpenAIProvider("test-only-openai", "test-model", request_timeout=47)

    assert await provider.complete("test prompt") == "valid response"
    assert client.chat.completions.create.call_args.kwargs["timeout"] == 47


@pytest.mark.asyncio
async def test_openai_call_does_not_block_other_requests():
    """A slow OpenAI call runs in a thread, so the service keeps answering other requests."""
    import time
    from unittest.mock import MagicMock

    from app.llm.providers.openai import OpenAIProvider

    provider = OpenAIProvider(api_key="test-only-openai", model="test-model")

    def slow_create(**_kwargs):
        time.sleep(0.3)
        return MagicMock(choices=[MagicMock(message=MagicMock(content="OpenAI response"))])

    provider.client = MagicMock()
    provider.client.chat.completions.create.side_effect = slow_create

    ticks = 0

    async def ticker():
        nonlocal ticks
        while True:
            await asyncio.sleep(0.01)
            ticks += 1

    other_work = asyncio.create_task(ticker())
    response = await provider.complete("test prompt")
    other_work.cancel()

    assert response == "OpenAI response"
    assert ticks >= 5

