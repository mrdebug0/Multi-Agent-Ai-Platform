from typing import Optional

from pydantic import BaseModel, Field

from app.agents.base_agent import AgentInput, AgentOutput, BaseAgent
from app.llm.base import BaseLLMClient
from app.tools.base_tool import ToolRegistry


class TaskPlan(BaseModel):
    """Structured execution plan created by the SupervisorAgent."""

    goal_summary: str = Field(description="Concise summary of the end goal.")
    subtasks: list[str] = Field(
        min_length=1,
        max_length=2,
        description="1 or 2 focused research subtasks to investigate.",
    )


class SupervisorAgent(BaseAgent):
    """Breaks a user request into focused subtasks for downstream agents."""

    def __init__(
        self,
        llm_client: Optional[BaseLLMClient] = None,
        tool_registry: Optional[ToolRegistry] = None,
    ) -> None:
        super().__init__(
            name="Supervisor",
            role="Orchestration Manager",
            instructions=(
                "You are the Supervisor Agent. Break down the user's request into 1 or 2 "
                "clear, non-overlapping research subtasks so specialists can solve it efficiently."
            ),
            llm_client=llm_client,
            tool_registry=tool_registry,
        )

    async def execute_async(self, input_data: AgentInput) -> AgentOutput:
        prompt = (
            f"User Task: {input_data.task}\n\n"
            "Create a concise goal summary and 2 focused research subtasks."
        )
        plan = await self.llm_client.generate_structured(
            prompt=prompt,
            response_model=TaskPlan,
            system_instruction=self.instructions,
            temperature=0.1,
        )
        formatted_subtasks = "\n".join(f"- {sub}" for sub in plan.subtasks)
        return AgentOutput(
            agent_name=self.name,
            role=self.role,
            content=f"Goal: {plan.goal_summary}\nSubtasks:\n{formatted_subtasks}",
            metadata=plan.model_dump(),
        )
