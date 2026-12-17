# Talk2Docs

Talk2Docs is a full-stack Retrieval-Augmented Generation (RAG) document ingestion, vector embedding, and real-time AI chat platform. It allows users to ingest content from PDFs, GitHub repositories, and websites, index them into isolated per-user vector collections, and query their knowledge base through streaming AI conversations with source citations.

---

## Table of Contents

- [Overview](#overview)
- [Features](#features)
- [Architecture](#architecture)
  - [System Overview](#system-overview)
  - [Document Ingestion Pipeline](#document-ingestion-pipeline)
  - [RAG Chat Flow](#rag-chat-flow)
  - [Data Storage](#data-storage)
- [Tech Stack](#tech-stack)
- [Project Structure](#project-structure)
- [Getting Started](#getting-started)
  - [Prerequisites](#prerequisites)
  - [1. Start Infrastructure Services](#1-start-infrastructure-services)
  - [2. Configure Environment Variables](#2-configure-environment-variables)
  - [3. Install Dependencies & Run](#3-install-dependencies--run)
- [API & WebSocket Reference](#api--websocket-reference)
- [License](#license)

---

## Overview

Talk2Docs provides a unified workspace to build and converse with a personal knowledge base:

1. **Ingest**: Upload PDF documents, point to public GitHub repositories, or provide website URLs.
2. **Embed & Store**: Documents are split into overlapping text chunks, embedded using Google Generative AI embeddings, and stored in user-scoped Qdrant vector collections, while document metadata and status are tracked in PostgreSQL.
3. **Chat with Citations**: Create persistent chat sessions and ask questions over a real-time Socket.IO connection. Relevant document chunks are retrieved via cosine similarity search and injected as context into Google Gemini models, streaming answers back to the UI along with source citations.

---

## Features

- **Multi-Source Ingestion**:
  - **PDF Files** via `PyPDFLoader`
  - **GitHub Repositories** via `GithubFileLoader`
  - **Websites** via `WebBaseLoader`
- **Asynchronous Background Processing**: Ingestion runs via FastAPI `BackgroundTasks` with live status tracking (`processing`, `completed`, `failed`) and chunk counts.
- **Per-User Vector Isolation**: Each user receives a dedicated Qdrant collection (`user_<user_id>`) using 768-dimensional vectors and cosine similarity.
- **Real-Time Streaming Chat**: Socket.IO (`/ws/socket.io`) streams assistant responses token-by-token (`message_chunk`) and persists chat history and citations in PostgreSQL.
- **Authentication & User Profiles**: JWT authentication stored in HTTP-only `access_token` cookies, bcrypt password hashing, and customizable user settings (account info, Gemini API key, and model selection).
- **Modern Frontend**: Vue 3 + TypeScript SPA featuring a Dashboard, Document Ingestion workspace, Embeddings explorer (with search, type/status filtering, and pagination), Chat interface, and Settings.

---

## Architecture

### System Overview

```mermaid
flowchart LR
    Client["Vue 3 Frontend"]
    Backend["FastAPI + Socket.IO (:8000)"]
    Postgres[("PostgreSQL (:5432)")]
    Qdrant[("Qdrant (:6333)")]
    Gemini["Google Gemini API"]

    Client -- "REST & Socket.IO" --> Backend
    Backend -- "Users, Docs & Chats" --> Postgres
    Backend -- "Vector Search & Upsert" --> Qdrant
    Backend -- "Embeddings & Chat LLM" --> Gemini
```

- **Frontend (`frontend/`)**: Vue 3 + TypeScript SPA using Axios/TanStack Query for REST calls (`/api/*`) and `socket.io-client` (`/ws/socket.io`) for streaming chat, authenticated via HTTP-only `access_token` cookies.
- **Backend (`backend/`)**: FastAPI application serving REST endpoints and a mounted `python-socketio` ASGI server, using `BackgroundTasks` for async ingestion and LangChain for RAG orchestration.
- **PostgreSQL + pgAdmin**: Stores users, profiles/API keys, document metadata & ingestion status, chat sessions, and messages with citations.
- **Qdrant**: Stores 768-dimensional cosine vectors in isolated per-user collections (`user_<user_id>`).
- **Google Gemini**: Generates document/query embeddings and streams chat completions.

### Document Ingestion Pipeline

```mermaid
flowchart LR
    Source["PDF / GitHub / Website"] --> API["FastAPI BackgroundTask"]
    API --> Load["Load & Chunk (1000 / 200)"]
    Load --> Embed["Gemini Embeddings (768-dim)"]
    Embed --> Store[("Qdrant (user_<user_id>)")]
    API -. "Status & chunk_count" .-> DB[("PostgreSQL")]
```

1. Clients submit a document file (`/api/documents/ingest-file`), GitHub repo (`/api/documents/ingest-github`), or URL (`/api/documents/ingest-website`).
2. A `Document` row is created in PostgreSQL with `status="processing"` and processed asynchronously via `PyPDFLoader`, `GithubFileLoader`, or `WebBaseLoader`.
3. Extracted text is split with `RecursiveCharacterTextSplitter` (`chunk_size=1000`, `chunk_overlap=200`), embedded via `GoogleGenerativeAIEmbeddings`, and upserted to Qdrant before marking the document `completed` (or `failed`).

### RAG Chat Flow

```mermaid
sequenceDiagram
    participant UI as Vue Chat UI
    participant API as FastAPI + Socket.IO
    participant DB as Postgres & Qdrant
    participant LLM as Google Gemini

    UI->>API: send_message (session_id, message)
    API->>DB: Save user message & load history
    API-->>UI: message_saved
    API->>DB: Similarity search in Qdrant (k=5)
    DB-->>API: Relevant chunks & citations
    API->>LLM: Stream prompt (history + context)
    LLM-->>API: Token chunks
    API-->>UI: message_chunk (streamed)
    API->>DB: Save assistant reply & citations
    API-->>UI: message_done
```

### Data Storage

| Store | Purpose | Schema / Structure |
| --- | --- | --- |
| **PostgreSQL** | Relational state (`backend/app/models/orm.py`) | `users`, `profiles` (API keys, model prefs), `documents` (status, `chunk_count`), `sessions`, `chats` (content, `citations`) |
| **Qdrant** | Vector index (`backend/app/services/llm/vector_store.py`) | Per-user collection `user_<user_id>` (or model-scoped `user_<user_id>_<provider>_<model>`), cosine vectors with `doc_id`, `source_name`, and `chunk_index` payloads |

---

## Tech Stack

| Layer | Technologies |
| --- | --- |
| **Frontend** | Vue 3, TypeScript, Vite, Vue Router, TanStack Vue Query, Tailwind CSS, shadcn-vue / Reka UI / Radix Vue, Axios, `socket.io-client`, Zod, Lucide Icons |
| **Backend** | Python 3.14+, FastAPI, Uvicorn, `python-socketio`, SQLAlchemy, Pydantic & Pydantic Settings, `python-jose`, `passlib` / `bcrypt` |
| **AI & Ingestion** | LangChain (`langchain`, `langchain-community`, `langchain-google-genai`, `langchain-qdrant`), Google Gemini, `pypdf`, `beautifulsoup4` |
| **Databases & Infra** | PostgreSQL, Qdrant, pgAdmin, Docker Compose, `uv` |

---

## Project Structure

```text
talk2docs/
├── docker-compose.yml              # PostgreSQL, pgAdmin, and Qdrant services
├── start_all.sh                    # Helper script to start backend and frontend servers
├── LICENSE                         # MIT License
├── README.md
├── backend/
│   ├── pyproject.toml              # Python dependencies and project metadata
│   ├── uv.lock
│   └── app/
│       ├── main.py                 # FastAPI & Socket.IO ASGI entrypoint & lifespan
│       ├── api/
│       │   ├── __init__.py         # Aggregates api_router (/api)
│       │   ├── auth.py             # Auth (register/login/logout), providers, and profile endpoints
│       │   ├── documents.py        # Document ingestion, listing, and deletion endpoints
│       │   └── sessions.py         # Chat session CRUD and message history endpoints
│       ├── core/
│       │   ├── config.py           # Pydantic environment configuration
│       │   ├── security.py         # JWT creation/verification and bcrypt helpers
│       │   └── socket.py           # Socket.IO server instance and cookie auth extraction
│       ├── db/
│       │   ├── database.py         # SQLAlchemy 2.0 engine, DeclarativeBase, session, init_db()
│       │   └── qdrant.py           # Global QdrantClient instance
│       ├── events/
│       │   └── chat.py             # Socket.IO connect/disconnect/send_message handlers
│       ├── models/
│       │   └── orm.py              # SQLAlchemy ORM models
│       ├── schemas/
│       │   ├── auth.py             # Auth and profile Pydantic schemas
│       │   ├── document.py         # Document ingestion Pydantic schemas
│       │   └── session.py          # Chat session Pydantic schemas
│       └── services/
│           ├── ingestion.py        # PDF, GitHub, and website ingestion processors
│           └── llm/
│               ├── catalog.py      # Multi-provider chat & embedding catalogs and key resolution
│               ├── client.py       # Chat & embedding model factories and async streaming
│               └── vector_store.py # Qdrant collection management, upsert, search, delete
└── frontend/
    ├── package.json
    ├── vite.config.ts
    └── src/
        ├── api/                    # Axios client and TanStack Query hooks (auth, chat, ingestion)
        ├── components/             # UI primitives and feature components
        ├── composables/            # useSocketChat.ts, useTheme.ts
        ├── views/                  # Login, MainLayout, Dashboard, ChatInterface, Ingest, Embeddings, Settings
        ├── router.ts               # Vue Router routes (/login, /secure/*)
        └── types/                  # TypeScript types & Zod schemas
```

---

## Getting Started

### Prerequisites

- **Docker & Docker Compose** (for PostgreSQL, Qdrant, and pgAdmin)
- **Python >= 3.14** and **[uv](https://docs.astral.sh/uv/)**
- **Node.js & npm**
- A **Google Gemini API Key**

### 1. Start Infrastructure Services

Create the root `.env` file for PostgreSQL and pgAdmin credentials, then start PostgreSQL (`5432`), Qdrant (`6333`), and pgAdmin (`8080`) using Docker Compose:

```bash
cp .env.example .env
docker compose up -d
```

Database tables are automatically created on backend startup via `init_db()` in `backend/app/main.py`.

### 2. Configure Environment Variables

Copy the example environment files and fill in your values:

```bash
cp backend/.env.example backend/.env
cp frontend/.env.example frontend/.env
```

`backend/.env` (`backend/app/core/config.py`):

```env
DATABASE_URL=postgresql://<USERNAME>:<PASSWORD>@localhost:5432/<DATABASE_NAME>
QDRANT_URL=<QDRANT_URL>
SECRET_KEY=<YOUR_SECRET_KEY>
ALGORITHM=<ALGORITHM>
ACCESS_TOKEN_EXPIRE_MINUTES=<EXPIRY_TIME>
```

`frontend/.env`:

```env
VITE_API_URL=<BACKEND_API_URL>
```

### 3. Install Dependencies & Run

**Backend:**

```bash
cd backend
uv sync
uv run app/main.py
```

The backend API and Socket.IO server run at `http://127.0.0.1:8000`.

**Frontend:**

```bash
cd frontend
npm install
npm run dev
```

Or launch both together from the repository root after dependencies are installed:

```bash
./start_all.sh
```

---

## API & WebSocket Reference

### REST Endpoints (`/api`)

- **Auth & Profile** (`backend/app/api/auth.py`)
  - `POST /api/auth/register` — Register a user and set `access_token` cookie
  - `POST /api/auth/login` — Authenticate and set `access_token` cookie
  - `POST /api/auth/logout` — Clear `access_token` cookie
  - `GET /api/auth/providers` — List supported chat LLM providers and models
  - `GET /api/auth/embedding-providers` — List supported embedding providers and models
  - `GET /api/auth/me` — Get current user and profile
  - `PUT /api/auth/profile` — Update preferences, `models_config`, and `api_keys`
  - `DELETE /api/auth/me` — Delete the current user account
- **Documents** (`backend/app/api/documents.py`)
  - `POST /api/documents/ingest-file` — Upload a document (`.pdf`, `.csv`, `.txt`, `.md`, `.docx`) for background ingestion
  - `POST /api/documents/ingest-github` — Ingest a GitHub repository
  - `POST /api/documents/ingest-website` — Scrape and ingest a website URL
  - `GET /api/documents` — List user documents and ingestion status
  - `DELETE /api/documents/{doc_id}` — Delete document record and its Qdrant vectors
- **Sessions & Chats** (`backend/app/api/sessions.py`)
  - `GET /api/sessions` — List chat sessions
  - `POST /api/sessions` — Create a new chat session
  - `PATCH /api/sessions/{session_id}` — Rename, archive, or unarchive a chat session
  - `GET /api/sessions/{session_id}/chats` — Fetch messages for a session
  - `DELETE /api/sessions/{session_id}` — Delete a session and its messages

### Socket.IO Events (`/ws/socket.io`)

- **Client → Server**: `send_message` (`{ session_id, message }`)
- **Server → Client**:
  - `message_saved` — Persisted user message object
  - `message_chunk` — Streamed assistant text (`{ chunk }`)
  - `message_done` — Final persisted assistant message with `citations`
  - `message_error` — Error payload (`{ message }`)

---

## License

This project is licensed under the MIT License — see the [LICENSE](LICENSE) file for details.
