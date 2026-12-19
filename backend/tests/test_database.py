from pathlib import Path

from app.database.repository import TaskRepository
from app.database.session import create_db_engine, create_session_factory, init_db
from app.orchestration import AgentLogEntry, TaskStatus, WorkflowState


def test_task_repository_lifecycle(tmp_path: Path) -> None:
    engine = create_db_engine(f"sqlite:///{(tmp_path / 'test.db').as_posix()}")
    init_db(engine)
    session_factory = create_session_factory(engine)

    with session_factory() as db:
        repo = TaskRepository(db)
        created = repo.create_task("task-1", "Compare FastAPI and Flask")
        assert created.status == "pending"

        state = WorkflowState(
            task_id="task-1",
            user_task="Compare FastAPI and Flask",
            status=TaskStatus.RUNNING,
            logs=[
                AgentLogEntry(
                    agent_name="Supervisor",
                    role="Manager",
                    status="success",
                    duration_ms=1.2,
                    input_preview="Compare FastAPI and Flask",
                    output_preview="Subtasks planned",
                )
            ],
        )
        repo.sync_state(state)

        state.status = TaskStatus.COMPLETED
        state.final_report = "# Report"
        state.logs.append(
            AgentLogEntry(
                agent_name="Writer",
                role="Writer",
                status="success",
                duration_ms=2.5,
                input_preview="Draft",
                output_preview="# Report",
            )
        )
        repo.sync_state(state)

        fetched = repo.get_task("task-1")
        assert fetched is not None
        assert fetched.status == "completed"
        assert fetched.final_report == "# Report"
        assert len(fetched.logs) == 2

        listed = repo.list_tasks()
        assert len(listed) == 1
        assert repo.delete_task("task-1") is True
        assert repo.get_task("task-1") is None
