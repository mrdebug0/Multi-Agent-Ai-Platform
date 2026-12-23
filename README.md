<div align="center">

# AgentFlow AI
### Multi-Agent AI Orchestration Platform

**From a single user task to a researched, analyzed, reviewed, and structured report.**

[![Python](https://img.shields.io/badge/Python-3776AB?logo=python&logoColor=white)](https://www.python.org/)
[![FastAPI](https://img.shields.io/badge/API-FastAPI-009688?logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com/)
[![React](https://img.shields.io/badge/Frontend-React-61DAFB?logo=react&logoColor=black)](https://react.dev/)
[![Repository](https://img.shields.io/badge/Source-GitHub-181717?logo=github)](https://github.com/mrdebug0/Multi-Agent-Ai-Platform)

</div>

---

## Overview

AgentFlow AI is a multi-agent orchestration platform that coordinates specialized agents to complete complex tasks. A Supervisor plans the work, Researcher agents gather information in parallel, an Analyst synthesizes findings, a Writer prepares the report, and a Reviewer checks quality through a bounded revision loop.

The platform is designed around explicit workflow state, typed contracts, safe tool execution, and observable agent activity rather than a single unstructured LLM call.

## Contents

- [Workflow Architecture](#-workflow-architecture)
- [Core Capabilities](#-core-capabilities)
- [Technology Stack](#-technology-stack)
- [Repository Structure](#-repository-structure)
- [Run Locally](#-run-locally)
- [API Overview](#-api-overview)
- [Testing](#-testing)

## 🔄 Workflow Architecture

```mermaid
flowchart TD
    U[User Task] --> S[Supervisor Agent]
    S --> R1[Researcher Agent 1]
    S --> R2[Researcher Agent 2]
    S --> RN[Researcher Agent N]
    R1 --> A[Analyst Agent]
    R2 --> A
    RN --> A
    A --> W[Writer Agent]
    W --> V{Reviewer Agent}
    V -->|Revision required| W
    V -->|Approved or limit reached| F[Final Report]
```

## ✨ Core Capabilities

| Capability | Implementation |
|---|---|
| Task planning | Supervisor decomposes the user request into manageable research tasks. |
| Parallel research | Multiple Researcher agents run concurrently using `asyncio.gather`. |
| Shared workflow state | A common state object carries task data, results, logs, and status through the workflow. |
| Typed contracts | Pydantic schemas define structured inputs and outputs. |
| Tool integration | Registered tools provide capabilities such as web search, calculation, file reading, and memory search. |
| Quality review | Reviewer evaluates the draft and requests revisions when needed. |
| Bounded execution | A maximum revision count prevents endless writer-reviewer cycles. |
| Persistence & retrieval | SQLAlchemy stores task history; ChromaDB supports retrieval-augmented memory. |
| User interface | React dashboard displays workflow progress, execution logs, and generated reports. |

## 🧰 Technology Stack

| Layer | Technologies |
|---|---|
| Backend | Python, FastAPI |
| Agent orchestration | AsyncIO, Pydantic |
| LLM integration | Gemini, OpenAI-compatible client, mock client |
| Persistence | SQLAlchemy, SQLite / PostgreSQL configuration |
| Vector memory | ChromaDB |
| Frontend | React, Vite |
| Quality | pytest |
| Deployment | Docker Compose |

## 📁 Repository Structure

```text
.
├── backend/
│   ├── app/
│   │   ├── agents/          # Supervisor, Researcher, Analyst, Writer, Reviewer
│   │   ├── api/             # FastAPI endpoints and task runner
│   │   ├── database/        # SQLAlchemy models and repository
│   │   ├── llm/             # LLM clients, retries, and provider factory
│   │   ├── memory/          # Chunking and ChromaDB vector memory
│   │   ├── orchestration/   # Workflow state and orchestration engine
│   │   ├── schemas/         # Pydantic contracts
│   │   └── tools/           # Tool registry and tool implementations
│   ├── tests/
│   ├── requirements.txt
│   └── run_cli.py
├── frontend/
│   ├── src/
│   ├── package.json
│   └── Dockerfile
├── docs/
├── docker-compose.yml
└── README.md
```

## 🚀 Run Locally

### Prerequisites

- Python
- Node.js and npm
- Docker (optional, for the containerized setup)
- An LLM provider API key for live model responses

### 1. Configure the backend

Copy `backend/.env.example` to `backend/.env` and add the provider key you intend to use. The mock LLM client can be used for local workflow testing without a live provider key.

### 2. Start the backend

**Windows PowerShell**

```powershell
cd backend
..\.venv\Scripts\python.exe -m uvicorn app.main:app --reload --port 8000
```

API documentation: http://localhost:8000/docs

### 3. Start the frontend

In a separate terminal:

```bash
cd frontend
npm install
npm run dev
```

Open the local URL printed by Vite (usually http://localhost:5173).

### 4. Optional: run with Docker Compose

From the repository root:

```bash
docker compose up --build
```

## 🔌 API Overview

| Endpoint | Purpose |
|---|---|
| `POST /api/tasks` | Submit a task for orchestration. |
| `GET /api/tasks` | List task history. |
| `GET /api/tasks/{id}` | Retrieve task details. |
| `DELETE /api/tasks/{id}` | Delete a task record. |
| `POST /api/memory/documents` | Add documents to the memory store. |
| `GET /api/memory/search` | Search indexed memory. |
| `GET /api/health` | Check API health. |

## 🧪 Testing

```powershell
cd backend
..\.venv\Scripts\python.exe -m pytest -v
```

## 🔗 Links

- **Repository:** https://github.com/mrdebug0/Multi-Agent-Ai-Platform
- **GitHub profile:** https://github.com/mrdebug0
- **Portfolio:** https://mrdebug0.github.io/Portfolio/

## Author

**Prashant Menaria** · B.Tech Computer Science Engineering · Expected 2027

[GitHub](https://github.com/mrdebug0) · [LinkedIn](https://www.linkedin.com/in/prashant-menaria-43a7b4320/)
