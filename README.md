# AgentFlow AI — Multi-Agent AI Orchestration Platform

A step-by-step AI engineering platform where specialized AI agents (`Supervisor`, `Researcher`, `Analyst`, `Writer`, `Reviewer`) collaborate, use safe tools, share state, and deliver structured reports.

## Current Progress (3-Phase Plan)

- [x] **Phase 1 — AI Engine:** Multi-provider LLM client (`Gemini` / `OpenAI` / `Mock`), safe tools (`web_search`, `calculator`, `file_reader`), 5 specialized agents, and async `Orchestrator` with parallel research, shared state, and bounded `Reviewer` revision loop (`15/15` `pytest` passing).
- [ ] **Phase 2 — API & Memory:** FastAPI REST backend, SQLAlchemy persistence, and ChromaDB RAG memory.
- [ ] **Phase 3 — UI & Ship:** Dark-mode React dashboard with live pipeline status, report viewer, Docker, and final polish.

## Quick Start (Phase 1 CLI)

```powershell
# Optional: copy backend\.env.example to backend\.env and add GEMINI_API_KEY or OPENAI_API_KEY
# Without any API key, it automatically runs with MockLLMClient for offline testing.
cd backend
..\.venv\Scripts\python.exe run_cli.py "Compare custom Python agents vs LangGraph"
..\.venv\Scripts\python.exe -m pytest -v
```
