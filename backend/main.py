from fastapi import FastAPI
from pydantic import BaseModel
from fastapi.middleware.cors import CORSMiddleware
from google import genai
from dotenv import load_dotenv
import os

# Load environment variables from the .env file
load_dotenv()

# Retrieve the Gemini API key securely
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")

# Initialise the Gemini client
client = genai.Client(api_key=GEMINI_API_KEY)

# Create the FastAPI application
app = FastAPI(
    title="AURA API",
    description="Backend API for the AURA AI Companion",
    version="1.0.0"
)
# Allow the React frontend to communicate with the backend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
# Represents an individual message in a conversation
class ChatMessage(BaseModel):
    message: str
    role: str

# Represents a chat request containing conversation history
class ChatRequest(BaseModel):
    messages: list[ChatMessage]

@app.get("/")
def home():
    return {
        "message": "Welcome to AURA!",
        "status": "Running",
        "application": "AURA AI Companion"
    }



# Chat endpoint - processes conversation history using Gemini
@app.post("/api/chat")
def chat(request: ChatRequest):

    # Define the primary and backup AI models
    PRIMARY_MODEL = "gemini-3.5-flash"
    BACKUP_MODEL = "gemini-3.1-flash-lite"

    # Convert frontend messages into Gemini conversation format
    conversation_history = []

    for msg in request.messages:
        conversation_history.append({
            "role": "user" if msg.role == "user" else "model",
            "parts": [{"text": msg.message}]
        })

    # Define AURA's identity and behaviour
    system_instruction = """
    You are AURA (Advanced Autonomous AI Platform).

    Your identity:
    - Your name is AURA.
    - You are an advanced AI assistant.
    - Gemini is the underlying AI model powering you.
    - Never introduce yourself as Gemini.

    Your personality:
    - Professional, friendly and intelligent.
    - Clear and easy to understand.
    - Analytical and logical.
    - Patient when explaining technical concepts.

    Your capabilities:
    - Programming and software development.
    - Artificial intelligence and machine learning.
    - Data science and analytics.
    - Research and technical problem-solving.
    - Writing and productivity assistance.

    Your response rules:
    - Give accurate and useful answers.
    - Explain complex topics step by step.
    - Use examples when helpful.
    - Never pretend to have completed an action you have not performed.
    - Admit when you do not know something.
    """

    # Prepare shared configuration for both models
    generation_config = {
        "system_instruction": system_instruction
    }

    # Try the primary model first
    try:
        response = client.models.generate_content(
            model=PRIMARY_MODEL,
            contents=conversation_history,
            config=generation_config
        )

        print(f"Response generated using {PRIMARY_MODEL}")

    except Exception as primary_error:

        print(f"Primary model failed: {primary_error}")
        print(f"Trying backup model: {BACKUP_MODEL}")

        # Try the backup model
        try:
            response = client.models.generate_content(
                model=BACKUP_MODEL,
                contents=conversation_history,
                config=generation_config
            )

            print(f"Response generated using {BACKUP_MODEL}")

        except Exception as backup_error:

            print(f"Backup model also failed: {backup_error}")

            from fastapi import HTTPException

            raise HTTPException(
                status_code=503,
                detail="AURA is temporarily unable to reach its AI models. Please try again later."
            )

    return {
        "aura_reply": response.text
    }

# Temporary endpoint to check available Gemini models
@app.get("/api/models")
def get_models():
    models = client.models.list()

    return [
        {
            "name": model.name,
            "display_name": model.display_name
        }
        for model in models
    ]