import pytest
from pydantic import BaseModel

from app.llm import LLMError, LLMResponse, MockLLMClient, create_llm_client
from app.llm.base import retry_async


class SampleSchema(BaseModel):
    topic: str
    score: int


@pytest.mark.asyncio
async def test_mock_llm_client_generate_and_structured() -> None:
    client = MockLLMClient()
    text_res = await client.generate("Explain agents", system_instruction="You are a researcher.")
    assert isinstance(text_res, LLMResponse)
    assert "Research" in text_res.text

    struct_res = await client.generate_structured("Review this draft", response_model=SampleSchema)
    assert isinstance(struct_res, SampleSchema)
    assert struct_res.topic == "mock_topic"


def test_factory_defaults_to_mock_without_keys(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("LLM_PROVIDER", raising=False)
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)

    client = create_llm_client()
    assert isinstance(client, MockLLMClient)


def test_factory_rejects_unknown_provider() -> None:
    with pytest.raises(LLMError):
        create_llm_client(provider="unknown_provider")


@pytest.mark.asyncio
async def test_retry_async_recovers_after_transient_failure() -> None:
    attempts = {"count": 0}

    async def flaky_call() -> str:
        attempts["count"] += 1
        if attempts["count"] < 2:
            raise RuntimeError("temporary glitch")
        return "ok"

    result = await retry_async(flaky_call, max_retries=2, base_delay=0.01)
    assert result == "ok"
    assert attempts["count"] == 2


@pytest.mark.asyncio
async def test_mock_llm_client_varies_output_by_question() -> None:
    client = MockLLMClient()
    res_a = await client.generate("Report Topic: Quantum Computing", system_instruction="You are a writer.")
    res_b = await client.generate("Report Topic: FastAPI Caching", system_instruction="You are a writer.")

    assert "Quantum Computing" in res_a.text
    assert "FastAPI Caching" in res_b.text
    assert res_a.text != res_b.text
