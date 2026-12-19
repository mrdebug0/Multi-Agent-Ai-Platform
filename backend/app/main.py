from pathlib import Path
from typing import Optional

from dotenv import load_dotenv
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.routes import router
from app.database.session import create_db_engine, create_session_factory, init_db
from app.llm import BaseLLMClient
from app.memory import VectorMemory
from app.tools import ToolRegistry

DEFAULT_CHROMA_DIR = Path(__file__).resolve().parents[1] / "chroma_db"


def create_app(
    database_url: Optional[str] = None,
    memory: Optional[VectorMemory] = None,
    llm_client: Optional[BaseLLMClient] = None,
    tool_registry: Optional[ToolRegistry] = None,
) -> FastAPI:
    """Build and configure the FastAPI application."""
    backend_env = Path(__file__).resolve().parents[1] / ".env"
    load_dotenv(dotenv_path=backend_env)
    load_dotenv()

    app = FastAPI(
        title="AgentFlow AI",
        description="Multi-Agent AI Orchestration Platform with FastAPI, SQLAlchemy, and ChromaDB RAG",
        version="0.2.0",
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=[
            "http://localhost:5173",
            "http://127.0.0.1:5173",
            "http://localhost:3000",
            "http://127.0.0.1:3000",
        ],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    engine = create_db_engine(database_url)
    init_db(engine)

    app.state.engine = engine
    app.state.session_factory = create_session_factory(engine)
    app.state.memory = memory or VectorMemory(persist_dir=DEFAULT_CHROMA_DIR)
    app.state.llm_client = llm_client
    app.state.tool_registry = tool_registry
    app.state.background_tasks = set()

    app.include_router(router)
    return app


app = create_app()
