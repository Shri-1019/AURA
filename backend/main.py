
import logging

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field
from dotenv import load_dotenv

from agents.orchestrator import Orchestrator
from services.gemini_service import GeminiServiceError


# Configure application logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("aura")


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

    logger.info("Received user request.")
    logger.info("Sending request to Master Orchestrator.")

    try:
        # Process the request through the multi-agent architecture
        result = orchestrator.handle_request(
            user_message=user_message,
            conversation_history=conversation_history
        )

        logger.info(
            "Request processed by: %s",
            result.get("agent")
        )

        # Handle application-level failures returned as structured results
        if not result.get("success"):
            return JSONResponse(
                status_code=422,
                content={
                    "success": False,
                    "agent": result.get("agent"),
                    "agent_name": result.get("agent_name"),
                    "aura_reply": result.get(
                        "response",
                        "AURA could not process your request."
                    )
                }
            )

        # Return the successful response to React
        return {
            "success": True,
            "agent": result.get("agent"),
            "agent_name": result.get("agent_name"),
            "aura_reply": result["response"]
        }

    except GeminiServiceError as error:

        logger.error("Gemini service failure: %s", error)

        if error.status_code == 429:
            message = (
                "The AI service has reached its request limit. "
                "Please try again later."
            )

        elif error.status_code == 503:
            message = (
                "The AI service is temporarily unavailable. "
                "Please try again later."
            )

        else:
            message = (
                "AURA could not connect to its AI service. "
                "Please try again later."
            )

        return JSONResponse(
            status_code=error.status_code,
            content={
                "success": False,
                "agent": None,
                "agent_name": None,
                "aura_reply": message
            }
        )

    except Exception:
        logger.exception("Unexpected error while processing chat request.")

        return JSONResponse(
            status_code=500,
            content={
                "success": False,
                "agent": None,
                "agent_name": None,
                "aura_reply": (
                    "AURA encountered an unexpected error. "
                    "Please try again later."
                )
            }
        )
