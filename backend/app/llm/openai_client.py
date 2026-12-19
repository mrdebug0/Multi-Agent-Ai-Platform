import os
from typing import Optional, TypeVar

from openai import AsyncOpenAI
from pydantic import BaseModel

from app.llm.base import BaseLLMClient, LLMError, LLMResponse, retry_async

T = TypeVar("T", bound=BaseModel)


class OpenAILLMClient(BaseLLMClient):
    """OpenAI-compatible client (supports OpenAI, Groq, OpenRouter, or local servers)."""

    provider_name = "openai"

    def __init__(
        self,
        api_key: Optional[str] = None,
        model: str = "gpt-4o-mini",
        base_url: Optional[str] = None,
        max_retries: int = 2,
    ) -> None:
        resolved_key = api_key or os.getenv("OPENAI_API_KEY")
        if not resolved_key:
            raise LLMError("OPENAI_API_KEY is not set.")
        self.client = AsyncOpenAI(
            api_key=resolved_key,
            base_url=base_url or os.getenv("OPENAI_BASE_URL") or None,
        )
        self.model = model
        self.max_retries = max_retries

    async def generate(
        self,
        prompt: str,
        system_instruction: str = "",
        temperature: float = 0.3,
    ) -> LLMResponse:
        messages = self._build_messages(prompt, system_instruction)

        async def _call() -> LLMResponse:
            response = await self.client.chat.completions.create(
                model=self.model,
                messages=messages,
                temperature=temperature,
            )
            text = response.choices[0].message.content or ""
            return LLMResponse(text=text, model=self.model, provider=self.provider_name)

        return await retry_async(_call, max_retries=self.max_retries)

    async def generate_structured(
        self,
        prompt: str,
        response_model: type[T],
        system_instruction: str = "",
        temperature: float = 0.1,
    ) -> T:
        schema_prompt = (
            f"{prompt}\n\nRespond ONLY with valid JSON matching this JSON schema:\n"
            f"{response_model.model_json_schema()}"
        )
        messages = self._build_messages(schema_prompt, system_instruction)

        async def _call() -> T:
            response = await self.client.chat.completions.create(
                model=self.model,
                messages=messages,
                temperature=temperature,
                response_format={"type": "json_object"},
            )
            raw_json = response.choices[0].message.content or "{}"
            return response_model.model_validate_json(raw_json)

        return await retry_async(_call, max_retries=self.max_retries)

    @staticmethod
    def _build_messages(prompt: str, system_instruction: str) -> list[dict[str, str]]:
        messages: list[dict[str, str]] = []
        if system_instruction:
            messages.append({"role": "system", "content": system_instruction})
        messages.append({"role": "user", "content": prompt})
        return messages
