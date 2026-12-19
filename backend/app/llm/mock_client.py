import json
from typing import Any, TypeVar

from pydantic import BaseModel

from app.llm.base import BaseLLMClient, LLMResponse

T = TypeVar("T", bound=BaseModel)


class MockLLMClient(BaseLLMClient):
    """Deterministic offline LLM client for local testing and zero-key demos."""

    provider_name = "mock"

    def __init__(self, model: str = "mock-agentflow-1") -> None:
        self.model = model
        self.call_history: list[dict[str, str]] = []

    async def generate(
        self,
        prompt: str,
        system_instruction: str = "",
        temperature: float = 0.3,
    ) -> LLMResponse:
        self.call_history.append({"prompt": prompt, "system_instruction": system_instruction})
        role_hint = system_instruction.lower()

        if "research" in role_hint:
            text = (
                "### Key Research Findings\n"
                "- Multi-agent systems split complex goals into specialized roles (planning, research, analysis, writing, review).\n"
                "- Explicit Pydantic schemas prevent malformed handoffs between agents.\n"
                "- Tool calling lets agents fetch real external data rather than hallucinating."
            )
        elif "analy" in role_hint:
            text = (
                "### Analytical Comparison & Insights\n"
                "- **Custom Python Orchestration:** High transparency, zero magic, ideal for learning state and retries.\n"
                "- **Framework Orchestration (e.g., LangGraph):** Faster graph/checkpointing once core concepts are understood.\n"
                "- **Key Takeaway:** Always bound reviewer revision loops with `max_revisions` to avoid infinite cycles."
            )
        elif "writ" in role_hint:
            text = (
                "# Executive Report\n\n"
                "## Overview\n"
                "Multi-agent orchestration coordinates specialized LLM roles through shared state and validation.\n\n"
                "## Key Findings & Comparison\n"
                "| Approach | Transparency | Control | Best For |\n"
                "| :--- | :--- | :--- | :--- |\n"
                "| Custom Python | High | Full | Learning & custom pipelines |\n"
                "| LangGraph | Medium | Graph-based | Stateful production graphs |\n\n"
                "## Conclusion\n"
                "Combining strict Pydantic contracts, safe tools, and a Reviewer feedback loop produces reliable reports."
            )
        else:
            text = f"Mock response for prompt: {prompt[:160]}"

        return LLMResponse(text=text, model=self.model, provider=self.provider_name)

    async def generate_structured(
        self,
        prompt: str,
        response_model: type[T],
        system_instruction: str = "",
        temperature: float = 0.1,
    ) -> T:
        self.call_history.append({"prompt": prompt, "system_instruction": system_instruction})
        fields = set(response_model.model_fields.keys())

        if {"subtasks", "goal_summary"}.issubset(fields):
            payload = {
                "goal_summary": "Research the topic, analyze findings, draft a report, and review quality.",
                "subtasks": [
                    "Gather core facts and recent developments",
                    "Compare strengths, trade-offs, and key insights",
                ],
            }
        elif {"approved", "score", "feedback"}.issubset(fields):
            has_substance = len(prompt.strip()) > 40
            payload = {
                "approved": has_substance,
                "score": 9 if has_substance else 4,
                "feedback": (
                    "Report is well-structured, clear, and covers key comparisons."
                    if has_substance
                    else "Draft is too short; expand with concrete findings and structure."
                ),
            }
        else:
            payload = self._build_fallback_payload(response_model)

        return response_model.model_validate_json(json.dumps(payload))

    @staticmethod
    def _build_fallback_payload(response_model: type[T]) -> dict[str, Any]:
        payload: dict[str, Any] = {}
        for name, info in response_model.model_fields.items():
            annotation = info.annotation
            if annotation is bool:
                payload[name] = True
            elif annotation is int:
                payload[name] = 1
            elif annotation is float:
                payload[name] = 1.0
            elif getattr(annotation, "__origin__", None) is list:
                payload[name] = [f"mock_{name}"]
            else:
                payload[name] = f"mock_{name}"
        return payload
