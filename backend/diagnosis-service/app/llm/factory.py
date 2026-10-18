"""Create the LLM client selected by validated service settings."""

from app.config import Settings
from app.llm.client import LlmClient
from app.llm.mock import MockLlmClient


def create_llm_client(settings: Settings) -> LlmClient:
    """Select a mock or reject a provider that has not been implemented yet."""
    if settings.llm_provider == "mock":
        return MockLlmClient(response=settings.llm_mock_response)

    raise NotImplementedError(
        "OpenAI LLM provider is not implemented; real providers belong to a later "
        "ticket. Set DIAGNOSIS_LLM_PROVIDER=mock for SCRUM-89."
    )
