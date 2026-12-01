
import os
from google import genai


class GeminiService:
    """Manages communication with the Gemini API."""

    def __init__(self):
        # Retrieve the API key from environment variables
        api_key = os.getenv("GEMINI_API_KEY")

        # Create the Gemini client
        self.client = genai.Client(api_key=api_key)

        # Configure primary and backup models
        self.primary_model = "gemini-3.5-flash"
        self.backup_model = "gemini-3.1-flash-lite"

    def generate_response(self, prompt: str) -> str:
        """Generate a response using Gemini with backup model support."""

        try:
            response = self.client.models.generate_content(
                model=self.primary_model,
                contents=prompt
            )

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

                print(f"Response generated using {self.backup_model}")
                return response.text

            except Exception as backup_error:
                print(f"Backup model also failed: {backup_error}")
                raise RuntimeError(
                    "AURA could not connect to its AI models."
                ) from backup_error
