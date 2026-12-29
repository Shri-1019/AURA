
import logging
import re
import time

from services.gemini_service import GeminiService, GeminiServiceError
from services.monitoring_service import MonitoringService

from agents.conversation_agent import ConversationAgent
from agents.research_agent import ResearchAgent
from agents.document_agent import DocumentAgent
from agents.task_agent import TaskAgent
from schemas.agent_response import AgentResponse

logger = logging.getLogger("aura.orchestrator")


class Orchestrator:
    """Coordinates specialised agents, MCP tools and multi-agent workflows."""

    def __init__(self, monitoring_service=None):
        self.name = "AURA Orchestrator"
        self.gemini_service = GeminiService()
        self.monitoring = monitoring_service or MonitoringService()

        self.agents = {
            "conversation": ConversationAgent(self.gemini_service),
            "research": ResearchAgent(self.gemini_service),
            "document": DocumentAgent(self.gemini_service),
            "task": TaskAgent(self.gemini_service),
        }

        self.available_routes = [
            "conversation",
            "research",
            "document",
            "task",
            "research_then_task",
        ]

        self.available_agents = list(self.agents.keys())

    def create_result(
        self,
        success: bool,
        response: str,
        agent: str | None = None,
        agent_name: str | None = None,
        agents_involved: list | None = None,
        research_findings: str | None = None,
        task_plan: str | None = None,
    ) -> dict:
        result = AgentResponse(
            success=success,
            agent=agent,
            agent_name=agent_name,
            response=response,
            agents_involved=agents_involved or [],
            research_findings=research_findings,
            task_plan=task_plan,
        )
        return result.model_dump()

    def validate_route(self, route: str) -> bool:
        return route in self.available_routes

    def classify_intent(self, user_message: str) -> str:
        prompt = f"""
You are the Master Orchestrator of AURA.

Choose the best route for the user's request.

Available routes:
- conversation: General conversations and explanations.
- research: Research and information analysis.
- document: Questions or analysis involving uploaded, stored,
  supplied documents, or the knowledge base.
- task: Planning, prioritisation and task breakdown.
- research_then_task: Research followed by a plan based on that research.

Rules:
- Use research_then_task when research AND planning are required.
- Use research for research without planning.
- Use task for planning without research.
- Use document ONLY when the user explicitly asks about
  uploaded files, stored documents, or knowledge-base content.
- Do NOT use document for general questions about the user,
  their projects, preferences, personal information, or memories.
- Use conversation for questions about saved user memories,
  previous personal details, and general conversations.
- When uncertain, choose conversation.

User request:
{user_message}

Return exactly one route name and nothing else.
"""

        selected_route = self.gemini_service.generate_response(prompt)
        selected_route = selected_route.strip().lower()

        if self.validate_route(selected_route):
            return selected_route

        logger.warning("Invalid route returned by Gemini: %s", selected_route)
        return "conversation"

    @staticmethod
    def extract_calculation(user_message: str) -> dict | None:
        """
        Recognise simple price × quantity requests.

        Only returns validated arguments for the approved
        calculate_total MCP tool.
        """
        patterns = [
            r"\b(\d+(?:\.\d{1,2})?)\s*[x×*]\s*(\d+)\b",
            r"\bprice\s*[:=]?\s*(\d+(?:\.\d{1,2})?)"
            r".*?\bquantity\s*[:=]?\s*(\d+)\b",
            r"\b(\d+(?:\.\d{1,2})?)\s*(?:each|per\s+unit)"
            r".*?\bquantity\s*[:=]?\s*(\d+)\b",
        ]

        for pattern in patterns:
            match = re.search(pattern, user_message, re.IGNORECASE)

            if not match:
                continue

            try:
                price = float(match.group(1))
                quantity = int(match.group(2))

                if (
                    price < 0
                    or price > 1_000_000_000
                    or quantity < 1
                    or quantity > 1_000_000
                ):
                    return None

                return {
                    "price": price,
                    "quantity": quantity,
                }

            except (ValueError, TypeError):
                return None

        return None

    async def handle_request_with_mcp(
        self,
        mcp_manager,
        user_message: str,
        conversation_history: list = None,
        document_text: str = None,
        document_operation: str = "question",
        task_action: str = "create_plan",
        tasks: list = None,
        rag_pipeline=None,
        memory_context: str = None,
    ) -> dict:
        """
        Execute an approved MCP tool when the request matches
        a supported tool pattern, then pass its result to the
        Conversation Agent.

        If no tool is applicable or MCP execution fails,
        continue through the normal orchestrator workflow.
        """
        if not user_message or not user_message.strip():
            raise ValueError("User message cannot be empty.")

        tool_context = None
        calculation_args = self.extract_calculation(user_message)

        if calculation_args is not None:
            try:
                connected_servers = getattr(mcp_manager, "clients", {})

                if "aura-test" in connected_servers:
                    tool_result = await mcp_manager.call_tool(
                        server_name="aura-test",
                        tool_name="calculate_total",
                        arguments=calculation_args,
                    )

                    if getattr(tool_result, "isError", False):
                        raise RuntimeError(
                            "MCP calculation tool returned an error."
                        )

                    content = getattr(tool_result, "content", None)

                    if content:
                        result_text = "\n".join(
                            getattr(item, "text", str(item))
                            for item in content
                        )
                    else:
                        result_text = str(tool_result)

                    tool_context = (
                        "MCP TOOL EXECUTION RESULT\n"
                        "Tool: calculate_total\n"
                        f"Arguments: {calculation_args}\n"
                        f"Result: {result_text}\n"
                        "This result came from an executed MCP tool."
                    )

                    logger.info(
                        "MCP tool calculate_total executed successfully."
                    )

                    self.monitoring.record_event(
                        event_type="mcp_tool_execution",
                        success=True,
                        duration_ms=0,
                        route="conversation",
                        agents_involved=["mcp"],
                    )

                else:
                    logger.info(
                        "MCP calculation requested, but aura-test "
                        "is not connected. Continuing without MCP."
                    )

            except Exception as error:
                logger.exception("MCP tool execution failed.")

                self.monitoring.record_event(
                    event_type="mcp_tool_execution",
                    success=False,
                    duration_ms=0,
                    route="conversation",
                    agents_involved=["mcp"],
                    error_type=type(error).__name__,
                )

        return self.handle_request(
            user_message=user_message,
            conversation_history=conversation_history,
            document_text=document_text,
            document_operation=document_operation,
            task_action=task_action,
            tasks=tasks,
            rag_pipeline=rag_pipeline,
            memory_context=memory_context,
            tool_context=tool_context,
        )

    def execute_research_then_task(self, user_message: str) -> dict:
        """Run Research Agent first, then pass findings to Task Agent."""

        research_agent = self.agents["research"]
        task_agent = self.agents["task"]

        research_start = time.perf_counter()

        research_findings = research_agent.conduct_research(
            research_query=user_message,
            context=(
                "Prepare findings for a planning agent. Identify important "
                "concepts, prerequisites and relevant considerations."
            ),
        )

        research_duration = (time.perf_counter() - research_start) * 1000

        self.monitoring.record_event(
            event_type="agent_execution",
            success=True,
            duration_ms=research_duration,
            route="research_then_task",
            agents_involved=["research"],
        )

        planning_request = f"""
Original user request:
{user_message}

Research findings:
{research_findings}

Create a practical plan that directly addresses the original request.
Convert the findings into actionable tasks, phases, priorities,
dependencies and a realistic timeline.

Identify assumptions and estimated durations.
"""

        task_start = time.perf_counter()
        task_plan = task_agent.create_plan(planning_request)
        task_duration = (time.perf_counter() - task_start) * 1000

        self.monitoring.record_event(
            event_type="agent_execution",
            success=True,
            duration_ms=task_duration,
            route="research_then_task",
            agents_involved=["task"],
        )

        combined_response = f"""
## Research Findings

{research_findings}

---

## Action Plan

{task_plan}
"""

        return self.create_result(
            success=True,
            agent="research_then_task",
            agent_name="Research + Task Workflow",
            agents_involved=["research", "task"],
            research_findings=research_findings,
            task_plan=task_plan,
            response=combined_response,
        )

    def handle_request(
        self,
        user_message: str,
        conversation_history: list = None,
        document_text: str = None,
        document_operation: str = "question",
        task_action: str = "create_plan",
        tasks: list = None,
        rag_pipeline=None,
        memory_context: str = None,
        tool_context: str = None,
    ) -> dict:

        if not user_message or not user_message.strip():
            raise ValueError("User message cannot be empty.")

        request_start = time.perf_counter()
        selected_route = None
        agents_involved = []

        try:
            # MCP results are passed to the Conversation Agent.
            # Other existing routes remain unchanged.
            if tool_context:
                selected_route = "conversation"
            else:
                selected_route = self.classify_intent(user_message)

            logger.info("Selected route: %s", selected_route)

            if selected_route == "research_then_task":
                result = self.execute_research_then_task(user_message)
                agents_involved = ["research", "task"]

            else:
                agent = self.agents[selected_route]
                agents_involved = [selected_route]
                agent_start = time.perf_counter()

                if selected_route == "conversation":
                    response = agent.respond(
                        user_message,
                        conversation_history,
                        memory_context,
                        tool_context,
                    )

                elif selected_route == "research":
                    response = agent.conduct_research(user_message)

                elif selected_route == "document":

                    if not document_text and rag_pipeline is not None:
                        if document_operation != "question":
                            raise ValueError(
                                "Document summaries and key-point extraction "
                                "require document_text."
                            )

                        rag_result = rag_pipeline.answer_question(
                            question=user_message,
                            conversation_context=(
                                "\n".join(
                                    str(message.get("message", ""))
                                    for message in (conversation_history or [])
                                    if message.get("role") == "user"
                                )
                                or None
                            ),
                            document_id=None,
                        )

                        response = rag_result["answer"]

                        citations = rag_result.get("citations", [])
                        if citations:
                            source_details = "\n".join(
                                f"[{citation['source_id']}] "
                                f"{citation['file_name']}"
                                for citation in citations
                            )
                            response += (
                                "\n\n### Sources\n" + source_details
                            )

                    elif not document_text:
                        result = self.create_result(
                            success=False,
                            agent=selected_route,
                            response=(
                                "Please provide document content or connect "
                                "the RAG pipeline before document analysis."
                            ),
                        )

                        self.monitoring.record_event(
                            event_type="orchestrator_request",
                            success=False,
                            duration_ms=(
                                time.perf_counter() - request_start
                            ) * 1000,
                            route=selected_route,
                            agents_involved=agents_involved,
                        )
                        return result

                    elif document_operation == "summary":
                        response = agent.analyse_document(document_text)

                    elif document_operation == "key_points":
                        response = agent.extract_key_points(document_text)

                    elif document_operation == "question":
                        response = agent.answer_question(
                            document_text,
                            user_message,
                        )

                    else:
                        raise ValueError("Unsupported document operation.")

                elif selected_route == "task":
                    if task_action == "create_plan":
                        response = agent.create_plan(user_message)

                    elif task_action == "break_down":
                        response = agent.break_down_task(user_message)

                    elif task_action == "prioritise":
                        if not tasks:
                            raise ValueError(
                                "Tasks must be provided for prioritisation."
                            )
                        response = agent.prioritise_tasks(tasks)

                    else:
                        raise ValueError("Unsupported task action.")

                else:
                    raise ValueError("Unsupported execution route.")

                agent_duration = (time.perf_counter() - agent_start) * 1000

                self.monitoring.record_event(
                    event_type="agent_execution",
                    success=True,
                    duration_ms=agent_duration,
                    route=selected_route,
                    agents_involved=agents_involved,
                )

                result = self.create_result(
                    success=True,
                    agent=selected_route,
                    agent_name=agent.name,
                    agents_involved=agents_involved,
                    response=response,
                )

            self.monitoring.record_event(
                event_type="orchestrator_request",
                success=result["success"],
                duration_ms=(time.perf_counter() - request_start) * 1000,
                route=selected_route,
                agents_involved=agents_involved,
            )

            return result

        except GeminiServiceError:
            self.monitoring.record_event(
                event_type="orchestrator_request",
                success=False,
                duration_ms=(time.perf_counter() - request_start) * 1000,
                route=selected_route,
                agents_involved=agents_involved,
                error_type="GeminiServiceError",
            )
            logger.exception("Gemini service failure.")
            raise

        except Exception as error:
            self.monitoring.record_event(
                event_type="orchestrator_request",
                success=False,
                duration_ms=(time.perf_counter() - request_start) * 1000,
                route=selected_route,
                agents_involved=agents_involved,
                error_type=type(error).__name__,
            )

            logger.exception("Orchestrator execution failed.")

            return self.create_result(
                success=False,
                agent=selected_route,
                agents_involved=agents_involved,
                response=(
                    "AURA encountered an error while processing "
                    "your request. Please try again."
                ),
            )
