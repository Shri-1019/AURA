
from services.gemini_service import GeminiService


class ConversationAgent:
    """Handles general conversations and questions in AURA."""

    def __init__(self, gemini_service: GeminiService = None):
        self.name = "Conversation Agent"
        self.gemini_service = gemini_service or GeminiService()

        # Initialise the shared Gemini service
        self.gemini_service = GeminiService()

        # Define the agent's behaviour
        self.system_instruction = """
        You are AURA's Conversation Agent.

        Your responsibilities:
        - Answer general questions.
        - Explain technical and non-technical topics.
        - Maintain natural conversations.
        - Answer follow-up questions using the conversation context.
        - Provide clear, accurate and helpful responses.

        Guidelines:
        - Be friendly and professional.
        - Explain complex concepts simply.
        - Do not invent facts.
        - If you are unsure, acknowledge the uncertainty.
        - Stay focused on the user's request.
        """

    def respond(self, user_message: str, conversation_history: list = None) -> str:
        """Generate a response to the user's message."""

        prompt = f"""
        {self.system_instruction}

        Previous conversation:
        {conversation_history or "No previous conversation."}

        Current user message:
        {user_message}

        Provide a helpful response.
        """

        return self.gemini_service.generate_response(prompt)
