from pathlib import Path
from typing import Any

from app.tools.base_tool import BaseTool, ToolResult


class FileReaderTool(BaseTool):
    """Reads text files strictly inside an allowed workspace directory."""

    name = "file_reader"
    description = "Read UTF-8 text files within the permitted workspace folder."

    def __init__(self, base_dir: Path | str, max_chars: int = 8000) -> None:
        self.base_dir = Path(base_dir).resolve()
        self.max_chars = max_chars

    async def run(self, path: str = "", **_: Any) -> ToolResult:
        if not path.strip():
            return ToolResult(
                tool_name=self.name,
                success=False,
                output="",
                error="File path cannot be empty.",
            )

        target = (self.base_dir / path).resolve()
        if not target.is_relative_to(self.base_dir):
            return ToolResult(
                tool_name=self.name,
                success=False,
                output="",
                error="Access denied: path escapes permitted workspace directory.",
            )
        if not target.is_file():
            return ToolResult(
                tool_name=self.name,
                success=False,
                output="",
                error=f"File not found: {path}",
            )

        content = target.read_text(encoding="utf-8", errors="replace")[: self.max_chars]
        return ToolResult(tool_name=self.name, success=True, output=content)
