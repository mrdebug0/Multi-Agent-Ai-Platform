# AgentFlow AI — Learning Notes & 3-Phase Summary

---

## Phase 1: Agent Core & Orchestration (Python Brain) — COMPLETE
**Summary:** Built the multi-agent engine in pure Python with a multi-provider LLM client, safe tools, and an async Supervisor/Reviewer orchestration loop.

### What Was Built
- **LLM Client (`backend/app/llm/`):**
  - `BaseLLMClient` + `retry_async` backoff in `base.py`
  - `GeminiLLMClient` (`google-genai` Interactions API + `gemini-4-hydrogen` + JSON schema structured output)
  - `OpenAILLMClient` (OpenAI-compatible `AsyncOpenAI`)
  - `MockLLMClient` (zero-key offline mode & tests)
  - `create_llm_client()` factory auto-detecting available env keys
- **Safe Tools (`backend/app/tools/`):**
  - `ToolRegistry` (validates tool names, enforces 15s timeout, catches exceptions safely)
  - `CalculatorTool` (AST-based safe math evaluation — no `eval()`)
  - `FileReaderTool` (path-traversal protection via `is_relative_to`)
  - `WebSearchTool` (DuckDuckGo via `ddgs`)
- **Agents (`backend/app/agents/`):**
  - `BaseAgent` (abstract async contract + sync wrapper), `SupervisorAgent` (`TaskPlan`), `ResearcherAgent`, `AnalystAgent`, `WriterAgent`, `ReviewerAgent` (`ReviewDecision`)
- **Orchestrator (`backend/app/orchestration/`):**
  - `WorkflowState` & `AgentLogEntry` in `state.py`
  - `Orchestrator.run()` in `executor.py`: `Supervisor` → parallel `Researcher`s (`asyncio.gather`) → `Analyst` → bounded `Writer ↔ Reviewer` loop (`max_revisions=2`)

---

## Phase 2: Backend API, Database & Memory (RAG)
**Summary:** Wrap the Python engine inside a FastAPI server that runs tasks in the background, saves history to a database, and adds ChromaDB vector memory.

---

## Phase 3: Frontend UI, Testing & Shipping
**Summary:** Build the dark-mode React dashboard with live pipeline status, report viewer + download, Docker setup, and final portfolio polish.
