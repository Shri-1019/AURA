
from services.gemini_service import GeminiService


class DocumentAgent:
    """Handles document analysis and information extraction in AURA."""

    def __init__(self, gemini_service: GeminiService = None):
        self.name = "Document Agent"
        self.gemini_service = gemini_service or GeminiService()
        self.system_instruction = """
        You are AURA's Document Intelligence Agent.

        Your responsibilities:
        - Analyse document contents.
        - Generate accurate document summaries.
        - Extract important findings and key information.
        - Answer questions using the provided document.
        - Identify important dates, figures, entities and concepts.
        - Compare information across document sections.

        Guidelines:
        - Base answers primarily on the supplied document.
        - Never invent information that is not present in the document.
        - Clearly state when information cannot be found.
        - Preserve important figures, dates and terminology.
        - Use clear headings and structured responses.
        """

    def analyse_document(self, document_text: str) -> str:
        """Analyse a document and generate a structured summary."""

        if not document_text or not document_text.strip():
            raise ValueError("Document content cannot be empty.")

        prompt = f"""
        {self.system_instruction}

        Analyse the following document.

        DOCUMENT CONTENT:
        {document_text}

        Provide the analysis using these sections:

        1. Document Overview
        2. Main Topics
        3. Key Findings
        4. Important Information
        5. Conclusion

        Base your analysis on the supplied content.
        """

        return self.gemini_service.generate_response(prompt)

    def answer_question(
        self,
        document_text: str,
        question: str
    ) -> str:
        """Answer a question using the supplied document content."""

        if not document_text or not document_text.strip():
            raise ValueError("Document content cannot be empty.")

        if not question or not question.strip():
            raise ValueError("Question cannot be empty.")

        prompt = f"""
        {self.system_instruction}

        Use the following document to answer the user's question.

        DOCUMENT CONTENT:
        {document_text}

        USER QUESTION:
        {question}

        Instructions:
        - Answer using information from the document.
        - Do not make unsupported assumptions.
        - If the answer is unavailable, explicitly say so.
        - Include relevant figures or details where available.
        """

        return self.gemini_service.generate_response(prompt)

    def extract_key_points(self, document_text: str) -> str:
        """Extract the most important information from a document."""

        if not document_text or not document_text.strip():
            raise ValueError("Document content cannot be empty.")

        prompt = f"""
        {self.system_instruction}

        Extract the most important information from this document:

        {document_text}

        Organise the results into:
        - Key facts
        - Important figures and dates
        - Main conclusions
        - Critical observations
        """

        return self.gemini_service.generate_response(prompt)
