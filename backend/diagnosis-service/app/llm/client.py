"""Provider-independent interface for generating text."""

from abc import ABC, abstractmethod


class LlmClient(ABC):
    """Contract used by the diagnosis engine to request generated text."""

    @abstractmethod
    async def complete(self, prompt: str) -> str:
        """Accept prompt text and return generated text when awaited."""
        raise NotImplementedError
