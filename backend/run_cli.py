import asyncio
import sys
from pathlib import Path

from dotenv import load_dotenv

from app.llm import create_llm_client
from app.orchestration import Orchestrator
from app.tools import CalculatorTool, FileReaderTool, ToolRegistry, WebSearchTool


async def main() -> None:
    load_dotenv(dotenv_path=Path(__file__).resolve().parent / ".env")
    load_dotenv()
    task = (
        " ".join(sys.argv[1:]).strip()
        or "Compare custom Python multi-agent orchestration vs LangGraph for production AI apps"
    )

    tools = ToolRegistry()
    tools.register(CalculatorTool())
    tools.register(FileReaderTool(base_dir=Path(__file__).resolve().parent.parent))
    tools.register(WebSearchTool())

    client = create_llm_client()
    print(f"Running AgentFlow AI (provider: {client.provider_name})...\nTask: {task}\n")

    orchestrator = Orchestrator(llm_client=client, tool_registry=tools)
    state = await orchestrator.run(task)

    print(f"Status: {state.status.value} | Revisions: {state.revisions} | Steps logged: {len(state.logs)}")
    print("\n--- AGENT EXECUTION LOG ---")
    for entry in state.logs:
        print(f"- [{entry.status.upper()}] {entry.agent_name} ({entry.duration_ms} ms): {entry.input_preview}")

    print("\n--- FINAL REPORT ---")
    print(state.final_report or state.error)


if __name__ == "__main__":
    asyncio.run(main())
