
from services.gemini_service import GeminiService, GeminiServiceError

from agents.conversation_agent import ConversationAgent
from agents.research_agent import ResearchAgent
from agents.document_agent import DocumentAgent
from agents.task_agent import TaskAgent
from schemas.agent_response import AgentResponse


class Orchestrator:
    """Coordinates specialised agents and multi-agent workflows in AURA."""

    def __init__(self):
        self.name = "AURA Orchestrator"

        # One shared Gemini service for all agents.
        self.gemini_service = GeminiService()

        # Initialise specialised agents.
        self.agents = {
            "conversation": ConversationAgent(self.gemini_service),
            "research": ResearchAgent(self.gemini_service),
            "document": DocumentAgent(self.gemini_service),
            "task": TaskAgent(self.gemini_service)
        }

        # Supported routes include one multi-agent workflow.
        self.available_routes = [
            "conversation",
            "research",
            "document",
            "task",
            "research_then_task"
        ]

        self.available_agents = list(self.agents.keys())

    def create_result(
        self,
        success: bool,
        response: str,
        agent: str | None = None,
        agent_name: str = None,
        agents_involved: list = None,
        research_findings: str = None,
        task_plan: str = None
    ) -> dict:
        """Validate and standardise an agent execution result."""

        result = AgentResponse(
            success=success,
            agent=agent,
            agent_name=agent_name,
            response=response,
            agents_involved=agents_involved or [],
            research_findings=research_findings,
            task_plan=task_plan
        )

        return result.model_dump()

    def validate_route(self, route: str) -> bool:
        """Check whether a requested execution route is supported."""
        return route in self.available_routes

    def classify_intent(self, user_message: str) -> str:
        """Identify the best agent or multi-agent workflow."""

        prompt = f"""
        You are the Master Orchestrator of AURA,
        an advanced multi-agent AI platform.

        Analyse the user's request and select the most suitable route.

        Available routes:

        - conversation: General conversations, explanations and questions.
        - research: Research, investigation and information analysis.
        - document: Analysing provided document contents.
        - task: Planning, organising and breaking down tasks.
        - research_then_task: Use this when the user explicitly needs
          research or analysis AND a plan, roadmap or task breakdown
          based on that research.

        Important routing rules:
        - Select research_then_task when both research and planning
          are required in the same request.
        - Select research when the user only wants research or analysis.
        - Select task when the user only wants planning or task management.
        - Select document when the request depends on provided
          document content.
        - Otherwise select conversation.

        User request:
        {user_message}

        Return ONLY one route name:
        conversation, research, document, task, or research_then_task.

        Do not include explanations or punctuation.
        """

        selected_route = self.gemini_service.generate_response(prompt)
        selected_route = selected_route.strip().lower()

        if self.validate_route(selected_route):
            return selected_route

        print(f"Invalid route selection: {selected_route}")
        return "conversation"

    def execute_research_then_task(
        self,
        user_message: str
    ) -> dict:
        """
        Execute a controlled two-agent workflow:
        Research Agent -> Task Agent.
        """

        print("Starting multi-agent workflow: research_then_task")

        # Step 1: Research Agent analyses the topic.
        research_agent = self.agents["research"]

        research_findings = research_agent.conduct_research(
            research_query=user_message,
            context=(
                "Prepare findings that can be used by a planning agent. "
                "Identify important concepts, recommended areas of focus, "
                "prerequisites and relevant considerations."
            )
        )

        print("Research Agent completed successfully.")

        # Step 2: Pass research findings to the Task Agent.
        task_agent = self.agents["task"]

        planning_request = f"""
        Original user request:
        {user_message}

        Research findings from AURA's Research Agent:
        {research_findings}

        Using the research findings above, create a practical plan
        that directly addresses the user's original request.

        Do not simply repeat the research.
        Convert the findings into actionable tasks, logical phases,
        priorities, dependencies and a realistic timeline.

        Clearly identify assumptions and estimated durations.
        """

        task_plan = task_agent.create_plan(planning_request)

        print("Task Agent completed successfully.")

        # Step 3: Combine both agent outputs.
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
            response=combined_response
        )

    def handle_request(
        self,
        user_message: str,
        conversation_history: list = None,
        document_text: str = None,
        document_operation: str = "question",
        task_action: str = "create_plan",
        tasks: list = None
    ) -> dict:
        """Classify, route and execute a user request."""

        if not user_message or not user_message.strip():
            raise ValueError("User message cannot be empty.")

        try:
            # Step 1: Identify the best execution route.
            selected_route = self.classify_intent(user_message)

            print(f"Selected route: {selected_route}")

            # Step 2: Execute the multi-agent workflow if required.
            if selected_route == "research_then_task":
                return self.execute_research_then_task(user_message)

            # Step 3: Otherwise execute a single specialised agent.
            agent = self.agents[selected_route]

            if selected_route == "conversation":

                response = agent.respond(
                    user_message,
                    conversation_history
                )

            elif selected_route == "research":

                response = agent.conduct_research(user_message)

            elif selected_route == "document":

                if not document_text:
                    return self.create_result(
                        success=False,
                        agent=selected_route,
                        response=(
                            "Please provide the document content "
                            "before requesting document analysis."
                        )
                    )

                if document_operation == "summary":

                    response = agent.analyse_document(document_text)

                elif document_operation == "key_points":

                    response = agent.extract_key_points(document_text)

                elif document_operation == "question":

                    response = agent.answer_question(
                        document_text,
                        user_message
                    )

                else:
                    raise ValueError(
                        "Unsupported document operation."
                    )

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

            # Step 4: Return the result.
            return self.create_result(
                success=True,
                agent=selected_route,
                agent_name=agent.name,
                response=response
            )

        except Exception as error:

            print(f"Orchestrator error: {error}")

            return self.create_result(
                success=False,
                response=(
                    "AURA encountered an error while processing "
                    "your request. Please try again."
                )
            )
