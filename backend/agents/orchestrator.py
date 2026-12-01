
from services.gemini_service import GeminiService


class Orchestrator:
    """Coordinates the specialised AI agents in AURA."""

    def __init__(self):
        self.name = "AURA Orchestrator"

        # Initialise the shared Gemini service
        self.gemini_service = GeminiService()

        # List of agents available in AURA
        self.available_agents = [
            "conversation",
            "research",
            "document",
            "task"
        ]

    def validate_agent(self, agent_name: str) -> bool:
        """Check whether the selected agent is available."""

        return agent_name in self.available_agents

    def classify_intent(self, user_message: str) -> str:
        """Identify which specialised agent should handle the request."""

        prompt = f"""
        You are the Orchestrator of AURA, an advanced multi-agent AI platform.

        Analyse the user's request and select the most suitable agent.

        Available agents:
        - conversation: General conversations, explanations and questions.
        - research: Research, investigation and information analysis.
        - document: Analysing documents uploaded by the user.
        - task: Planning, organising and breaking down tasks.

        User request:
        {user_message}

        Return only the name of the selected agent.
        Do not provide any additional explanation.
        """

        selected_agent = self.gemini_service.generate_response(prompt)

        # Clean the model response
        selected_agent = selected_agent.strip().lower()

        # Validate the selected agent
        if self.validate_agent(selected_agent):
            return selected_agent

        # Use conversation as the default agent if the response is invalid
        print(f"Invalid agent selected: {selected_agent}")
        return "conversation"