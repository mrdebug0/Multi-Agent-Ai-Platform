import asyncio
from typing import Any

from ddgs import DDGS

from app.tools.base_tool import BaseTool, ToolResult


class WebSearchTool(BaseTool):
    """Searches the web via DuckDuckGo and returns concise text snippets."""

    name = "web_search"
    description = "Search the web for recent facts, documentation, and comparisons."

    def __init__(self, max_results: int = 4) -> None:
        self.max_results = max_results

    async def run(self, query: str = "", **_: Any) -> ToolResult:
        cleaned = query.strip()
        if not cleaned:
            return ToolResult(
                tool_name=self.name,
                success=False,
                output="",
                error="Search query cannot be empty.",
            )

        results = await asyncio.to_thread(self._search_sync, cleaned)
        if not results:
            return ToolResult(
                tool_name=self.name,
                success=True,
                output="No web results found for this query.",
            )

        lines = [
            f"- **{item.get('title', 'Untitled')}** ({item.get('href', '')})\n  {item.get('body', '')}"
            for item in results
        ]
        return ToolResult(tool_name=self.name, success=True, output="\n".join(lines))

    def _search_sync(self, query: str) -> list[dict[str, Any]]:
        with DDGS() as ddgs:
            return list(ddgs.text(query, max_results=self.max_results))
