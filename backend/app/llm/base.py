import asyncio
import re
from abc import ABC, abstractmethod
from typing import Any, Awaitable, Callable, Optional, TypeVar

from pydantic import BaseModel

T = TypeVar("T", bound=BaseModel)


class LLMError(Exception):
    """Raised when an LLM provider call fails after retries."""


class LLMResponse(BaseModel):
    """Standardized text response returned by any LLM provider."""

    text: str
    model: str
    provider: str
    metadata: dict[str, Any] = {}


async def retry_async(
    fn: Callable[[], Awaitable[Any]],
    max_retries: int = 2,
    base_delay: float = 0.5,
) -> Any:
    """Retry an async callable with exponential backoff on transient failures."""
    last_error: Optional[Exception] = None
    for attempt in range(max_retries + 1):
        try:
            return await fn()
        except Exception as exc:  # noqa: BLE001
            last_error = exc
            if attempt == max_retries:
                break
            delay = base_delay * (2**attempt)
            err_lower = str(exc).lower()
            if "429" in err_lower or "rate" in err_lower:
                retry_match = re.search(r"try again in\s+(\d+(?:\.\d+)?)s", err_lower)
                hint_delay = float(retry_match.group(1)) + 1.0 if retry_match else 5.0 * (attempt + 1)
                delay = max(delay, min(hint_delay, 25.0))
            await asyncio.sleep(delay)
    raise LLMError(f"LLM call failed after {max_retries + 1} attempts: {last_error}") from last_error


class BaseLLMClient(ABC):
    """Provider-independent interface for text and structured JSON generation."""

    provider_name: str = "base"

    @abstractmethod
    async def generate(
        self,
        prompt: str,
        system_instruction: str = "",
        temperature: float = 0.3,
    ) -> LLMResponse:
        """Generate a plain-text or Markdown response."""
        raise NotImplementedError

    @abstractmethod
    async def generate_structured(
        self,
        prompt: str,
        response_model: type[T],
        system_instruction: str = "",
        temperature: float = 0.1,
    ) -> T:
        """Generate a JSON response validated against a Pydantic model."""
        raise NotImplementedError
