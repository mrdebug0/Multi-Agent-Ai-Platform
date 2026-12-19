import asyncio
import os
from typing import Optional, TypeVar

from google import genai
from pydantic import BaseModel

from app.llm.base import BaseLLMClient, LLMError, LLMResponse, retry_async

T = TypeVar("T", bound=BaseModel)


class GeminiLLMClient(BaseLLMClient):
    """Google Gemini client powered by the official google-genai Interactions API."""

    provider_name = "gemini"

    def __init__(
        self,
        api_key: Optional[str] = None,
        model: str = "gemini-4-hydrogen",
        max_retries: int = 2,
    ) -> None:
        resolved_key = api_key or os.getenv("GEMINI_API_KEY")
        if not resolved_key:
            raise LLMError("GEMINI_API_KEY is not set.")
        self.client = genai.Client(api_key=resolved_key)
        self.model = model
        self.max_retries = max_retries

    async def generate(
        self,
        prompt: str,
        system_instruction: str = "",
        temperature: float = 0.3,
    ) -> LLMResponse:
        async def _call() -> LLMResponse:
            interaction = await asyncio.to_thread(
                self.client.interactions.create,
                model=self.model,
                input=prompt,
                system_instruction=system_instruction or None,
                generation_config={"temperature": temperature},
            )
            text = interaction.output_text or ""
            return LLMResponse(
                text=text,
                model=self.model,
                provider=self.provider_name,
                metadata={"interaction_id": getattr(interaction, "id", None)},
            )

        return await retry_async(_call, max_retries=self.max_retries)

    async def generate_structured(
        self,
        prompt: str,
        response_model: type[T],
        system_instruction: str = "",
        temperature: float = 0.1,
    ) -> T:
        async def _call() -> T:
            interaction = await asyncio.to_thread(
                self.client.interactions.create,
                model=self.model,
                input=prompt,
                system_instruction=system_instruction or None,
                generation_config={"temperature": temperature},
                response_format={
                    "type": "text",
                    "mime_type": "application/json",
                    "schema": response_model.model_json_schema(),
                },
            )
            raw_json = interaction.output_text or "{}"
            return response_model.model_validate_json(raw_json)

        return await retry_async(_call, max_retries=self.max_retries)
