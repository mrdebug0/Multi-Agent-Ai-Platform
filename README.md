# AgentFlow AI — Multi-Agent AI Orchestration Platform

A Python-based multi-agent platform that coordinates specialized AI agents to research, analyze, write, and review task outputs. The workflow uses shared state, parallel execution, tool integration, and bounded reviewer feedback.

<p>
  <a href="https://github.com/mrdebug0/Multi-Agent-Ai-Platform">Source Code</a> ·
  <a href="https://github.com/mrdebug0">GitHub Profile</a> ·
  <a href="https://www.linkedin.com/in/prashant-menaria-43a7b4320/">LinkedIn</a>
</p>

---

A production-structured **Multi-Agent AI Orchestration Platform** built step-by-step in Python, FastAPI, SQLAlchemy, ChromaDB, and React. Instead of relying on one prompt to do everything, AgentFlow AI coordinates five specialized agents through shared state, safe tool execution, and a bounded quality-review loop.

---

## Architecture

```mermaid
flowchart TD
    U["User Task (React UI / CLI)"] --> S["Supervisor Agent (Plans Subtasks)"]
    S --> R["Parallel Researcher Agents (Web Search + ChromaDB RAG)"]
    R --> A["Analyst Agent (Evaluates & Compares)"]
    A --> W["Writer Agent (Drafts Markdown Report)"]
    W --> REV{"Reviewer Agent (Quality Check)"}
    REV -->|"Needs Revision (up to max_revisions)"| W
    REV -->|"Approved"| OUT["Final Report + SQLAlchemy History + RAG Index"]
```

### Completed Phases
- [x] **Phase 1 — AI Engine:** Multi-provider LLM abstraction (`Gemini`, `OpenAI-compatible`, `Mock`), safe AST/sandboxed tools (`web_search`, `calculator`, `file_reader`, `memory_search`), 5 specialized agents, and async `Orchestrator` (`asyncio.gather` + bounded `Reviewer` loop).
- [x] **Phase 2 — API & Memory:** FastAPI REST API (`POST /api/tasks`, `GET /api/tasks`, `GET /api/tasks/{id}`, `DELETE /api/tasks/{id}`, `POST /api/memory/documents`, `GET /api/memory/search`, `GET /api/health`), background task execution, SQLAlchemy persistence (SQLite default / PostgreSQL via `DATABASE_URL`), and ChromaDB RAG memory.
- [x] **Phase 3 — UI & Ship:** Dark-mode React + Vite dashboard with live pipeline stepper, agent execution logs, Markdown report viewer + `.md` download, RAG knowledge modal, and Docker Compose setup.

---

## Project Structure

```text
.
├── backend/
│   ├── app/
│   │   ├── agents/          # BaseAgent, Supervisor, Researcher, Analyst, Writer, Reviewer
│   │   ├── api/             # FastAPI REST endpoints & background orchestration runner
│   │   ├── database/        # SQLAlchemy engine, ORM models, TaskRepository
│   │   ├── llm/             # BaseLLMClient, Gemini, OpenAI, Mock, retry & factory
│   │   ├── memory/          # Text chunker & ChromaDB VectorMemory
│   │   ├── orchestration/   # WorkflowState, AgentLogEntry, Orchestrator
│   │   ├── schemas/         # Pydantic API schemas
│   │   ├── tools/           # ToolRegistry, WebSearch, Calculator, FileReader, MemorySearch
│   │   └── main.py          # FastAPI entrypoint
│   ├── tests/               # Automated pytest suite
│   ├── Dockerfile
│   ├── requirements.txt
│   └── run_cli.py           # Terminal workflow runner
├── frontend/
│   ├── src/
│   │   ├── App.jsx          # React dashboard (Pipeline, Report Viewer, Logs, RAG Dialog)
│   │   ├── api.js           # REST API client
│   │   └── index.css        # Accessible dark-mode theme
│   ├── Dockerfile
│   ├── nginx.conf
│   └── package.json
├── docs/
│   ├── architecture.md
│   └── learning-notes.md
├── docker-compose.yml
└── README.md
```

---

## Running Locally

### 1. Environment Configuration (Optional)
Without any API key, the backend automatically uses `MockLLMClient` so you can test the entire platform offline. To use a live model, copy `backend/.env.example` to `backend/.env` and add `GEMINI_API_KEY` or `OPENAI_API_KEY`.

### 2. Start Backend (FastAPI)
```powershell
cd backend
..\.venv\Scripts\python.exe -m uvicorn app.main:app --reload --port 8000
```
Open API docs at `http://localhost:8000/docs`.

### 3. Start Frontend (React + Vite)
```powershell
cd frontend
npm run dev
```
Open the dashboard at `http://localhost:5173`.

### 4. Run Automated Tests
```powershell
cd backend
..\.venv\Scripts\python.exe -m pytest -v
```

### 5. Run with Docker Compose
```powershell
docker compose up --build
```
Access the UI at `http://localhost:5173` and the API at `http://localhost:8000/docs`.


---

## Author

**Prashant Menaria** · B.Tech Computer Science & Engineering (2027)

- GitHub: https://github.com/mrdebug0
- LinkedIn: https://www.linkedin.com/in/prashant-menaria-43a7b4320/
