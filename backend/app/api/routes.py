import asyncio
from pathlib import Path
from typing import Optional
from uuid import uuid4

from fastapi import APIRouter, Depends, HTTPException, Query, Request, status
from sqlalchemy.orm import Session, sessionmaker

from app.database.repository import TaskRepository
from app.database.session import get_db_session
from app.llm import BaseLLMClient, create_llm_client
from app.memory import MemoryMatch, VectorMemory
from app.orchestration import Orchestrator, TaskStatus, WorkflowState
from app.schemas import (
    MemoryIngestRequest,
    MemoryIngestResponse,
    TaskCreateRequest,
    TaskResponse,
    TaskSummaryResponse,
)
from app.tools import CalculatorTool, FileReaderTool, MemorySearchTool, ToolRegistry, WebSearchTool

router = APIRouter(prefix="/api", tags=["AgentFlow"])


def _get_session(request: Request):
    session_factory: sessionmaker[Session] = request.app.state.session_factory
    yield from get_db_session(session_factory)


def _get_memory(request: Request) -> VectorMemory:
    return request.app.state.memory


def _build_tools(memory: VectorMemory) -> ToolRegistry:
    registry = ToolRegistry()
    registry.register(CalculatorTool())
    registry.register(FileReaderTool(base_dir=Path(__file__).resolve().parents[3]))
    registry.register(MemorySearchTool(memory=memory))
    registry.register(WebSearchTool())
    return registry


async def _execute_workflow_background(
    app_state: object,
    task_id: str,
    user_task: str,
    provider: Optional[str],
    api_key: Optional[str],
) -> None:
    session_factory: sessionmaker[Session] = app_state.session_factory  # type: ignore[attr-defined]
    memory: VectorMemory = app_state.memory  # type: ignore[attr-defined]
    injected_client: Optional[BaseLLMClient] = getattr(app_state, "llm_client", None)
    injected_tools: Optional[ToolRegistry] = getattr(app_state, "tool_registry", None)

    def persist_progress(state: WorkflowState) -> None:
        with session_factory() as db:
            TaskRepository(db).sync_state(state)

    try:
        client = injected_client or create_llm_client(provider=provider, api_key=api_key)
        tools = injected_tools or _build_tools(memory)
        orchestrator = Orchestrator(llm_client=client, tool_registry=tools)
        state = await orchestrator.run(user_task, task_id=task_id, on_update=persist_progress)
    except Exception as exc:  # noqa: BLE001
        failed_state = WorkflowState(
            task_id=task_id,
            user_task=user_task,
            status=TaskStatus.FAILED,
            error=str(exc),
        )
        persist_progress(failed_state)
        return

    if state.status == TaskStatus.COMPLETED and state.final_report.strip():
        await asyncio.to_thread(
            memory.add_document,
            title=user_task[:80],
            content=state.final_report,
            source="completed_report",
        )


@router.get("/health")
def health_check(request: Request) -> dict[str, object]:
    """Return service health, active LLM provider, and vector memory stats."""
    import os

    client: Optional[BaseLLMClient] = getattr(request.app.state, "llm_client", None)
    resolved = client or create_llm_client()
    provider = resolved.provider_name
    base_url = (os.getenv("OPENAI_BASE_URL") or "").lower()
    if provider == "openai" and "groq.com" in base_url:
        provider = "groq"
    elif provider == "openai" and "openrouter.ai" in base_url:
        provider = "openrouter"
    memory: VectorMemory = request.app.state.memory
    return {
        "status": "ok",
        "provider": provider,
        "model": getattr(resolved, "model", ""),
        "memory_chunks": memory.count(),
    }


@router.post("/tasks", response_model=TaskResponse, status_code=status.HTTP_202_ACCEPTED)
async def create_task(
    payload: TaskCreateRequest,
    request: Request,
    db: Session = Depends(_get_session),
) -> TaskResponse:
    """Submit a new task and start multi-agent orchestration in the background."""
    task_id = str(uuid4())
    record = TaskRepository(db).create_task(task_id=task_id, user_task=payload.task.strip())

    bg_task = asyncio.create_task(
        _execute_workflow_background(
            app_state=request.app.state,
            task_id=task_id,
            user_task=record.user_task,
            provider=payload.provider,
            api_key=payload.api_key,
        )
    )
    request.app.state.background_tasks.add(bg_task)
    bg_task.add_done_callback(request.app.state.background_tasks.discard)

    return TaskResponse.model_validate(record)


@router.get("/tasks", response_model=list[TaskSummaryResponse])
def list_tasks(
    limit: int = Query(default=50, ge=1, le=200),
    db: Session = Depends(_get_session),
) -> list[TaskSummaryResponse]:
    """List past and running tasks ordered newest-first."""
    records = TaskRepository(db).list_tasks(limit=limit)
    return [TaskSummaryResponse.model_validate(item) for item in records]


@router.get("/tasks/{task_id}", response_model=TaskResponse)
def get_task(task_id: str, db: Session = Depends(_get_session)) -> TaskResponse:
    """Retrieve live status, agent logs, and final report for a task."""
    record = TaskRepository(db).get_task(task_id)
    if record is None:
        raise HTTPException(status_code=404, detail=f"Task '{task_id}' not found.")
    return TaskResponse.model_validate(record)


@router.delete("/tasks/{task_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_task(task_id: str, db: Session = Depends(_get_session)) -> None:
    """Delete a task and its execution logs."""
    deleted = TaskRepository(db).delete_task(task_id)
    if not deleted:
        raise HTTPException(status_code=404, detail=f"Task '{task_id}' not found.")


@router.post("/memory/documents", response_model=MemoryIngestResponse, status_code=status.HTTP_201_CREATED)
def ingest_document(
    payload: MemoryIngestRequest,
    memory: VectorMemory = Depends(_get_memory),
) -> MemoryIngestResponse:
    """Chunk and store a document into ChromaDB for agent RAG retrieval."""
    added = memory.add_document(
        title=payload.title.strip(),
        content=payload.content.strip(),
        source=payload.source,
    )
    return MemoryIngestResponse(
        title=payload.title.strip(),
        chunks_added=added,
        total_chunks=memory.count(),
    )


@router.get("/memory/search", response_model=list[MemoryMatch])
def search_memory(
    q: str = Query(min_length=1, max_length=500),
    top_k: int = Query(default=4, ge=1, le=20),
    memory: VectorMemory = Depends(_get_memory),
) -> list[MemoryMatch]:
    """Query ChromaDB vector memory for semantically relevant chunks."""
    return memory.search(query=q, top_k=top_k)
