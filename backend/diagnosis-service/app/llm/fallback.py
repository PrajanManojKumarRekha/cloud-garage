"""Fallback coordinator: try Gemini, then OpenAI, with timeout management."""

import asyncio
import logging
import time
from typing import Optional

from app.llm.client import LlmClient

logger = logging.getLogger(__name__)


class LlmServiceUnavailable(Exception):
    """Raised when all LLM providers are unavailable."""

    pass


class FallbackLlmClient(LlmClient):
    """Coordinate fallback: try primary (Gemini), then secondary (OpenAI)."""

    def __init__(
        self,
        primary: LlmClient,
        secondary: LlmClient,
        timeout_per_provider: int = 30,
        timeout_overall: int = 60,
    ) -> None:
        """Initialize with primary and secondary providers.

        Args:
            primary: First provider to try (Gemini).
            secondary: Fallback provider if primary fails on eligible errors.
            timeout_per_provider: Seconds per provider attempt (default 30).
            timeout_overall: Seconds for entire fallback sequence (default 60).
        """
        self.primary = primary
        self.secondary = secondary
        self.timeout_per_provider = timeout_per_provider
        self.timeout_overall = timeout_overall
        self.last_provider_used: Optional[str] = None

    async def complete(self, prompt: str) -> str:
        """Try primary provider, fall back to secondary on eligible errors."""
        start_time = time.time()

        # Try primary provider
        try:
            logger.info(f"Attempting {self.primary.provider_name}")
            response = await asyncio.wait_for(
                self.primary.complete(prompt),
                timeout=self.timeout_per_provider,
            )
            self.last_provider_used = self.primary.provider_name
            logger.info(f"{self.primary.provider_name} succeeded")
            return response
        except asyncio.TimeoutError:
            logger.warning(f"{self.primary.provider_name} timeout (eligible for fallback)")
        except ValueError as e:
            # Non-fallback error: invalid request, bad credentials, unsupported model, safety refusal
            logger.error(f"{self.primary.provider_name} non-fallback error: {e}")
            raise
        except Exception as e:
            # Fallback-eligible error: connection, 429, 500/502/503/504
            logger.warning(f"{self.primary.provider_name} fallback-eligible error: {type(e).__name__}")

        # Check overall deadline before trying secondary
        elapsed = time.time() - start_time
        remaining = self.timeout_overall - elapsed
        if remaining <= 0:
            logger.error("Overall timeout exceeded before fallback attempt")
            raise LlmServiceUnavailable(
                "LLM service unavailable. Both primary (Gemini) and secondary (OpenAI) "
                "providers are currently unavailable."
            )

        # Try secondary provider
        try:
            logger.info(f"Primary failed, attempting {self.secondary.provider_name}")
            response = await asyncio.wait_for(
                self.secondary.complete(prompt),
                timeout=min(self.timeout_per_provider, remaining),
            )
            self.last_provider_used = self.secondary.provider_name
            logger.info(f"{self.secondary.provider_name} succeeded after {self.primary.provider_name} failed")
            return response
        except asyncio.TimeoutError:
            logger.error(f"{self.secondary.provider_name} timeout (all providers exhausted)")
            raise LlmServiceUnavailable(
                "LLM service unavailable. Both primary (Gemini) and secondary (OpenAI) "
                "providers are currently unavailable."
            )
        except ValueError as e:
            # Non-fallback error from secondary: propagate as-is
            logger.error(f"{self.secondary.provider_name} non-fallback error: {e}")
            raise
        except Exception as e:
            # Fallback-eligible error from secondary
            logger.error(f"{self.secondary.provider_name} failed (all providers exhausted): {type(e).__name__}: {e}")
            raise LlmServiceUnavailable(
                "LLM service unavailable. Both primary (Gemini) and secondary (OpenAI) "
                "providers are currently unavailable."
            )
