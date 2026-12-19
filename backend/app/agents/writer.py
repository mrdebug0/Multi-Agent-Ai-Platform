from typing import Optional

from app.agents.base_agent import AgentInput, AgentOutput, BaseAgent
from app.llm.base import BaseLLMClient
from app.tools.base_tool import ToolRegistry


class WriterAgent(BaseAgent):
    """Transforms research and analysis into a polished Markdown report."""

    def __init__(
        self,
        llm_client: Optional[BaseLLMClient] = None,
        tool_registry: Optional[ToolRegistry] = None,
    ) -> None:
        super().__init__(
            name="Writer",
            role="Technical Writer",
            instructions=(
                "You are a Technical Writer. Produce a complete, concise Markdown report "
                "(350-550 words) with clear headings, bullet points, and a comparison table where helpful."
            ),
            llm_client=llm_client,
            tool_registry=tool_registry,
        )

    async def execute_async(self, input_data: AgentInput) -> AgentOutput:
        revision_note = (
            f"\n\nReviewer Feedback to Address:\n{input_data.feedback}"
            if input_data.feedback.strip()
            else ""
        )
        prompt = (
            f"Report Topic: {input_data.task}\n\n"
            f"Source Research & Analysis:\n{input_data.context or 'No analysis provided.'}"
            f"{revision_note}\n\n"
            "Write the complete, well-structured Markdown report."
        )
        response = await self.llm_client.generate(
            prompt=prompt,
            system_instruction=self.instructions,
            temperature=0.5,
        )
        return AgentOutput(
            agent_name=self.name,
            role=self.role,
            content=response.text,
            metadata={"provider": response.provider, "model": response.model},
        )
