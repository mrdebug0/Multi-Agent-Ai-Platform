from typing import Optional

from app.agents.base_agent import AgentInput, AgentOutput, BaseAgent
from app.llm.base import BaseLLMClient
from app.tools.base_tool import ToolRegistry


class AnalystAgent(BaseAgent):
    """Evaluates research findings, compares trade-offs, and extracts insights."""

    def __init__(
        self,
        llm_client: Optional[BaseLLMClient] = None,
        tool_registry: Optional[ToolRegistry] = None,
    ) -> None:
        super().__init__(
            name="Analyst",
            role="Data & Strategy Analyst",
            instructions=(
                "You are a Data & Strategy Analyst. Critically evaluate the research, "
                "compare strengths and trade-offs, and highlight the most important insights."
            ),
            llm_client=llm_client,
            tool_registry=tool_registry,
        )

    async def execute_async(self, input_data: AgentInput) -> AgentOutput:
        prompt = (
            f"Task: {input_data.task}\n\n"
            f"Research Findings:\n{input_data.context or 'No prior research provided.'}\n\n"
            "Analyze these findings. Identify key patterns, pros/cons, and actionable takeaways."
        )
        response = await self.llm_client.generate(
            prompt=prompt,
            system_instruction=self.instructions,
            temperature=0.2,
        )
        return AgentOutput(
            agent_name=self.name,
            role=self.role,
            content=response.text,
            metadata={"provider": response.provider, "model": response.model},
        )
