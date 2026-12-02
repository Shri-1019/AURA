
from services.gemini_service import GeminiService

from agents.conversation_agent import ConversationAgent
from agents.research_agent import ResearchAgent
from agents.document_agent import DocumentAgent
from agents.task_agent import TaskAgent


class Orchestrator:
    """Coordinates and manages all specialised AI agents in AURA."""

    def __init__(self):
        self.name = "AURA Orchestrator"

        # Create one shared Gemini service
        self.gemini_service = GeminiService()

        # Initialise all specialised agents
        self.agents = {
            "conversation": ConversationAgent(self.gemini_service),
            "research": ResearchAgent(self.gemini_service),
            "document": DocumentAgent(self.gemini_service),
            "task": TaskAgent(self.gemini_service)
        }

        self.available_agents = list(self.agents.keys())

    def validate_agent(self, agent_name: str) -> bool:
        """Check whether an agent is available."""

        return agent_name in self.available_agents

    def classify_intent(self, user_message: str) -> str:
        """Select the most suitable agent for a user request."""

        prompt = f"""
        You are the Master Orchestrator of AURA,
        an advanced multi-agent AI platform.

        Select the most suitable agent for the user's request.

        Available agents:

        - conversation: General conversations, explanations and questions.
        - research: Research, investigation and information analysis.
        - document: Analysing uploaded documents and answering questions
          using their contents.
        - task: Planning, organising and breaking down tasks.

        User request:
        {user_message}

        Return ONLY one agent name:
        conversation, research, document, or task.

        Do not provide explanations.
        """

        selected_agent = self.gemini_service.generate_response(prompt)

        selected_agent = selected_agent.strip().lower()

        if self.validate_agent(selected_agent):
            return selected_agent

        print(f"Invalid agent selection: {selected_agent}")
        return "conversation"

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
            # Step 1: Identify the user's intent
            selected_agent = self.classify_intent(user_message)

            print(f"Selected agent: {selected_agent}")

            # Step 2: Retrieve the selected agent
            agent = self.agents[selected_agent]

            # Step 3: Execute the selected agent
            if selected_agent == "conversation":

                response = agent.respond(
                    user_message,
                    conversation_history
                )

            elif selected_agent == "research":

                response = agent.conduct_research(user_message)

            elif selected_agent == "document":

                if not document_text:
                    return {
                        "success": False,
                        "agent": selected_agent,
                        "response": (
                            "Please provide the document content "
                            "before requesting document analysis."
                        )
                    }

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

            elif selected_agent == "task":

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

            # Step 4: Return a structured response
            return {
                "success": True,
                "agent": selected_agent,
                "agent_name": agent.name,
                "response": response
            }

        except Exception as error:

            print(f"Orchestrator error: {error}")

            return {
                "success": False,
                "agent": None,
                "response": (
                    "AURA encountered an error while processing "
                    "your request. Please try again."
                )
            }
