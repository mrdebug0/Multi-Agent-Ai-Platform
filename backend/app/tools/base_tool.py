import asyncio
from abc import ABC, abstractmethod
from typing import Any

from pydantic import BaseModel


class ToolResult(BaseModel):
    """Standardized output returned by any tool execution."""

    tool_name: str
    success: bool
    output: str
    error: str = ""


class BaseTool(ABC):
    """Abstract contract for every agent-accessible tool."""

    name: str
    description: str

    @abstractmethod
    async def run(self, **kwargs: Any) -> ToolResult:
        """Execute the tool with validated arguments."""
        raise NotImplementedError


class ToolRegistry:
    """Central registry that validates tool names and enforces safe execution."""

    def __init__(self) -> None:
        self._tools: dict[str, BaseTool] = {}

    def register(self, tool: BaseTool) -> None:
        self._tools[tool.name] = tool

    def get(self, name: str) -> BaseTool | None:
        return self._tools.get(name)

    def list_tools(self) -> list[dict[str, str]]:
        return [
            {"name": tool.name, "description": tool.description}
            for tool in self._tools.values()
        ]

    async def execute(self, name: str, **kwargs: Any) -> ToolResult:
        tool = self._tools.get(name)
        if tool is None:
            return ToolResult(
                tool_name=name,
                success=False,
                output="",
                error=f"Tool '{name}' is not registered or permitted.",
            )
        try:
            return await asyncio.wait_for(tool.run(**kwargs), timeout=15.0)
        except asyncio.TimeoutError:
            return ToolResult(
                tool_name=name,
                success=False,
                output="",
                error=f"Tool '{name}' timed out after 15s.",
            )
        except Exception as exc:  # noqa: BLE001
            return ToolResult(
                tool_name=name,
                success=False,
                output="",
                error=str(exc),
            )
