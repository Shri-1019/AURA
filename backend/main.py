
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field
from fastapi.middleware.cors import CORSMiddleware
from dotenv import load_dotenv

from agents.orchestrator import Orchestrator


# Load environment variables
load_dotenv()


# Create the FastAPI application
app = FastAPI(
    title="AURA API",
    description="Backend API for the AURA Advanced Autonomous AI Platform",
    version="1.0.0"
)


# Configure frontend communication
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# Define an individual conversation message
class ChatMessage(BaseModel):
    message: str
    role: str


# Define the incoming chat request
class ChatRequest(BaseModel):
    messages: list[ChatMessage] = Field(min_length=1)


# Initialise the Master Orchestrator
orchestrator = Orchestrator()


@app.get("/")
def home():
    return {
        "message": "Welcome to AURA!",
        "status": "Running",
        "application": "AURA Advanced Autonomous AI Platform"
    }


# Main chat endpoint
@app.post("/api/chat")
def chat(request: ChatRequest):

    # Find the latest user message
    latest_user_index = None

    for index in range(len(request.messages) - 1, -1, -1):
        if request.messages[index].role == "user":
            latest_user_index = index
            break

    if latest_user_index is None:
        raise HTTPException(
            status_code=422,
            detail="AURA requires a user message."
        )

    user_message = request.messages[latest_user_index].message

    if not user_message.strip():
        raise HTTPException(
            status_code=422,
            detail="User message cannot be empty."
        )

    # Preserve previous conversation history
    conversation_history = [
        message.model_dump()
        for message in request.messages[:latest_user_index]
    ]

    print("Received user request.")
    print("Sending request to Master Orchestrator...")

    # Process the request through the multi-agent architecture
    result = orchestrator.handle_request(
        user_message=user_message,
        conversation_history=conversation_history
    )

    print(f"Request processed by: {result.get('agent')}")

    # Return the response to the React frontend
    return {
        "success": result["success"],
        "agent": result.get("agent"),
        "agent_name": result.get("agent_name"),
        "aura_reply": result["response"]
    }
