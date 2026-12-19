import pytest

from app.agents.analyst import AnalystAgent
from app.agents.base_agent import AgentInput, AgentOutput, BaseAgent
from app.agents.researcher import ResearcherAgent
from app.agents.reviewer import ReviewerAgent
from app.agents.writer import WriterAgent


def test_base_agent_cannot_be_instantiated_directly() -> None:
    with pytest.raises(TypeError):
        BaseAgent(name="Test", role="Test Role", instructions="Test")  # type: ignore[abstract]


def test_all_agents_return_valid_output() -> None:
    agents = [ResearcherAgent(), AnalystAgent(), WriterAgent(), ReviewerAgent()]
    sample_input = AgentInput(task="Compare AI agent frameworks", context="Sample draft content")

    for agent in agents:
        result = agent.execute(sample_input)
        assert isinstance(result, AgentOutput)
        assert result.agent_name == agent.name
        assert result.role == agent.role
        assert result.status == "success"
        assert result.content.strip() != ""


def test_reviewer_flags_empty_context() -> None:
    reviewer = ReviewerAgent()
    result = reviewer.execute(AgentInput(task="Empty draft test", context=""))
    assert "NEEDS_REVISION" in result.content


def test_simulated_pipeline_passes_context_forward() -> None:
    task = "Latest AI developments"
    research = ResearcherAgent().execute(AgentInput(task=task))
    analysis = AnalystAgent().execute(AgentInput(task=task, context=research.content))
    draft = WriterAgent().execute(AgentInput(task=task, context=analysis.content))
    review = ReviewerAgent().execute(AgentInput(task=task, context=draft.content))

    assert "APPROVED" in review.content
