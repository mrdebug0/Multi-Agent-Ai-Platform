import asyncio
import time
from typing import Awaitable, Callable, Optional

from app.agents import (
    AgentInput,
    AgentOutput,
    AnalystAgent,
    BaseAgent,
    ResearcherAgent,
    ReviewerAgent,
    SupervisorAgent,
    WriterAgent,
)
from app.llm import BaseLLMClient, create_llm_client
from app.orchestration.state import AgentLogEntry, TaskStatus, WorkflowState
from app.tools import ToolRegistry

StateCallback = Callable[[WorkflowState], Awaitable[None] | None]


class Orchestrator:
    """Coordinates Supervisor, parallel Researchers, Analyst, Writer, and Reviewer."""

    def __init__(
        self,
        llm_client: Optional[BaseLLMClient] = None,
        tool_registry: Optional[ToolRegistry] = None,
        max_revisions: int = 2,
        supervisor: Optional[BaseAgent] = None,
        researcher: Optional[BaseAgent] = None,
        analyst: Optional[BaseAgent] = None,
        writer: Optional[BaseAgent] = None,
        reviewer: Optional[BaseAgent] = None,
    ) -> None:
        client = llm_client or create_llm_client()
        self.max_revisions = max_revisions
        self.supervisor = supervisor or SupervisorAgent(llm_client=client, tool_registry=tool_registry)
        self.researcher = researcher or ResearcherAgent(llm_client=client, tool_registry=tool_registry)
        self.analyst = analyst or AnalystAgent(llm_client=client, tool_registry=tool_registry)
        self.writer = writer or WriterAgent(llm_client=client, tool_registry=tool_registry)
        self.reviewer = reviewer or ReviewerAgent(llm_client=client, tool_registry=tool_registry)

    async def run(
        self,
        user_task: str,
        on_update: Optional[StateCallback] = None,
        task_id: Optional[str] = None,
    ) -> WorkflowState:
        """Execute the full multi-agent pipeline and return the final WorkflowState."""
        state = WorkflowState(
            user_task=user_task,
            status=TaskStatus.RUNNING,
            **({"task_id": task_id} if task_id else {}),
        )
        await self._notify(on_update, state)

        try:
            # 1. Supervisor plans subtasks
            plan_output = await self._run_agent(
                self.supervisor,
                AgentInput(task=user_task),
                state,
                on_update,
            )
            subtasks = plan_output.metadata.get("subtasks") or [user_task]
            state.plan_subtasks = [str(item) for item in subtasks]

            # 2. Parallel Research across subtasks
            research_results = await asyncio.gather(
                *[
                    self._run_agent_safe(
                        self.researcher,
                        AgentInput(task=f"{user_task} — Focus: {subtask}"),
                        state,
                        on_update,
                    )
                    for subtask in state.plan_subtasks
                ]
            )
            successful_research = [
                res.content for res in research_results if res is not None and res.status == "success"
            ]
            if not successful_research:
                raise RuntimeError("All research subtasks failed; cannot continue pipeline.")

            state.research_findings = "\n\n".join(successful_research)[:3000]

            # 3. Analyst evaluates combined research
            analysis_output = await self._run_agent(
                self.analyst,
                AgentInput(task=user_task, context=state.research_findings),
                state,
                on_update,
            )
            state.analysis = analysis_output.content[:2000]

            # 4. Writer <-> Reviewer bounded quality loop
            combined_context = (
                f"## Research\n{state.research_findings[:1800]}\n\n"
                f"## Analysis\n{state.analysis[:1800]}"
            )
            feedback = ""

            for attempt in range(self.max_revisions + 1):
                draft_output = await self._run_agent(
                    self.writer,
                    AgentInput(task=user_task, context=combined_context, feedback=feedback),
                    state,
                    on_update,
                )
                state.draft_report = draft_output.content

                review_output = await self._run_agent(
                    self.reviewer,
                    AgentInput(task=user_task, context=state.draft_report),
                    state,
                    on_update,
                )
                approved = bool(review_output.metadata.get("approved", True))
                feedback = str(review_output.metadata.get("feedback", ""))
                state.review_feedback = review_output.content

                if approved or attempt == self.max_revisions:
                    break
                state.revisions += 1

            state.final_report = state.draft_report
            state.status = TaskStatus.COMPLETED
        except Exception as exc:  # noqa: BLE001
            state.status = TaskStatus.FAILED
            state.error = str(exc)

        await self._notify(on_update, state)
        return state

    async def _run_agent(
        self,
        agent: BaseAgent,
        payload: AgentInput,
        state: WorkflowState,
        on_update: Optional[StateCallback],
    ) -> AgentOutput:
        started = time.perf_counter()
        output = await agent.execute_async(payload)
        elapsed_ms = round((time.perf_counter() - started) * 1000, 2)
        state.logs.append(
            AgentLogEntry(
                agent_name=output.agent_name,
                role=output.role,
                status=output.status,
                duration_ms=elapsed_ms,
                input_preview=payload.task[:140],
                output_preview=output.content[:200],
                metadata=output.metadata,
            )
        )
        await self._notify(on_update, state)
        return output

    async def _run_agent_safe(
        self,
        agent: BaseAgent,
        payload: AgentInput,
        state: WorkflowState,
        on_update: Optional[StateCallback],
    ) -> Optional[AgentOutput]:
        started = time.perf_counter()
        try:
            return await self._run_agent(agent, payload, state, on_update)
        except Exception as exc:  # noqa: BLE001
            elapsed_ms = round((time.perf_counter() - started) * 1000, 2)
            state.logs.append(
                AgentLogEntry(
                    agent_name=agent.name,
                    role=agent.role,
                    status="error",
                    duration_ms=elapsed_ms,
                    input_preview=payload.task[:140],
                    output_preview=str(exc)[:200],
                )
            )
            await self._notify(on_update, state)
            return None

    @staticmethod
    async def _notify(callback: Optional[StateCallback], state: WorkflowState) -> None:
        if callback is None:
            return
        result = callback(state)
        if asyncio.iscoroutine(result):
            await result
