from pathlib import Path

import pytest

from app.tools import CalculatorTool, FileReaderTool, ToolRegistry


@pytest.mark.asyncio
async def test_calculator_tool_valid_and_safe() -> None:
    registry = ToolRegistry()
    registry.register(CalculatorTool())

    ok = await registry.execute("calculator", expression="(10 + 5) * 2")
    assert ok.success is True
    assert ok.output == "30"

    unsafe = await registry.execute("calculator", expression="__import__('os').system('dir')")
    assert unsafe.success is False
    assert unsafe.error != ""


@pytest.mark.asyncio
async def test_file_reader_blocks_path_traversal(tmp_path: Path) -> None:
    safe_file = tmp_path / "notes.txt"
    safe_file.write_text("Hello AgentFlow", encoding="utf-8")

    registry = ToolRegistry()
    registry.register(FileReaderTool(base_dir=tmp_path))

    ok = await registry.execute("file_reader", path="notes.txt")
    assert ok.success is True
    assert ok.output == "Hello AgentFlow"

    blocked = await registry.execute("file_reader", path="../secret.txt")
    assert blocked.success is False
    assert "Access denied" in blocked.error


@pytest.mark.asyncio
async def test_unregistered_tool_is_rejected() -> None:
    registry = ToolRegistry()
    result = await registry.execute("shell_exec", cmd="whoami")
    assert result.success is False
    assert "not registered" in result.error
