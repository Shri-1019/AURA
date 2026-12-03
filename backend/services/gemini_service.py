
import os

from google import genai


class GeminiServiceError(Exception):
    """Represents a failure returned by the Gemini service."""

    def __init__(self, message: str, status_code: int = 502):
        super().__init__(message)
        self.status_code = status_code


class GeminiService:
    """Manages Gemini API requests with fallback and error handling."""

    def __init__(self):
        api_key = os.getenv("GEMINI_API_KEY")

        if not api_key:
            raise ValueError("GEMINI_API_KEY is not configured.")

        self.client = genai.Client(api_key=api_key)

        self.primary_model = "gemini-3.5-flash"
        self.backup_model = "gemini-3.1-flash-lite"

    @staticmethod
    def get_status_code(error: Exception) -> int:
        """Extract the HTTP status code from a Gemini API error."""

        status_code = getattr(error, "status_code", None)

        if status_code is None:
            status_code = getattr(error, "code", None)

        try:
            return int(status_code)
        except (TypeError, ValueError):
            return 502

    @staticmethod
    def map_status_code(status_code: int) -> int:
        """Map provider errors to appropriate API status codes."""

        if status_code == 429:
            return 429

        if status_code in (503, 504):
            return 503

        return 502

    def generate_response(self, prompt: str) -> str:
        """Generate a response using primary and backup Gemini models."""

        if not prompt or not prompt.strip():
            raise ValueError("Prompt cannot be empty.")

        try:
            response = self.client.models.generate_content(
                model=self.primary_model,
                contents=prompt
            )

            if not response.text:
                raise ValueError("Gemini returned an empty response.")

            print(f"Response generated using {self.primary_model}")
            return response.text

        except Exception as primary_error:

            print(f"Primary model failed: {primary_error}")
            print(f"Trying backup model: {self.backup_model}")

            try:
                response = self.client.models.generate_content(
                    model=self.backup_model,
                    contents=prompt
                )

                if not response.text:
                    raise ValueError("Gemini returned an empty response.")

                print(f"Response generated using {self.backup_model}")
                return response.text

            except Exception as backup_error:

                print(f"Backup model also failed: {backup_error}")

                provider_status = self.get_status_code(backup_error)
                api_status = self.map_status_code(provider_status)

                raise GeminiServiceError(
                    "AURA could not generate a response because "
                    "the AI service is currently unavailable.",
                    status_code=api_status
                ) from backup_error
