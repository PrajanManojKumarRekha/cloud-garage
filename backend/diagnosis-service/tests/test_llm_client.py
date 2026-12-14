"""Tests for the shared async LLM contract and its fixed-response mock."""

import pytest

from app.llm.client import LlmClient
from app.llm.mock import MockLlmClient


def test_interface_cannot_be_created_without_an_implementation():
    with pytest.raises(TypeError):
        LlmClient()


@pytest.mark.asyncio
async def test_mock_returns_the_configured_text_through_the_interface():
    client: LlmClient = MockLlmClient(response='{"recommendations": []}')

    result = await client.complete("Suggest improvements")

    assert result == '{"recommendations": []}'


@pytest.mark.asyncio
async def test_mock_reuses_its_response_for_different_prompts():
    client = MockLlmClient(response="simulated response")

    assert await client.complete("First prompt") == "simulated response"
    assert await client.complete("Different prompt") == "simulated response"


@pytest.mark.asyncio
@pytest.mark.parametrize("response", ["", "malformed output"])
async def test_mock_preserves_text_without_validating_it(response):
    client = MockLlmClient(response=response)

    assert await client.complete("") == response
