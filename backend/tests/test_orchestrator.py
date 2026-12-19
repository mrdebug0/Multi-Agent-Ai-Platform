import pytest

from app.agents import AgentInput, AgentOutput, BaseAgent, ResearcherAgent, ReviewerAgent
from app.llm import MockLLMClient
from app.orchestration import Orchestrator, TaskStatus
from app.tools import CalculatorTool, ToolRegistry


class RejectOnceReviewer(BaseAgent):
    """Test helper: rejects the first draft, then approves the revision."""

    def __init__(self) -> None:
        super().__init__(name="Reviewer", role="QA", instructions="Test reviewer")
        self.calls = 0

    async def execute_async(self, input_data: AgentInput) -> AgentOutput:
        self.calls += 1
        approved = self.calls >= 2
        return AgentOutput(
            agent_name=self.name,
            role=self.role,
            content="APPROVED" if approved else "NEEDS_REVISION",
            metadata={"approved": approved, "score": 9 if approved else 4, "feedback": "Add table"},
        )


class FailingResearcher(BaseAgent):
    """Test helper: simulates a crashing researcher agent."""

    def __init__(self) -> None:
        super().__init__(name="Researcher", role="Researcher", instructions="Fail")

    async def execute_async(self, input_data: AgentInput) -> AgentOutput:
        raise RuntimeError("Simulated API outage")


@pytest.mark.asyncio
async def test_orchestrator_runs_full_pipeline_and_logs_steps() -> None:
    tools = ToolRegistry()
    tools.register(CalculatorTool())
    orchestrator = Orchestrator(llm_client=MockLLMClient(), tool_registry=tools)

    updates: list[TaskStatus] = []

    def track(state) -> None:
        updates.append(state.status)

    state = await orchestrator.run("Compare multi-agent frameworks", on_update=track)

    assert state.status == TaskStatus.COMPLETED
    assert len(state.plan_subtasks) == 2
    assert "Executive Report" in state.final_report
    assert state.revisions == 0
    assert len(state.logs) == 6  # Supervisor + 2 Researchers + Analyst + Writer + Reviewer
    assert updates[0] == TaskStatus.RUNNING
    assert updates[-1] == TaskStatus.COMPLETED


@pytest.mark.asyncio
async def test_orchestrator_triggers_writer_revision_when_rejected() -> None:
    orchestrator = Orchestrator(
        llm_client=MockLLMClient(),
        max_revisions=2,
        reviewer=RejectOnceReviewer(),
    )

    state = await orchestrator.run("Write a detailed comparison")

    assert state.status == TaskStatus.COMPLETED
    assert state.revisions == 1


@pytest.mark.asyncio
async def test_orchestrator_handles_total_research_failure_gracefully() -> None:
    orchestrator = Orchestrator(
        llm_client=MockLLMClient(),
        researcher=FailingResearcher(),
    )

    state = await orchestrator.run("Test failure handling")

    assert state.status == TaskStatus.FAILED
    assert "research subtasks failed" in state.error.lower()
    assert any(entry.status == "error" for entry in state.logs)


@pytest.mark.asyncio
async def test_researcher_uses_registered_web_search_tool() -> None:
    class FakeSearchTool:
        name = "web_search"
        description = "fake"

        async def run(self, query: str = "", **_):
            from app.tools import ToolResult

            return ToolResult(tool_name="web_search", success=True, output=f"Result for {query}")

    registry = ToolRegistry()
    registry.register(FakeSearchTool())  # type: ignore[arg-type]

    researcher = ResearcherAgent(llm_client=MockLLMClient(), tool_registry=registry)
    result = await researcher.execute_async(AgentInput(task="AI Trends 2026"))

    assert "web_search" in result.metadata["tools_used"]
