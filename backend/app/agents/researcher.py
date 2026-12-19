from typing import Optional

from app.agents.base_agent import AgentInput, AgentOutput, BaseAgent
from app.llm.base import BaseLLMClient
from app.tools.base_tool import ToolRegistry


class ResearcherAgent(BaseAgent):
    """Collects facts, sources, and key findings using optional tools + LLM."""

    def __init__(
        self,
        llm_client: Optional[BaseLLMClient] = None,
        tool_registry: Optional[ToolRegistry] = None,
    ) -> None:
        super().__init__(
            name="Researcher",
            role="Research Specialist",
            instructions=(
                "You are a Research Specialist. Gather accurate, structured facts, "
                "key developments, and concrete comparisons for the user's task."
            ),
            llm_client=llm_client,
            tool_registry=tool_registry,
        )

    async def execute_async(self, input_data: AgentInput) -> AgentOutput:
        tools_used: list[str] = []
        tool_sections: list[str] = []

        if self.tool_registry and self.tool_registry.get("memory_search"):
            mem_res = await self.tool_registry.execute("memory_search", query=input_data.task)
            if mem_res.success and mem_res.output:
                tools_used.append("memory_search")
                tool_sections.append(f"Memory / RAG Context:\n{mem_res.output}")

        if self.tool_registry and self.tool_registry.get("web_search"):
            search_res = await self.tool_registry.execute("web_search", query=input_data.task)
            if search_res.success and search_res.output:
                tools_used.append("web_search")
                tool_sections.append(f"Web Search Results:\n{search_res.output}")

        tool_context = ("\n\n" + "\n\n".join(tool_sections)) if tool_sections else ""

        prompt = (
            f"Research Task: {input_data.task}\n"
            f"Prior Context: {input_data.context or 'None'}"
            f"{tool_context}\n\n"
            "Summarize the most relevant facts, trends, and key points concisely (max 250 words) in bullet points."
        )
        response = await self.llm_client.generate(
            prompt=prompt,
            system_instruction=self.instructions,
            temperature=0.2,
        )

        return AgentOutput(
            agent_name=self.name,
            role=self.role,
            content=response.text,
            metadata={
                "provider": response.provider,
                "model": response.model,
                "tools_used": tools_used,
            },
        )
