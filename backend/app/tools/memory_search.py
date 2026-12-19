import asyncio
from typing import Any

from app.memory.vector_store import VectorMemory
from app.tools.base_tool import BaseTool, ToolResult


class MemorySearchTool(BaseTool):
    """Searches stored documents and past research in ChromaDB."""

    name = "memory_search"
    description = "Search long-term RAG memory for uploaded documents and past research."

    def __init__(self, memory: VectorMemory, top_k: int = 3) -> None:
        self.memory = memory
        self.top_k = top_k

    async def run(self, query: str = "", **_: Any) -> ToolResult:
        cleaned = query.strip()
        if not cleaned:
            return ToolResult(
                tool_name=self.name,
                success=False,
                output="",
                error="Memory search query cannot be empty.",
            )

        matches = await asyncio.to_thread(self.memory.search, cleaned, self.top_k)
        if not matches:
            return ToolResult(
                tool_name=self.name,
                success=True,
                output="No relevant prior knowledge found in memory.",
            )

        formatted = "\n".join(
            f"- [{match.title or 'Memory'} | {match.source}] {match.text}"
            for match in matches
        )
        return ToolResult(tool_name=self.name, success=True, output=formatted)
