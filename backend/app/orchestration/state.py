from datetime import datetime, timezone
from enum import Enum
from typing import Any
from uuid import uuid4

from pydantic import BaseModel, Field


class TaskStatus(str, Enum):
    """Lifecycle status of an orchestrated workflow."""

    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"


class AgentLogEntry(BaseModel):
    """Execution trace entry for a single agent step."""

    agent_name: str
    role: str
    status: str
    duration_ms: float
    input_preview: str
    output_preview: str
    metadata: dict[str, Any] = Field(default_factory=dict)
    timestamp: str = Field(default_factory=lambda: datetime.now(timezone.utc).isoformat())


class WorkflowState(BaseModel):
    """Shared state object passed and updated across all agents."""

    task_id: str = Field(default_factory=lambda: str(uuid4()))
    user_task: str
    status: TaskStatus = TaskStatus.PENDING
    plan_subtasks: list[str] = Field(default_factory=list)
    research_findings: str = ""
    analysis: str = ""
    draft_report: str = ""
    review_feedback: str = ""
    final_report: str = ""
    revisions: int = 0
    error: str = ""
    logs: list[AgentLogEntry] = Field(default_factory=list)
