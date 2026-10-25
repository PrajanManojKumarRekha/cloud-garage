"""Google Generative AI (Gemini) LLM provider."""

import asyncio
import logging

import google.generativeai as genai
from google.api_core.exceptions import (
    DeadlineExceeded,
    InternalServerError,
    ServiceUnavailable,
    TooManyRequests,
    Unauthenticated,
)
from google.generativeai.types.generation_types import BlockedPromptException

from app.llm.client import LlmClient

logger = logging.getLogger(__name__)


class GeminiProvider(LlmClient):
    """Google Gemini generative AI client."""

    def __init__(self, api_key: str, model: str) -> None:
        """Initialize with API key and model ID."""
        genai.configure(api_key=api_key)
        self.model_id = model
        self.provider_name = "gemini"
        try:
            self.model = genai.GenerativeModel(model)
        except ValueError as e:
            raise ValueError(f"Invalid Gemini model: {self.model_id}") from e

    async def complete(self, prompt: str) -> str:
        """Send prompt to Gemini and return generated text."""
        try:
            response = await asyncio.to_thread(
                self.model.generate_content,
                prompt,
            )
            return response.text
        except BlockedPromptException as e:
            logger.info(f"Gemini safety filter blocked prompt: {e}")
            raise ValueError("LLM provider declined to respond due to content policy") from e
        except Unauthenticated as e:
            logger.error(f"Gemini authentication failed: {e}")
            raise ValueError("Invalid Gemini API key or credentials") from e
        except (TooManyRequests, ServiceUnavailable, InternalServerError, DeadlineExceeded) as e:
            logger.warning(f"Gemini temporary error (eligible for fallback): {type(e).__name__}: {e}")
            raise
        except Exception as e:
            logger.error(f"Gemini error: {type(e).__name__}: {e}")
            raise
