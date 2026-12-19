# AgentFlow AI — Simple Guide, Flowcharts & 2-Day Ship Plan

## 1. What Is This Project? (In Plain English)

Instead of asking **one** AI chatbot to do everything at once (which often gives shallow or messy answers), **AgentFlow AI** works like a **small team of specialists**:

1. **You (User)** submit a task (e.g., *"Research the latest AI agent frameworks, compare them, and write a report"*).
2. **Supervisor (Manager)** breaks the big task into smaller jobs and assigns them.
3. **Researcher** gathers facts and sources (can use Web Search / Docs).
4. **Analyst** compares the facts and pulls out key insights.
5. **Writer** turns the insights into a clean, structured report.
6. **Reviewer** checks quality. If something is missing, it sends it back for a quick fix; otherwise, you get the final report!

---

## 2. How It Works (Flowcharts)

### A. Multi-Agent Workflow

```mermaid
flowchart TD
    U["User Submits Task"] --> S["Supervisor Agent (Plans & Delegates)"]
    S --> R["Researcher Agent (Gathers Facts & Sources)"]
    R --> A["Analyst Agent (Evaluates & Compares)"]
    A --> W["Writer Agent (Drafts Structured Report)"]
    W --> REV{"Reviewer Agent (Quality Check)"}
    REV -->|"Needs Fixes"| W
    REV -->|"Approved"| OUT["Final Report Delivered to User"]
```

### B. Full System Architecture (Backend + AI + Frontend)

```mermaid
flowchart LR
    UI["React Frontend (Dashboard)"] -->|"HTTP / REST"| API["FastAPI Backend"]
    API --> ORCH["Orchestrator Engine (Shared State & Retries)"]
    ORCH --> AGENTS["Specialized Agents"]
    AGENTS --> LLM["LLM Client (OpenAI / Gemini)"]
    AGENTS --> TOOLS["Tools (Web Search, File Reader)"]
    AGENTS --> MEM["ChromaDB (Vector Memory)"]
    API --> DB["PostgreSQL / SQLite (Task History & Logs)"]
```

---

## 3. The 2-Day Ship Plan

We will build this **step-by-step** so you understand every part while shipping fast.

### Day 1 — Build the Agent Engine (Python Core)
| Step | What We Build | What You Learn |
| :--- | :--- | :--- |
| **1. Agent Blueprint** | `BaseAgent` + `Researcher`, `Analyst`, `Writer`, `Reviewer` (simulated first) | OOP, inheritance, Pydantic data models, `pytest` |
| **2. LLM Client** | Reusable client for Gemini / OpenAI with JSON structured output | Prompts, API calls, retries, error handling |
| **3. Tools** | Web search + file reader tools with safe input validation | Function calling, tool schemas |
| **4. Orchestrator** | `Supervisor` + `State` + `Executor` running agents step-by-step & in parallel | Shared state, async `asyncio`, failure recovery |

### Day 2 — Turn It Into a Real App & Ship
| Step | What We Build | What You Learn |
| :--- | :--- | :--- |
| **5. Backend API & DB** | FastAPI endpoints (`POST /tasks`, `GET /tasks/{id}`) + DB persistence | REST APIs, background tasks, SQLAlchemy |
| **6. Memory (RAG)** | ChromaDB vector store for saving & retrieving research docs | Embeddings, chunking, semantic search |
| **7. Frontend UI** | React dashboard: submit task, live agent status, report viewer & download | Frontend-backend integration, live status polling |
| **8. Ship It** | Final `pytest` suite, Docker setup, polished `README.md` | Containerization, portfolio readiness |
