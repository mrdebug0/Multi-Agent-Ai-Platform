import asyncio
from abc import ABC, abstractmethod
from typing import Any, Optional

from pydantic import BaseModel, Field

from app.llm.base import BaseLLMClient
from app.llm.mock_client import MockLLMClient
from app.tools.base_tool import ToolRegistry


class AgentInput(BaseModel):
    """Input payload passed to any specialized agent."""

    task: str
    context: str = ""
    feedback: str = ""


class AgentOutput(BaseModel):
    """Validated output returned by any specialized agent."""

    agent_name: str
    role: str
    content: str
    status: str = "success"
    metadata: dict[str, Any] = Field(default_factory=dict)


class BaseAgent(ABC):
    """Shared contract for all specialized AI agents in AgentFlow AI."""

    def __init__(
        self,
        name: str,
        role: str,
        instructions: str,
        llm_client: Optional[BaseLLMClient] = None,
        tool_registry: Optional[ToolRegistry] = None,
    ) -> None:
        self.name = name
        self.role = role
        self.instructions = instructions
        self.llm_client: BaseLLMClient = llm_client or MockLLMClient()
        self.tool_registry: Optional[ToolRegistry] = tool_registry

    @abstractmethod
    async def execute_async(self, input_data: AgentInput) -> AgentOutput:
        """Execute the agent asynchronously (implemented by every subclass)."""
        raise NotImplementedError

    def execute(self, input_data: AgentInput) -> AgentOutput:
        """Synchronous convenience wrapper around execute_async."""
        try:
            asyncio.get_running_loop()
        except RuntimeError:
            return asyncio.run(self.execute_async(input_data))
        raise RuntimeError(
            "Cannot call synchronous execute() inside a running event loop; "
            "use 'await agent.execute_async(...)' instead."
        )
