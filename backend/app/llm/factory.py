import os
from typing import Optional

from app.llm.base import BaseLLMClient, LLMError
from app.llm.gemini_client import GeminiLLMClient
from app.llm.mock_client import MockLLMClient
from app.llm.openai_client import OpenAILLMClient


def create_llm_client(provider: Optional[str] = None, model: Optional[str] = None) -> BaseLLMClient:
    """Create an LLM client from explicit choice or available environment keys.

    Priority when `provider` is omitted:
    1. `LLM_PROVIDER` env var (`gemini`, `openai`, or `mock`)
    2. `GEMINI_API_KEY` if present
    3. `OPENAI_API_KEY` if present
    4. Fallback to `MockLLMClient` so local demos and tests work without keys
    """
    chosen = (provider or os.getenv("LLM_PROVIDER") or "").strip().lower()

    if not chosen:
        if os.getenv("GEMINI_API_KEY"):
            chosen = "gemini"
        elif os.getenv("OPENAI_API_KEY"):
            chosen = "openai"
        else:
            chosen = "mock"

    if chosen == "gemini":
        return GeminiLLMClient(model=model or os.getenv("GEMINI_MODEL", "gemini-4-hydrogen"))
    if chosen == "openai":
        return OpenAILLMClient(model=model or os.getenv("OPENAI_MODEL", "gpt-4o-mini"))
    if chosen == "mock":
        return MockLLMClient(model=model or "mock-agentflow-1")

    raise LLMError(f"Unsupported LLM provider: '{chosen}'. Use 'gemini', 'openai', or 'mock'.")
