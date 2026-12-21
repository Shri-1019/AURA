# AURA
Multi-Agent Generative AI Companion – A full-stack AI application with conversational AI, RAG-based document Q&amp;A and specialised AI agents.

# AURA – Advanced Autonomous AI Platform

AURA is a full-stack, multi-agent Generative AI companion designed to provide conversational assistance, document-based question answering, persistent memory, and specialised AI workflows.

## Features

- **Conversational AI:** Interact with AURA through a conversational interface powered by Google Gemini.
- **Multi-Agent Architecture:** Uses specialised agents to handle different types of user requests.
- **Research Agent:** Generates structured research responses and plans.
- **Document Agent:** Uploads documents, retrieves relevant information, and answers questions using Retrieval-Augmented Generation (RAG).
- **Task Assistant:** Creates plans, breaks down complex tasks, and prioritises activities.
- **RAG Pipeline:** Processes documents, generates embeddings, retrieves relevant chunks, and provides source citations.
- **Persistent Memory:** Retains relevant information across conversations to support continuity.
- **Conversation History:** Maintains conversations for later access.
- **Knowledge Base:** Uploads and manages documents used for retrieval.
- **Monitoring:** Provides execution metrics through the backend API.

## Technology Stack

### Backend
- Python
- FastAPI
- Google Gemini API
- PostgreSQL
- pgvector
- Psycopg
- Pytest

### Frontend
- React 19
- TypeScript
- Vite
- React Markdown
- Remark GFM

## Project Structure

```text
AURA/
│
├── backend/
│   ├── agents/
│   ├── backend/
│   ├── evaluation/
│   ├── schemas/
│   ├── services/
│   │   └── rag/
│   ├── tests/
│   ├── test_documents/
│   ├── main.py
│   ├── requirements.txt
│   └── .env
│
├── frontend/
│   ├── public/
│   ├── src/
│   ├── package.json
│   └── vite.config.ts
│
├── .github/
├── .gitignore
└── README.md
```

## Prerequisites

- Python installed
- Node.js and npm
- PostgreSQL database with the pgvector extension
- Google Gemini API key

## Installation and Setup

### 1. Clone the repository

```bash
git clone https://github.com/Shri-1019/AURA.git
cd AURA
```

### 2. Backend Setup

Navigate to the backend directory:

```bash
cd backend
```

Create and activate a virtual environment:

```bash
python -m venv venv
```

Windows PowerShell:

```powershell
.\venv\Scripts\Activate.ps1
```

Install dependencies:

```bash
pip install -r requirements.txt
```

### 3. Environment Configuration

Create a `.env` file inside the `backend` directory.

Configure the following variables:

```env
GEMINI_API_KEY=your_gemini_api_key

DB_HOST=localhost
DB_NAME=your_database_name
DB_USER=your_database_user
DB_PASSWORD=your_database_password
DB_PORT=5432
```

Replace the example values with your own credentials.

Ensure PostgreSQL and pgvector are configured according to the project's database requirements.

**Important:** Never commit `.env` files or expose API keys and database credentials.

### 4. Start the Backend

From the `backend` directory:

```bash
uvicorn main:app --reload
```

Backend URL:

```text
http://127.0.0.1:8000
```

Interactive API documentation:

```text
http://127.0.0.1:8000/docs
```

### 5. Frontend Setup

Open a separate terminal:

```bash
cd frontend
```

Install dependencies:

```bash
npm install
```

Start the development server:

```bash
npm run dev
```

Frontend URL:

```text
http://localhost:5173
```

## API Overview

| Endpoint | Description |
|---|---|
| `GET /` | Check backend status |
| `GET /api/metrics` | Retrieve execution metrics |
| `POST /api/chat` | Process conversational requests |
| `POST /api/documents/upload` | Upload and process documents |
| `GET /api/documents` | Retrieve uploaded documents |
| `POST /api/documents/{document_id}/ask` | Ask questions about a specific document |
| `POST /api/agents/{agent_name}/run` | Execute a specialised agent |

Additional endpoint details are available through the Swagger documentation at `/docs`.

## Testing

### Backend Tests

Navigate to the backend directory and activate the virtual environment.

Run the complete test suite:

```bash
pytest tests -v
```

Run tests quietly:

```bash
pytest tests -q
```

### Frontend Build

Navigate to the frontend directory:

```bash
npm run build
```

Run lint checks:

```bash
npm run lint
```

## Validation Results

The project has undergone backend and frontend validation.

- Backend test suite: 235 tests passed.
- Frontend production build: Successfully completed.
- Conversational AI: Tested.
- Persistent conversation history: Tested.
- Long-term memory retrieval: Tested.
- Document upload and RAG question answering: Tested.
- Source citations: Tested.
- Research Agent: Tested.
- Document Agent: Tested.
- Task Assistant: Tested across planning, task breakdown, and prioritisation.

## Repository

GitHub: https://github.com/Shri-1019/AURA

## Project Status

AURA has completed its core application development and functional validation. Further improvements can include deployment, expanded agent capabilities, performance optimisation, and additional security testing.