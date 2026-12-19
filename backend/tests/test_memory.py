import pytest

from app.memory import VectorMemory, chunk_text
from app.tools import MemorySearchTool, ToolRegistry


def test_chunk_text_splits_with_overlap() -> None:
    text = " ".join(f"word{i}" for i in range(120))
    chunks = chunk_text(text, chunk_size=120, overlap=20)
    assert len(chunks) > 2
    assert all(len(chunk) <= 120 for chunk in chunks)


@pytest.mark.asyncio
async def test_vector_memory_and_search_tool() -> None:
    memory = VectorMemory(persist_dir=None, collection_name="test_mem", embedding_mode="local")
    added = memory.add_document(
        title="FastAPI Notes",
        content="FastAPI uses Pydantic for request validation and async endpoints for high concurrency.",
        source="notes",
    )
    memory.add_document(
        title="Cooking Notes",
        content="Boil pasta in salted water for eight minutes before draining.",
        source="notes",
    )

    assert added == 1
    assert memory.count() == 2

    matches = memory.search("Pydantic validation FastAPI", top_k=1)
    assert len(matches) == 1
    assert matches[0].title == "FastAPI Notes"

    registry = ToolRegistry()
    registry.register(MemorySearchTool(memory=memory))
    tool_res = await registry.execute("memory_search", query="FastAPI async validation")
    assert tool_res.success is True
    assert "FastAPI Notes" in tool_res.output
