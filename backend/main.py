
import logging

from dotenv import load_dotenv
from fastapi import (
    FastAPI,
    HTTPException,
    UploadFile,
    File,
    Depends,
    Path,
)
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field

from agents.orchestrator import Orchestrator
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


# --------------------------------------------------
# INITIALIZATION
# --------------------------------------------------

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("aura")

load_dotenv()

app = FastAPI(
    title="AURA API",
    description="Backend API for the AURA Advanced Autonomous AI Platform",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# --------------------------------------------------
# REQUEST SCHEMAS
# --------------------------------------------------

class ChatMessage(BaseModel):
    message: str
    role: str


class ChatRequest(BaseModel):
    messages: list[ChatMessage] = Field(min_length=1)


class DocumentQuestionRequest(BaseModel):
    question: str = Field(min_length=1, max_length=5000)
    conversation_context: str | None = None


# --------------------------------------------------
# APPLICATION SERVICES
# --------------------------------------------------

orchestrator = Orchestrator()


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
        # 1. Verify that the document exists.
        document = document_service.vector_storage_service.get_document(
            document_id
        )

        if document is None:
            raise HTTPException(
                status_code=404,
                detail="Document not found.",
            )

        # 2. Execute the RAG pipeline.
        result = rag_pipeline.answer_question(
            question=request.question,
            conversation_context=request.conversation_context,
            document_id=document_id,
        )

        logger.info(
            "Document question answered. Document ID: %s",
            document_id,
        )

        # 3. Return the answer and source references.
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
# MULTI-AGENT CHAT ENDPOINT
# --------------------------------------------------

@app.post("/api/chat")
def chat(request: ChatRequest):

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

    user_message = request.messages[latest_user_index].message

    if not user_message.strip():
        raise HTTPException(
            status_code=422,
            detail="User message cannot be empty.",
        )

    conversation_history = [
        message.model_dump()
        for message in request.messages[:latest_user_index]
    ]

    logger.info("Received user request.")

    try:
        result = orchestrator.handle_request(
            user_message=user_message,
            conversation_history=conversation_history,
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
                    "agent": result.get("agent"),
                    "agent_name": result.get("agent_name"),
                    "aura_reply": result.get(
                        "response",
                        "AURA could not process your request.",
                    ),
                },
            )

        return {
            "success": True,
            "agent": result.get("agent"),
            "agent_name": result.get("agent_name"),
            "aura_reply": result["response"],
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
            status_code=error.status_code or 502,
            content={
                "success": False,
                "agent": None,
                "agent_name": None,
                "aura_reply": message,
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
                "agent": None,
                "agent_name": None,
                "aura_reply": (
                    "AURA encountered an unexpected error. "
                    "Please try again later."
                ),
            },
        )
