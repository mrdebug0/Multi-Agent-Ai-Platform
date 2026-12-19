from datetime import datetime
from typing import Any, Optional

from pydantic import BaseModel, ConfigDict, Field


class TaskCreateRequest(BaseModel):
    """Request body for submitting a new multi-agent task."""

    task: str = Field(min_length=3, max_length=4000, description="Task prompt for the agent team.")
    provider: Optional[str] = Field(
        default=None,
        description="Optional LLM provider override: 'gemini', 'openai', or 'mock'.",
    )
    api_key: Optional[str] = Field(
        default=None,
        description="Optional per-request API key (used in memory only, never persisted).",
    )


class AgentLogResponse(BaseModel):
    """Serialized agent execution log returned by the API."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    agent_name: str
    role: str
    status: str
    duration_ms: float
    input_preview: str
    output_preview: str
    metadata_json: dict[str, Any] = Field(default_factory=dict)
    timestamp: str


class TaskResponse(BaseModel):
    """Full task details, live logs, and final report."""

    model_config = ConfigDict(from_attributes=True)

    id: str
    user_task: str
    status: str
    plan_subtasks: list[str] = Field(default_factory=list)
    research_findings: str = ""
    analysis: str = ""
    draft_report: str = ""
    review_feedback: str = ""
    final_report: str = ""
    revisions: int = 0
    error: str = ""
    created_at: datetime
    updated_at: datetime
    logs: list[AgentLogResponse] = Field(default_factory=list)


class TaskSummaryResponse(BaseModel):
    """Compact task item for the sidebar history list."""

    model_config = ConfigDict(from_attributes=True)

    id: str
    user_task: str
    status: str
    revisions: int
    created_at: datetime
    updated_at: datetime


class MemoryIngestRequest(BaseModel):
    """Request body for storing a knowledge document in ChromaDB."""

    title: str = Field(min_length=1, max_length=200)
    content: str = Field(min_length=10, max_length=100000)
    source: str = "user"


class MemoryIngestResponse(BaseModel):
    """Result returned after chunking and storing a document."""

    title: str
    chunks_added: int
    total_chunks: int
