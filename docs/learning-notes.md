# AgentFlow AI — Learning Notes & 3-Phase Summary

---

## Phase 1: Agent Core & Orchestration (Python Brain) — COMPLETE
- **LLM Client (`backend/app/llm/`):** `BaseLLMClient`, `GeminiLLMClient`, `OpenAILLMClient`, `MockLLMClient`, `retry_async`, `create_llm_client`.
- **Safe Tools (`backend/app/tools/`):** `ToolRegistry`, `CalculatorTool` (AST), `FileReaderTool` (sandboxed), `WebSearchTool` (`ddgs`), `MemorySearchTool` (RAG).
- **Agents & Orchestrator (`backend/app/agents/`, `backend/app/orchestration/`):** `BaseAgent`, `SupervisorAgent`, `ResearcherAgent`, `AnalystAgent`, `WriterAgent`, `ReviewerAgent`, `WorkflowState`, `Orchestrator`.

---

## Phase 2: Backend API, Database & Memory (RAG) — COMPLETE
- **Database (`backend/app/database/`):** `TaskRecord`, `AgentLogRecord`, `TaskRepository.sync_state()`.
- **ChromaDB RAG (`backend/app/memory/`):** `chunk_text()`, `VectorMemory`, `MemorySearchTool`.
- **FastAPI (`backend/app/api/routes.py`, `backend/app/main.py`):** Background workflow execution + `/api/tasks` + `/api/memory/*` + `/api/health`.

---

## Phase 3: Frontend UI, Testing & Shipping — COMPLETE
**Summary:** Built the accessible dark-mode React dashboard, Docker configuration, and complete documentation.

### What Was Built
- **React Dashboard (`frontend/src/App.jsx`, `index.css`, `api.js`):**
  - Left task history sidebar with delete and one-click task reload.
  - Task composer with provider override (`Auto`, `Gemini`, `OpenAI`, `Mock`) and example prompts.
  - Live 5-stage pipeline stepper (`Supervisor` → `Researcher` → `Analyst` → `Writer` → `Reviewer`) polling background progress every 800 ms.
  - Accessible output tabs (`Final Report` with `react-markdown` + Copy/Download `.md`, `Agent Logs` with timing & tools, `Plan & Analysis`).
  - Native `<dialog>` for ChromaDB RAG document upload and semantic search testing.
- **Deployment (`backend/Dockerfile`, `frontend/Dockerfile`, `frontend/nginx.conf`, `docker-compose.yml`):**
  - Production multi-stage frontend build served by Nginx with `/api/` reverse proxy to FastAPI.
