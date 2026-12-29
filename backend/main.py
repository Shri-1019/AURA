
import logging

from services.mcp.manager import MCPManager
from contextlib import asynccontextmanager
from datetime import date, datetime
from uuid import UUID

from dotenv import load_dotenv
from fastapi import (
    FastAPI,
    HTTPException,
    UploadFile,
    File,
    Depends,
    Path,
    Query,
)
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field

from agents.orchestrator import Orchestrator
from services.database_service import DatabaseService
from services.gemini_service import GeminiServiceError


from services.rag.dependencies import (
    get_document_service,
    get_rag_pipeline,
)
from services.rag.document_service import (
    DocumentService,
    DocumentServiceError,
)
from services.rag.document_loader import DocumentLoadError
from services.rag.embedding_service import EmbeddingServiceError
from services.rag.vector_storage_service import VectorStorageError
from services.rag.rag_pipeline import (
    RAGPipeline,
    RAGPipelineError,
)

from services.memory import (
    MemoryService,
    MemoryServiceError,
    MemoryExtractionService,
    MemoryRetrievalService,
)


# --------------------------------------------------
# INITIALIZATION
# --------------------------------------------------

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("aura")

load_dotenv()


# --------------------------------------------------
# REQUEST SCHEMAS
# --------------------------------------------------

class ChatMessage(BaseModel):
    message: str = Field(min_length=1)
    role: str


class ChatRequest(BaseModel):
    messages: list[ChatMessage] = Field(min_length=1)
    conversation_id: str | None = None


class DocumentQuestionRequest(BaseModel):
    question: str = Field(min_length=1, max_length=5000)
    conversation_context: str | None = None


class ConversationCreateRequest(BaseModel):
    title: str | None = Field(default=None, max_length=200)


class MemoryCreateRequest(BaseModel):
    memory_text: str = Field(min_length=1, max_length=5000)
    category: str = Field(default="general", max_length=100)
    importance: int = Field(default=3, ge=1, le=5)


class MemoryUpdateRequest(BaseModel):
    memory_text: str = Field(min_length=1, max_length=5000)
    category: str | None = Field(default=None, max_length=100)
    importance: int | None = Field(default=None, ge=1, le=5)


class AgentRunRequest(BaseModel):
    message: str = Field(min_length=1, max_length=5000)
    action: str = Field(default="create_plan")
    tasks: list[str] | None = None


# --------------------------------------------------
# APPLICATION SERVICES
# --------------------------------------------------

orchestrator = Orchestrator()
mcp_manager = MCPManager()


database_service = DatabaseService()

memory_service = MemoryService(
    database_service=database_service
)

memory_extraction_service = MemoryExtractionService(
    gemini_service=orchestrator.gemini_service,
    memory_service=memory_service,
)

memory_retrieval_service = MemoryRetrievalService(
    memory_service=memory_service,
    gemini_service=orchestrator.gemini_service,
)


# --------------------------------------------------
# APPLICATION LIFESPAN
# --------------------------------------------------

@asynccontextmanager
async def lifespan(app: FastAPI):
    """Manage application startup and shutdown."""

    try:
        memory_service.initialize_schema()
        logger.info("AURA memory database initialized successfully.")

    except MemoryServiceError:
        logger.exception(
            "Memory database initialization failed. "
            "Memory endpoints may not be available."
        )

    yield

    try:
        await mcp_manager.disconnect_all()
        logger.info("All MCP connections closed successfully.")

    except Exception:
        logger.exception("Failed to close MCP connections.")

app = FastAPI(
    title="AURA API",
    description="Backend API for the AURA Advanced Autonomous AI Platform",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# --------------------------------------------------
# HELPERS
# --------------------------------------------------

DEFAULT_USER_ID = MemoryService.DEFAULT_USER_ID


def serialize_datetime(value):
    """Convert date and datetime values into JSON-compatible strings."""

    if isinstance(value, (datetime, date)):
        return value.isoformat()

    return value


def serialize_record(record: dict) -> dict:
    """Convert datetime values in a database record."""

    return {
        key: serialize_datetime(value)
        for key, value in record.items()
    }


def get_memory_service_or_503():
    """Return a clear API error if the memory database is unavailable."""

    try:
        # A lightweight database connection check.
        database_service.check_connection()
        return memory_service

    except Exception as error:
        logger.exception("Memory database is unavailable.")

        raise HTTPException(
            status_code=503,
            detail="The memory database is currently unavailable.",
        ) from error


def validate_conversation_id(conversation_id: str):
    """Validate a conversation UUID."""

    try:
        return str(UUID(str(conversation_id)))

    except (ValueError, TypeError, AttributeError):
        raise HTTPException(
            status_code=400,
            detail="Invalid conversation ID.",
        )


# --------------------------------------------------
# HOME ENDPOINT
# --------------------------------------------------

@app.get("/")
def home():
    return {
        "message": "Welcome to AURA!",
        "status": "Running",
        "application": "AURA Advanced Autonomous AI Platform",
    }


# --------------------------------------------------
# MONITORING ENDPOINT
# --------------------------------------------------

@app.get("/api/metrics")
def get_metrics():
    """Return aggregated in-memory execution metrics."""

    return orchestrator.monitoring.get_summary()


# --------------------------------------------------
# DOCUMENT UPLOAD ENDPOINT
# --------------------------------------------------

@app.post("/api/documents/upload")
async def upload_document(
    file: UploadFile = File(...),
    document_service: DocumentService = Depends(get_document_service),
):
    """Upload, process and store a document."""

    try:
        # Read at most 10 MB + 1 byte to detect oversized files.
        file_content = await file.read(10 * 1024 * 1024 + 1)

        if len(file_content) > 10 * 1024 * 1024:
            raise HTTPException(
                status_code=413,
                detail="File size exceeds the 10 MB limit.",
            )

        result = document_service.ingest_document(
            file_name=file.filename or "",
            file_content=file_content,
        )

        logger.info(
            "Document uploaded successfully. Document ID: %s",
            result["document_id"],
        )

        return {
            "success": True,
            "message": "Document uploaded and processed successfully.",
            **result,
        }

    except HTTPException:
        raise

    except (DocumentLoadError, DocumentServiceError) as error:
        raise HTTPException(
            status_code=422,
            detail=str(error),
        )

    except EmbeddingServiceError as error:
        logger.error("Document embedding failed: %s", error)

        status_code = (
            error.status_code
            if error.status_code in (429, 503)
            else 502
        )

        raise HTTPException(
            status_code=status_code,
            detail="Document embedding failed. Please try again later.",
        )

    except VectorStorageError:
        logger.exception("Document storage failed.")

        raise HTTPException(
            status_code=500,
            detail="Could not store the uploaded document.",
        )

    except Exception:
        logger.exception("Unexpected document upload error.")

        raise HTTPException(
            status_code=500,
            detail="An unexpected error occurred during document upload.",
        )

    finally:
        await file.close()


# --------------------------------------------------
# DOCUMENT LIST ENDPOINT
# --------------------------------------------------

@app.get("/api/documents")
def list_documents(
    document_service: DocumentService = Depends(get_document_service),
):
    """Return all stored documents, newest first."""

    try:
        documents = (
            document_service.vector_storage_service.list_documents()
        )

        formatted_documents = []

        for document in documents:
            formatted_documents.append({
                **document,
                "created_at": (
                    document["created_at"].isoformat()
                    if document["created_at"]
                    else None
                ),
            })

        return {
            "success": True,
            "total_documents": len(formatted_documents),
            "documents": formatted_documents,
        }

    except VectorStorageError:
        logger.exception("Could not list documents.")

        raise HTTPException(
            status_code=500,
            detail="Could not retrieve documents.",
        )

    except Exception:
        logger.exception("Unexpected error while listing documents.")

        raise HTTPException(
            status_code=500,
            detail="An unexpected error occurred while retrieving documents.",
        )


# --------------------------------------------------
# DOCUMENT QUESTION-ANSWERING ENDPOINT
# --------------------------------------------------

@app.post("/api/documents/{document_id}/ask")
def ask_document_question(
    request: DocumentQuestionRequest,
    document_id: int = Path(ge=1),
    rag_pipeline: RAGPipeline = Depends(get_rag_pipeline),
    document_service: DocumentService = Depends(get_document_service),
):
    """
    Answer a question using a specific uploaded document.

    Retrieves relevant chunks, reranks them and generates
    an answer with validated source citations.
    """

    if not request.question.strip():
        raise HTTPException(
            status_code=422,
            detail="Question cannot be empty.",
        )

    try:
        document = document_service.vector_storage_service.get_document(
            document_id
        )

        if document is None:
            raise HTTPException(
                status_code=404,
                detail="Document not found.",
            )

        result = rag_pipeline.answer_question(
            question=request.question,
            conversation_context=request.conversation_context,
            document_id=document_id,
        )

        logger.info(
            "Document question answered. Document ID: %s",
            document_id,
        )

        return {
            "success": True,
            "document_id": document_id,
            "file_name": document["file_name"],
            "question": result["original_question"],
            "answer": result["answer"],
            "sources": result["sources"],
            "citations": result["citations"],
            "retrieved_count": result["retrieved_count"],
        }

    except HTTPException:
        raise

    except RAGPipelineError:
        logger.exception(
            "RAG pipeline failed for document ID %s.",
            document_id,
        )

        raise HTTPException(
            status_code=502,
            detail=(
                "AURA could not generate an answer from the document. "
                "Please try again later."
            ),
        )

    except VectorStorageError:
        logger.exception(
            "Document lookup failed for document ID %s.",
            document_id,
        )

        raise HTTPException(
            status_code=500,
            detail="Could not retrieve the requested document.",
        )

    except Exception:
        logger.exception(
            "Unexpected document Q&A error for document ID %s.",
            document_id,
        )

        raise HTTPException(
            status_code=500,
            detail=(
                "An unexpected error occurred while answering the question."
            ),
        )


# --------------------------------------------------
# CONVERSATION ENDPOINTS
# --------------------------------------------------

@app.post("/api/conversations")
def create_conversation(
    request: ConversationCreateRequest,
):
    """Create a new conversation."""

    get_memory_service_or_503()

    try:
        conversation_id = memory_service.create_conversation(
            user_id=DEFAULT_USER_ID,
            title=request.title,
        )

        conversation = memory_service.get_conversation(
            conversation_id=conversation_id,
            user_id=DEFAULT_USER_ID,
        )

        return {
            "success": True,
            "conversation": serialize_record(conversation),
        }

    except MemoryServiceError:
        logger.exception("Could not create conversation.")

        raise HTTPException(
            status_code=500,
            detail="Could not create the conversation.",
        )


@app.get("/api/conversations")
def list_conversations(
    limit: int = Query(default=50, ge=1, le=200),
):
    """List conversations for the current default user."""

    get_memory_service_or_503()

    try:
        conversations = memory_service.list_conversations(
            user_id=DEFAULT_USER_ID,
            limit=limit,
        )

        return {
            "success": True,
            "total_conversations": len(conversations),
            "conversations": [
                serialize_record(conversation)
                for conversation in conversations
            ],
        }

    except MemoryServiceError:
        logger.exception("Could not list conversations.")

        raise HTTPException(
            status_code=500,
            detail="Could not retrieve conversations.",
        )


@app.get("/api/conversations/{conversation_id}")
def get_conversation(
    conversation_id: str,
):
    """Retrieve a conversation and its messages."""

    get_memory_service_or_503()
    conversation_id = validate_conversation_id(conversation_id)

    try:
        conversation = memory_service.get_conversation(
            conversation_id=conversation_id,
            user_id=DEFAULT_USER_ID,
        )

        if conversation is None:
            raise HTTPException(
                status_code=404,
                detail="Conversation not found.",
            )

        messages = memory_service.get_messages(
            conversation_id=conversation_id,
            user_id=DEFAULT_USER_ID,
            limit=1000,
        )

        return {
            "success": True,
            "conversation": serialize_record(conversation),
            "messages": [
                serialize_record(message)
                for message in messages
            ],
        }

    except HTTPException:
        raise

    except MemoryServiceError:
        logger.exception("Could not retrieve conversation.")

        raise HTTPException(
            status_code=500,
            detail="Could not retrieve the conversation.",
        )


@app.get("/api/conversations/{conversation_id}/messages")
def get_conversation_messages(
    conversation_id: str,
    limit: int = Query(default=100, ge=1, le=1000),
):
    """Retrieve messages belonging to a conversation."""

    get_memory_service_or_503()
    conversation_id = validate_conversation_id(conversation_id)

    try:
        conversation = memory_service.get_conversation(
            conversation_id=conversation_id,
            user_id=DEFAULT_USER_ID,
        )

        if conversation is None:
            raise HTTPException(
                status_code=404,
                detail="Conversation not found.",
            )

        messages = memory_service.get_messages(
            conversation_id=conversation_id,
            user_id=DEFAULT_USER_ID,
            limit=limit,
        )

        return {
            "success": True,
            "conversation_id": conversation_id,
            "messages": [
                serialize_record(message)
                for message in messages
            ],
        }

    except HTTPException:
        raise

    except MemoryServiceError:
        logger.exception("Could not retrieve conversation messages.")

        raise HTTPException(
            status_code=500,
            detail="Could not retrieve conversation messages.",
        )


# --------------------------------------------------
# LONG-TERM MEMORY ENDPOINTS
# --------------------------------------------------

@app.get("/api/memories")
def list_memories(
    category: str | None = None,
    limit: int = Query(default=100, ge=1, le=500),
):
    """List stored long-term memories."""

    get_memory_service_or_503()

    try:
        memories = memory_service.list_memories(
            user_id=DEFAULT_USER_ID,
            category=category,
            limit=limit,
        )

        return {
            "success": True,
            "total_memories": len(memories),
            "memories": [
                serialize_record(memory)
                for memory in memories
            ],
        }

    except MemoryServiceError:
        logger.exception("Could not retrieve memories.")

        raise HTTPException(
            status_code=500,
            detail="Could not retrieve memories.",
        )


@app.post("/api/memories")
def create_memory(
    request: MemoryCreateRequest,
):
    """Manually create a long-term memory."""

    get_memory_service_or_503()

    try:
        memory_id = memory_service.add_memory(
            memory_text=request.memory_text,
            category=request.category,
            user_id=DEFAULT_USER_ID,
            importance=request.importance,
        )

        return {
            "success": True,
            "message": "Memory created successfully.",
            "memory_id": memory_id,
        }

    except MemoryServiceError:
        logger.exception("Could not create memory.")

        raise HTTPException(
            status_code=400,
            detail="Could not create the memory.",
        )


@app.put("/api/memories/{memory_id}")
def update_memory(
    request: MemoryUpdateRequest,
    memory_id: int = Path(ge=1),
):
    """Update an existing long-term memory."""

    get_memory_service_or_503()

    try:
        updated = memory_service.update_memory(
            memory_id=memory_id,
            memory_text=request.memory_text,
            user_id=DEFAULT_USER_ID,
            category=request.category,
            importance=request.importance,
        )

        if not updated:
            raise HTTPException(
                status_code=404,
                detail="Memory not found.",
            )

        return {
            "success": True,
            "message": "Memory updated successfully.",
        }

    except HTTPException:
        raise

    except MemoryServiceError:
        logger.exception("Could not update memory.")

        raise HTTPException(
            status_code=400,
            detail="Could not update the memory.",
        )


@app.delete("/api/memories/{memory_id}")
def delete_memory(
    memory_id: int = Path(ge=1),
):
    """Delete a long-term memory."""

    get_memory_service_or_503()

    try:
        deleted = memory_service.delete_memory(
            memory_id=memory_id,
            user_id=DEFAULT_USER_ID,
        )

        if not deleted:
            raise HTTPException(
                status_code=404,
                detail="Memory not found.",
            )

        return {
            "success": True,
            "message": "Memory deleted successfully.",
        }

    except HTTPException:
        raise

    except MemoryServiceError:
        logger.exception("Could not delete memory.")

        raise HTTPException(
            status_code=500,
            detail="Could not delete the memory.",
        )


# --------------------------------------------------
# DEDICATED AI AGENT ENDPOINT
# --------------------------------------------------

@app.post("/api/agents/{agent_name}/run")
def run_agent(
    agent_name: str,
    request: AgentRunRequest,
    rag_pipeline: RAGPipeline = Depends(get_rag_pipeline),
):
    """Execute a specifically selected AURA agent."""

    if agent_name not in ("research", "document", "task"):
        raise HTTPException(
            status_code=404,
            detail="Unknown agent. Choose research, document or task.",
        )

    try:
        agent = orchestrator.agents[agent_name]

        if agent_name == "research":
            response = agent.conduct_research(request.message)

        elif agent_name == "document":
            if request.action != "question":
                raise HTTPException(
                    status_code=400,
                    detail="Document Agent currently supports question answering.",
                )

            result = rag_pipeline.answer_question(
                question=request.message,
                document_id=None,
            )
            response = result["answer"]

            citations = result.get("citations", [])
            if citations:
                source_details = "\\n".join(
                    f"[{item['source_id']}] {item['file_name']}"
                    for item in citations
                )
                response += "\\n\\n### Sources\\n" + source_details

        else:
            if request.action == "create_plan":
                response = agent.create_plan(request.message)

            elif request.action == "break_down":
                response = agent.break_down_task(request.message)

            elif request.action == "prioritise":
                if not request.tasks:
                    raise HTTPException(
                        status_code=400,
                        detail="Provide tasks for prioritisation.",
                    )
                response = agent.prioritise_tasks(request.tasks)

            else:
                raise HTTPException(
                    status_code=400,
                    detail="Unsupported task action.",
                )

        return {
            "success": True,
            "agent": agent_name,
            "agent_name": agent.name,
            "response": response,
        }

    except HTTPException:
        raise

    except GeminiServiceError as error:
        logger.exception("Agent Gemini service failed.")
        raise HTTPException(
            status_code=error.status_code or 503,
            detail="AI service temporarily unavailable.",
        )

    except RAGPipelineError:
        logger.exception("Document agent retrieval failed.")
        raise HTTPException(
            status_code=502,
            detail="Document retrieval failed.",
        )

    except Exception:
        logger.exception("Agent execution failed.")
        raise HTTPException(
            status_code=500,
            detail="Agent execution failed.",
        )


# --------------------------------------------------
# MULTI-AGENT CHAT ENDPOINT
# --------------------------------------------------

@app.post("/api/chat")
async def chat(
    request: ChatRequest,
    rag_pipeline: RAGPipeline = Depends(get_rag_pipeline),
):
    """
    Process chat requests through the orchestrator.

    Conversation messages are stored in PostgreSQL.
    Relevant long-term memories are retrieved and supplied
    to the Conversation Agent as context.
    """

    # Find the latest user message.
    latest_user_index = None

    for index in range(len(request.messages) - 1, -1, -1):
        if request.messages[index].role == "user":
            latest_user_index = index
            break

    if latest_user_index is None:
        raise HTTPException(
            status_code=422,
            detail="AURA requires a user message.",
        )

    latest_user_message = request.messages[latest_user_index].message

    if not latest_user_message.strip():
        raise HTTPException(
            status_code=422,
            detail="User message cannot be empty.",
        )

    # Only accept supported chat roles.
    for message in request.messages:
        if message.role not in ("user", "assistant", "system"):
            raise HTTPException(
                status_code=422,
                detail=f"Unsupported message role: {message.role}",
            )

    conversation_id = request.conversation_id
    conversation_history = []

    try:
        get_memory_service_or_503()

        # --------------------------------------------------
        # LOAD OR CREATE CONVERSATION
        # --------------------------------------------------

        if conversation_id:
            conversation_id = validate_conversation_id(conversation_id)

            conversation = memory_service.get_conversation(
                conversation_id=conversation_id,
                user_id=DEFAULT_USER_ID,
            )

            if conversation is None:
                raise HTTPException(
                    status_code=404,
                    detail="Conversation not found.",
                )

            stored_messages = memory_service.get_messages(
                conversation_id=conversation_id,
                user_id=DEFAULT_USER_ID,
                limit=1000,
            )

            conversation_history = [
                {
                    "role": message["role"],
                    "message": message["content"],
                }
                for message in stored_messages
            ]

        else:
            # Create a new conversation for this chat.
            conversation_id = memory_service.create_conversation(
                user_id=DEFAULT_USER_ID,
                title=latest_user_message[:80],
            )

            # Preserve earlier messages supplied by the existing frontend.
            previous_messages = request.messages[:latest_user_index]

            for message in previous_messages:
                if message.role in ("user", "assistant", "system"):
                    memory_service.save_message(
                        conversation_id=conversation_id,
                        role=message.role,
                        content=message.message,
                        user_id=DEFAULT_USER_ID,
                    )

                    conversation_history.append({
                        "role": message.role,
                        "message": message.message,
                    })

        # --------------------------------------------------
        # SAVE THE CURRENT USER MESSAGE
        # --------------------------------------------------

        memory_service.save_message(
            conversation_id=conversation_id,
            role="user",
            content=latest_user_message,
            user_id=DEFAULT_USER_ID,
        )

        # --------------------------------------------------
        # RETRIEVE RELEVANT LONG-TERM MEMORIES
        # --------------------------------------------------

        memory_context = None

        try:
            memory_context = (
                memory_retrieval_service.retrieve_memories(
                    query=latest_user_message,
                    user_id=DEFAULT_USER_ID,
                    limit=5,
                )
            )

        except Exception:
            logger.exception(
                "Memory retrieval failed. Continuing without memory context."
            )

        # --------------------------------------------------
        # EXECUTE THE ORCHESTRATOR
        # --------------------------------------------------

        logger.info(
            "Processing chat request. Conversation ID: %s",
            conversation_id,
        )

        result = await orchestrator.handle_request_with_mcp(
            mcp_manager=mcp_manager,
            user_message=latest_user_message,
            conversation_history=conversation_history,
            rag_pipeline=rag_pipeline,
            memory_context=memory_context,
        )

        logger.info(
            "Request processed by: %s",
            result.get("agent"),
        )

        if not result.get("success"):
            return JSONResponse(
                status_code=422,
                content={
                    "success": False,
                    "conversation_id": conversation_id,
                    "agent": result.get("agent"),
                    "agent_name": result.get("agent_name"),
                    "aura_reply": result.get(
                        "response",
                        "AURA could not process your request.",
                    ),
                },
            )

        aura_reply = result["response"]

        # --------------------------------------------------
        # SAVE THE ASSISTANT RESPONSE
        # --------------------------------------------------

        memory_service.save_message(
            conversation_id=conversation_id,
            role="assistant",
            content=aura_reply,
            user_id=DEFAULT_USER_ID,
        )

        # --------------------------------------------------
        # PERIODIC LONG-TERM MEMORY EXTRACTION
        # --------------------------------------------------

        try:
            saved_messages = memory_service.get_messages(
                conversation_id=conversation_id,
                user_id=DEFAULT_USER_ID,
                limit=1000,
            )

            # Extract memories after every five user/assistant exchanges.
            if len(saved_messages) >= 10 and len(saved_messages) % 10 == 0:
                extraction_messages = [
                    {
                        "role": message["role"],
                        "content": message["content"],
                    }
                    for message in saved_messages[-10:]
                    if message["role"] in ("user", "assistant")
                ]

                memory_extraction_service.extract_and_store(
                    messages=extraction_messages,
                    user_id=DEFAULT_USER_ID,
                    source_conversation_id=conversation_id,
                )

                logger.info(
                    "Long-term memory extraction completed for %s.",
                    conversation_id,
                )

        except Exception:
            # Memory extraction must never break a successful chat response.
            logger.exception("Long-term memory extraction failed.")

        return {
            "success": True,
            "conversation_id": conversation_id,
            "agent": result.get("agent"),
            "agent_name": result.get("agent_name"),
            "aura_reply": aura_reply,
        }

    except HTTPException:
        raise

    except MemoryServiceError:
        logger.exception("Memory service failed during chat.")

        raise HTTPException(
            status_code=503,
            detail="AURA could not access conversation memory.",
        )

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
            status_code=error.status_code or 502,
            content={
                "success": False,
                "conversation_id": conversation_id,
                "agent": None,
                "agent_name": None,
                "aura_reply": message,
            },
        )

    except RAGPipelineError:
        logger.exception("RAG pipeline failed during chat.")

        return JSONResponse(
            status_code=502,
            content={
                "success": False,
                "conversation_id": conversation_id,
                "agent": "document",
                "agent_name": "Document Agent",
                "aura_reply": (
                    "AURA could not retrieve information from the "
                    "uploaded documents. Please try again later."
                ),
            },
        )

    except Exception:
        logger.exception(
            "Unexpected error while processing chat request."
        )

        return JSONResponse(
            status_code=500,
            content={
                "success": False,
                "conversation_id": conversation_id,
                "agent": None,
                "agent_name": None,
                "aura_reply": (
                    "AURA encountered an unexpected error. "
                    "Please try again later."
                ),
            },
        )

@app.post("/api/mcp/connect-test")
async def connect_test_mcp():
    try:
        await mcp_manager.connect_server(
            server_name="aura-test",
            command="python",
            args=["services/mcp/test_server.py"],
        )
        return {"message": "MCP test server connected."}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/mcp/{server_name}/tools")
async def list_mcp_tools(server_name: str):
    try:
        tools = await mcp_manager.list_tools(server_name)
        return {"server": server_name, "tools": tools}
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))


@app.post("/api/mcp/{server_name}/disconnect")
async def disconnect_mcp_server(server_name: str):
    await mcp_manager.disconnect_server(server_name)
    return {"message": f"MCP server '{server_name}' disconnected."}

@app.post("/api/mcp/{server_name}/tools/{tool_name}/execute")
async def execute_mcp_tool(
    server_name: str,
    tool_name: str,
    arguments: dict,
):
    allowed_tools = {
        "aura-test": ["calculate_total", "search_knowledge"]
    }

    if tool_name not in allowed_tools.get(server_name, []):
        raise HTTPException(status_code=403, detail="Tool not allowed.")

    try:
        result = await mcp_manager.call_tool(
            server_name,
            tool_name,
            arguments,
        )
        return {"success": True, "result": result}
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))