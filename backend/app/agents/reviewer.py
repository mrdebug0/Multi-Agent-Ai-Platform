from typing import Optional

from pydantic import BaseModel, Field

from app.agents.base_agent import AgentInput, AgentOutput, BaseAgent
from app.llm.base import BaseLLMClient
from app.tools.base_tool import ToolRegistry


class ReviewDecision(BaseModel):
    """Structured quality decision produced by ReviewerAgent."""

    approved: bool = Field(description="True if the report is ready to deliver.")
    score: int = Field(ge=0, le=10, description="Quality score from 0 to 10.")
    feedback: str = Field(description="Actionable review comments.")


class ReviewerAgent(BaseAgent):
    """Evaluates report quality, accuracy, and completeness."""

    def __init__(
        self,
        llm_client: Optional[BaseLLMClient] = None,
        tool_registry: Optional[ToolRegistry] = None,
    ) -> None:
        super().__init__(
            name="Reviewer",
            role="Quality Assurance Reviewer",
            instructions=(
                "You are a Quality Assurance Reviewer. Approve the report (approved=true) if it "
                "accurately answers the user's task with clear structure and helpful comparisons. "
                "Only set approved=false if key facts or sections are clearly missing."
            ),
            llm_client=llm_client,
            tool_registry=tool_registry,
        )

    async def execute_async(self, input_data: AgentInput) -> AgentOutput:
        if not input_data.context.strip():
            return AgentOutput(
                agent_name=self.name,
                role=self.role,
                content="Review verdict: NEEDS_REVISION\n- Feedback: Draft context is empty.",
                metadata={"approved": False, "score": 0, "feedback": "Draft context is empty."},
            )

        prompt = (
            f"Original Task: {input_data.task}\n\n"
            f"Report Draft:\n{input_data.context}\n\n"
            "Evaluate this draft and return your structured review decision."
        )
        decision = await self.llm_client.generate_structured(
            prompt=prompt,
            response_model=ReviewDecision,
            system_instruction=self.instructions,
            temperature=0.1,
        )
        verdict = "APPROVED" if decision.approved else "NEEDS_REVISION"
        content = (
            f"Review verdict: {verdict} (Score: {decision.score}/10)\n"
            f"- Feedback: {decision.feedback}"
        )
        return AgentOutput(
            agent_name=self.name,
            role=self.role,
            content=content,
            metadata=decision.model_dump(),
        )
