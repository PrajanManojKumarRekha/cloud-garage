"""OpenAI GPT LLM provider."""

import asyncio
import logging

from openai import (
    APIConnectionError,
    APIStatusError,
    APITimeoutError,
    AuthenticationError,
    OpenAI,
)

from app.llm.client import LlmClient

logger = logging.getLogger(__name__)


class OpenAIProvider(LlmClient):
    """OpenAI GPT generative AI client."""

    def __init__(self, api_key: str, model: str, request_timeout: float = 60.0) -> None:
        """Initialize with API key and model ID."""
        self.client = OpenAI(api_key=api_key)
        self.model_id = model
        self.provider_name = "openai"
        self.request_timeout = request_timeout

    async def complete(self, prompt: str) -> str:
        """Send prompt to OpenAI and return generated text."""
        try:
            # The OpenAI client is synchronous; a thread keeps the service answering other requests.
            response = await asyncio.to_thread(
                self.client.chat.completions.create,
                model=self.model_id,
                messages=[{"role": "user", "content": prompt}],
                timeout=self.request_timeout,
            )
            return response.choices[0].message.content or ""
        except AuthenticationError as e:
            logger.error(f"OpenAI authentication failed: {e}")
            raise ValueError("Invalid OpenAI API key or credentials") from e
        except APIStatusError as e:
            if e.status_code == 429:
                logger.warning(f"OpenAI rate limited (eligible for fallback): {e}")
                raise e
            elif e.status_code in (500, 502, 503, 504):
                logger.warning(f"OpenAI server error (eligible for fallback): {e.status_code}: {e}")
                raise e
            elif e.status_code == 400:
                logger.error(f"OpenAI bad request: {e}")
                raise ValueError("Invalid request to OpenAI") from e
            elif e.status_code == 404:
                logger.error(f"OpenAI model not found: {self.model_id}")
                raise ValueError(f"Model not found: {self.model_id}") from e
            else:
                logger.error(f"OpenAI API error {e.status_code}: {e}")
                raise
        except APIConnectionError as e:
            logger.warning(f"OpenAI connection error (eligible for fallback): {e}")
            raise
        except APITimeoutError as e:
            logger.warning(f"OpenAI timeout (eligible for fallback): {e}")
            raise
        except Exception as e:
            logger.error(f"OpenAI error: {type(e).__name__}: {e}")
            raise
