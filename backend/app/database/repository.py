from datetime import datetime, timezone
from typing import Optional

from sqlalchemy import desc, select
from sqlalchemy.orm import Session, selectinload

from app.database.models import AgentLogRecord, TaskRecord
from app.orchestration.state import WorkflowState


class TaskRepository:
    """Data-access layer for persisting and querying multi-agent tasks."""

    def __init__(self, session: Session) -> None:
        self.session = session

    def create_task(self, task_id: str, user_task: str) -> TaskRecord:
        record = TaskRecord(id=task_id, user_task=user_task, status="pending")
        self.session.add(record)
        self.session.commit()
        self.session.refresh(record)
        return record

    def sync_state(self, state: WorkflowState) -> TaskRecord:
        """Persist the latest WorkflowState and append any new agent logs."""
        record = self.get_task(state.task_id)
        if record is None:
            record = TaskRecord(id=state.task_id, user_task=state.user_task)
            self.session.add(record)

        record.status = state.status.value
        record.plan_subtasks = list(state.plan_subtasks)
        record.research_findings = state.research_findings
        record.analysis = state.analysis
        record.draft_report = state.draft_report
        record.review_feedback = state.review_feedback
        record.final_report = state.final_report
        record.revisions = state.revisions
        record.error = state.error
        record.updated_at = datetime.now(timezone.utc)

        existing_count = len(record.logs)
        for entry in state.logs[existing_count:]:
            record.logs.append(
                AgentLogRecord(
                    agent_name=entry.agent_name,
                    role=entry.role,
                    status=entry.status,
                    duration_ms=entry.duration_ms,
                    input_preview=entry.input_preview,
                    output_preview=entry.output_preview,
                    metadata_json=entry.metadata,
                    timestamp=entry.timestamp,
                )
            )

        self.session.commit()
        self.session.refresh(record)
        return record

    def get_task(self, task_id: str) -> Optional[TaskRecord]:
        stmt = (
            select(TaskRecord)
            .options(selectinload(TaskRecord.logs))
            .where(TaskRecord.id == task_id)
        )
        return self.session.execute(stmt).scalar_one_or_none()

    def list_tasks(self, limit: int = 50) -> list[TaskRecord]:
        stmt = (
            select(TaskRecord)
            .options(selectinload(TaskRecord.logs))
            .order_by(desc(TaskRecord.created_at))
            .limit(limit)
        )
        return list(self.session.execute(stmt).scalars().all())

    def delete_task(self, task_id: str) -> bool:
        record = self.get_task(task_id)
        if record is None:
            return False
        self.session.delete(record)
        self.session.commit()
        return True
