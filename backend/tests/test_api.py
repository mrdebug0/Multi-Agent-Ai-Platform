import asyncio
from pathlib import Path

import httpx
import pytest

from app.llm import MockLLMClient
from app.main import create_app
from app.memory import VectorMemory
from app.tools import CalculatorTool, MemorySearchTool, ToolRegistry


@pytest.mark.asyncio
async def test_api_end_to_end_task_and_memory_flow(tmp_path: Path) -> None:
    memory = VectorMemory(persist_dir=None, collection_name="api_test_mem", embedding_mode="local")
    tools = ToolRegistry()
    tools.register(CalculatorTool())
    tools.register(MemorySearchTool(memory=memory))

    app = create_app(
        database_url=f"sqlite:///{(tmp_path / 'api_test.db').as_posix()}",
        memory=memory,
        llm_client=MockLLMClient(),
        tool_registry=tools,
    )

    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://testserver") as client:
        # 1. Health check
        health = await client.get("/api/health")
        assert health.status_code == 200
        assert health.json()["status"] == "ok"

        # 2. Ingest and search RAG memory
        ingest = await client.post(
            "/api/memory/documents",
            json={
                "title": "Agent Design Rule",
                "content": "Always cap ReviewerAgent loops with max_revisions to prevent infinite runs.",
            },
        )
        assert ingest.status_code == 201
        assert ingest.json()["chunks_added"] == 1

        search = await client.get("/api/memory/search", params={"q": "max_revisions"})
        assert search.status_code == 200
        assert len(search.json()) >= 1

        # 3. Submit multi-agent task
        create_res = await client.post("/api/tasks", json={"task": "Compare Python orchestration and LangGraph"})
        assert create_res.status_code == 202
        task_id = create_res.json()["id"]

        # Wait for background asyncio task to finish
        for _ in range(40):
            detail = await client.get(f"/api/tasks/{task_id}")
            assert detail.status_code == 200
            if detail.json()["status"] in {"completed", "failed"}:
                break
            await asyncio.sleep(0.05)

        data = detail.json()
        assert data["status"] == "completed"
        assert "Executive Report" in data["final_report"]
        assert len(data["logs"]) >= 5

        # 4. List & delete history
        listing = await client.get("/api/tasks")
        assert listing.status_code == 200
        assert any(item["id"] == task_id for item in listing.json())

        deleted = await client.delete(f"/api/tasks/{task_id}")
        assert deleted.status_code == 204
        assert (await client.get(f"/api/tasks/{task_id}")).status_code == 404


@pytest.mark.asyncio
async def test_api_missing_provider_key_fails_cleanly(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    memory = VectorMemory(persist_dir=None, collection_name="api_fail_mem", embedding_mode="local")
    app = create_app(
        database_url=f"sqlite:///{(tmp_path / 'api_fail.db').as_posix()}",
        memory=memory,
    )

    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://testserver") as client:
        res = await client.post("/api/tasks", json={"task": "Test missing key", "provider": "gemini"})
        assert res.status_code == 202
        task_id = res.json()["id"]

        for _ in range(30):
            detail = await client.get(f"/api/tasks/{task_id}")
            if detail.json()["status"] in {"completed", "failed"}:
                break
            await asyncio.sleep(0.05)

        data = detail.json()
        assert data["status"] == "failed"
        assert "GEMINI_API_KEY" in data["error"]
