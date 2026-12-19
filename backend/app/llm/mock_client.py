import json
import re
from typing import Any, TypeVar

from pydantic import BaseModel

from app.llm.base import BaseLLMClient, LLMResponse

T = TypeVar("T", bound=BaseModel)


class MockLLMClient(BaseLLMClient):
    """Question-aware offline LLM client for local demos and tests without API keys."""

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
            text = self._mock_research(prompt)
        elif "analy" in role_hint:
            text = self._mock_analysis(prompt)
        elif "writ" in role_hint:
            text = self._mock_writer(prompt)
        else:
            text = f"Mock response for: {self._extract_topic(prompt)}"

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
        topic = self._extract_topic(prompt)

        if {"subtasks", "goal_summary"}.issubset(fields):
            payload = {
                "goal_summary": f"Investigate '{topic}', analyze key findings, and write a structured report.",
                "subtasks": [
                    f"Core concepts and current landscape for: {topic}",
                    f"Key comparisons, trade-offs, and practical takeaways for: {topic}",
                ],
            }
        elif {"approved", "score", "feedback"}.issubset(fields):
            has_substance = len(prompt.strip()) > 40
            payload = {
                "approved": has_substance,
                "score": 8 if has_substance else 4,
                "feedback": (
                    f"Report addresses '{topic[:60]}' clearly with structured sections."
                    if has_substance
                    else "Draft is too short; expand with concrete findings and structure."
                ),
            }
        else:
            payload = self._build_fallback_payload(response_model)

        return response_model.model_validate_json(json.dumps(payload))

    def _mock_research(self, prompt: str) -> str:
        topic = self._extract_topic(prompt)
        web_section = self._extract_block(prompt, "Web Search Results:", "Summarize the most relevant")
        rag_section = self._extract_block(prompt, "Memory / RAG Context:", "Web Search Results:")

        lines = [f"### Research Findings for: {topic}"]
        if web_section:
            lines.append("**Live Web Search Snippets:**")
            lines.append(web_section)
        if rag_section and "No relevant prior knowledge" not in rag_section:
            lines.append("**Retrieved Memory (RAG):**")
            lines.append(rag_section)
        if not web_section:
            lines.append(
                f"- Collected baseline overview and key dimensions related to **{topic}**.\n"
                "- *Offline Mock Mode note: Add a Gemini or OpenAI API key for deep LLM synthesis.*"
            )
        return "\n\n".join(lines)

    def _mock_analysis(self, prompt: str) -> str:
        topic = self._extract_topic(prompt)
        findings = self._extract_block(prompt, "Research Findings:", "Analyze these findings.")
        bullets = [
            line.strip()
            for line in findings.splitlines()
            if line.strip().startswith("-")
        ][:6]

        summary_points = "\n".join(bullets) if bullets else f"- Evaluated primary aspects of **{topic}**."
        return (
            f"### Analytical Insights for: {topic}\n"
            f"- **Primary Focus:** {topic}\n"
            f"- **Synthesized Evidence ({len(bullets)} point(s) extracted):**\n"
            f"{summary_points}\n"
            "- **Recommendation:** Validate key trade-offs against your target scale, cost, and latency goals."
        )

    def _mock_writer(self, prompt: str) -> str:
        topic = self._extract_topic(prompt)
        source_block = self._extract_block(
            prompt,
            "Source Research & Analysis:",
            "Write the complete",
        )
        # Strip optional reviewer feedback suffix if present
        source_clean = source_block.split("Reviewer Feedback to Address:")[0].strip()

        return (
            f"# Executive Report: {topic}\n\n"
            "> **Demo / Offline Mock Mode:** This report was assembled without a live LLM API key. "
            "Add `GEMINI_API_KEY` or `OPENAI_API_KEY` (in `backend/.env` or the UI key field) for full AI generation.\n\n"
            "## Task Overview\n"
            f"This report addresses: **{topic}**.\n\n"
            "## Findings & Analysis\n"
            f"{source_clean or 'No research context provided.'}\n\n"
            "## Summary Checklist\n"
            "| Stage | Status | Notes |\n"
            "| :--- | :--- | :--- |\n"
            "| Supervisor | Completed | Split task into focused subtasks |\n"
            "| Researcher | Completed | Checked RAG memory & web search |\n"
            "| Analyst | Completed | Extracted key points from findings |\n"
            "| Writer & Reviewer | Completed | Formatted and validated structure |"
        )

    @staticmethod
    def _extract_topic(prompt: str) -> str:
        patterns = [
            r"Research Task:\s*(.+)",
            r"Report Topic:\s*(.+)",
            r"Original Task:\s*(.+)",
            r"User Task:\s*(.+)",
            r"Task:\s*(.+)",
        ]
        for pattern in patterns:
            match = re.search(pattern, prompt)
            if match:
                return match.group(1).strip()
        first_line = prompt.strip().splitlines()[0] if prompt.strip() else "General Task"
        return first_line[:120]

    @staticmethod
    def _extract_block(prompt: str, start_marker: str, end_marker: str) -> str:
        if start_marker not in prompt:
            return ""
        after_start = prompt.split(start_marker, 1)[1]
        if end_marker in after_start:
            after_start = after_start.split(end_marker, 1)[0]
        return after_start.strip()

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
