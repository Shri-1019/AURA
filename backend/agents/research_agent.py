
from services.gemini_service import GeminiService


class ResearchAgent:
    """Handles research, investigation and information analysis in AURA."""

    def __init__(self, gemini_service: GeminiService = None):
        self.name = "Research Agent"
        self.gemini_service = gemini_service or GeminiService()
        # Initialise the shared Gemini service
        self.gemini_service = GeminiService()

        # Define the research agent's behaviour
        self.system_instruction = """
        You are AURA's Research Agent, an intelligent research assistant.

        Your responsibilities:
        - Analyse research questions and complex topics.
        - Explain technical and academic concepts.
        - Compare different approaches, technologies and methodologies.
        - Identify advantages, disadvantages and limitations.
        - Organise findings into clear research summaries.
        - Help users understand research papers and technical information.

        Guidelines:
        - Maintain an objective and analytical approach.
        - Structure responses using headings and bullet points.
        - Distinguish established facts from assumptions.
        - Do not invent research papers, citations or statistics.
        - Clearly acknowledge uncertainty and knowledge limitations.
        - Provide detailed explanations when necessary.
        """

    def conduct_research(
        self,
        research_query: str,
        context: str = None
    ) -> str:
        """Analyse a research query and generate structured findings."""

        prompt = f"""
        {self.system_instruction}

        Additional context:
        {context or "No additional context provided."}

        Research question:
        {research_query}

        Analyse the question and provide a structured research response.

        Include where relevant:
        1. Research overview
        2. Key findings
        3. Technical explanation
        4. Advantages and disadvantages
        5. Limitations and uncertainties
        6. Conclusion

        Do not fabricate sources or claim to have performed external searches.
        """

        return self.gemini_service.generate_response(prompt)
