import os
import re
from typing import Optional, TypeVar

from openai import AsyncOpenAI
from pydantic import BaseModel

from app.llm.base import BaseLLMClient, LLMError, LLMResponse, retry_async

T = TypeVar("T", bound=BaseModel)


def _strip_json_fences(raw: str) -> str:
    cleaned = raw.strip()
    if cleaned.startswith("```"):
        cleaned = re.sub(r"^```(?:json)?\s*", "", cleaned)
        cleaned = re.sub(r"\s*```$", "", cleaned)
    return cleaned.strip()


def _extract_json_object(raw: str) -> str:
    cleaned = _strip_json_fences(raw)
    if cleaned.startswith("{"):
        return cleaned
    match = re.search(r"\{.*\}", cleaned, re.DOTALL)
    return match.group(0) if match else cleaned


class OpenAILLMClient(BaseLLMClient):
    """OpenAI-compatible client (supports OpenAI, Groq, OpenRouter, or local Ollama)."""

    provider_name = "openai"

    def __init__(
        self,
        api_key: Optional[str] = None,
        model: str = "gpt-4o-mini",
        base_url: Optional[str] = None,
        max_retries: int = 3,
        max_tokens: int = 1200,
    ) -> None:
        resolved_key = (api_key or os.getenv("OPENAI_API_KEY") or "").strip()
        if not resolved_key:
            raise LLMError("OPENAI_API_KEY is not set.")
        self.client = AsyncOpenAI(
            api_key=resolved_key,
            base_url=base_url or os.getenv("OPENAI_BASE_URL") or None,
            timeout=35.0,
            max_retries=0,
        )
        self.model = model
        self.max_retries = max_retries
        self.max_tokens = max_tokens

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
                max_tokens=self.max_tokens,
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
        field_hints = ", ".join(
            f'"{name}": <{info.annotation.__name__ if hasattr(info.annotation, "__name__") else "value"}>'
            for name, info in response_model.model_fields.items()
        )
        schema_prompt = (
            f"{prompt}\n\n"
            f"Respond ONLY with a valid JSON object (NOT the schema definition) containing these fields: "
            f"{{{field_hints}}}.\n"
            f"Reference JSON schema:\n{response_model.model_json_schema()}"
        )
        messages = self._build_messages(schema_prompt, system_instruction)

        async def _call() -> T:
            try:
                response = await self.client.chat.completions.create(
                    model=self.model,
                    messages=messages,
                    temperature=temperature,
                    max_tokens=500,
                    response_format={"type": "json_object"},
                )
            except Exception as exc:  # noqa: BLE001
                if "response_format" not in str(exc).lower() and "400" not in str(exc):
                    raise
                response = await self.client.chat.completions.create(
                    model=self.model,
                    messages=messages,
                    temperature=temperature,
                    max_tokens=500,
                )
            raw_json = _extract_json_object(response.choices[0].message.content or "{}")
            return response_model.model_validate_json(raw_json)

        return await retry_async(_call, max_retries=self.max_retries)

    @staticmethod
    def _build_messages(prompt: str, system_instruction: str) -> list[dict[str, str]]:
        messages: list[dict[str, str]] = []
        if system_instruction:
            messages.append({"role": "system", "content": system_instruction})
        messages.append({"role": "user", "content": prompt})
        return messages
