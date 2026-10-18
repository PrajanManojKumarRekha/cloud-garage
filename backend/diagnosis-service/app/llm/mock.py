"""Fixed-response LLM client for local development and tests."""

from app.llm.client import LlmClient


class MockLlmClient(LlmClient):
    """Return supplied text unchanged, without inspecting prompts or using a network."""

    def __init__(self, response: str) -> None:
        self._response = response

    async def complete(self, prompt: str) -> str:
        """Return the configured response for every prompt."""
        return self._response
