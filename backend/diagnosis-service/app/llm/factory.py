"""Create the LLM client selected by validated service settings."""

from app.config import Settings
from app.llm.client import LlmClient
from app.llm.fallback import FallbackLlmClient
from app.llm.providers.gemini import GeminiProvider
from app.llm.providers.openai import OpenAIProvider


def create_llm_client(settings: Settings) -> LlmClient:
    """Create fallback coordinator with Gemini (primary) and OpenAI (secondary)."""
    primary = GeminiProvider(api_key=settings.gemini_api_key, model=settings.gemini_model)
    secondary = OpenAIProvider(
        api_key=settings.openai_api_key, model=settings.openai_model,
        request_timeout=settings.llm_timeout_per_provider,
    )
    return FallbackLlmClient(
        primary=primary,
        secondary=secondary,
        timeout_per_provider=settings.llm_timeout_per_provider,
        timeout_overall=settings.llm_timeout_overall,
    )
