# Talk2Docs

Talk2Docs is a full-stack Retrieval-Augmented Generation (RAG) document ingestion, vector embedding, and real-time AI chat platform. It allows users to ingest documents (`.pdf`, `.csv`, `.txt`, `.md`, `.docx`), public or private GitHub repositories, and website URLs, index them into isolated Qdrant vector collections, and query their knowledge base through streaming AI conversations with interactive citations and usage analytics.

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

Talk2Docs provides a multi-provider workspace to build, scope, and converse with a personal knowledge base:

1. **Ingest**: Upload `.pdf`, `.csv`, `.txt`, `.md`, or `.docx` files, clone public or private GitHub repositories (with per-request Personal Access Token support for private repos), or scrape website URLs.
2. **Embed & Store**: Documents are split into overlapping text chunks (`RecursiveCharacterTextSplitter`), embedded with your configured embedding provider (Google Gemini, OpenAI, or local Ollama), and upserted in rate-limit-resilient batches into user- and model-scoped Qdrant collections while PostgreSQL tracks status and chunk counts.
3. **Chat with Interactive Citations**: Create persistent sessions and stream responses in real time over Socket.IO, switch chat models on the fly, scope retrieval to specific sources via `@mention` or filter picker, render sanitized Markdown & syntax-highlighted code blocks, inspect full source chunks in a slide-over Citation Drawer, and monitor token usage and latency on the Dashboard.

---

## Features

- **Multi-Source & Multi-Format Ingestion**:
  - **Document Files** (`.pdf`, `.csv`, `.txt`, `.md`, `.docx`) parsed via built-in LangChain loaders (`PyPDFLoader`, `CSVLoader`, `TextLoader`, `Docx2txtLoader`).
  - **GitHub Repositories** downloaded in a single archive request (`_fetch_github_repo_sections`) with automatic default-branch fallback (`main` / `master` / `HEAD`), binary/ignored-directory filtering, per-file `file_path` metadata, `include_docs` toggle, and a **Public / Private** visibility selector with one-time Personal Access Token input for private repositories.
  - **Websites** scraped via `WebBaseLoader`.
- **Resilient Background Indexing**: Ingestion runs asynchronously via FastAPI `BackgroundTasks` with live status polling (`processing`, `completed`, `failed`), automatic `429` rate-limit retry/backoff during embedding batches, and partial-vector rollback on failure.
- **Multi-Provider AI & User-Configured Keys**:
  - **Chat LLMs**: Google Gemini, OpenAI, and Anthropic — switchable in Settings or directly from the chat composer.
  - **Embeddings**: Google Gemini (`768`-dim), OpenAI (`1536`/`3072`-dim), and local Ollama (`nomic-embed-text`, `mxbai-embed-large`, `all-minilm`) without requiring an API key for local Ollama.
  - Explicit per-user configuration stored in `profiles` (no hardcoded default model or global API key fallback).
- **Rich Real-Time Chat Workspace**:
  - Streaming replies over Socket.IO (`/ws/socket.io`) with sanitized GFM Markdown (`marked` + `highlight.js` + `DOMPurify`), tables, syntax-highlighted code blocks, and one-click **Copy** buttons.
  - **Source-Scoped Retrieval**: Filter Qdrant similarity search by `doc_id` using inline `@mention` autocomplete or the composer's source filter picker.
  - **Collapsible Citations & Citation Drawer**: Citations collapse cleanly below replies and open a right-side drawer showing the full chunk text, similarity score, chunk index, and exact file path.
  - **Conversation Management**: Sidebar search filtering, **Active / Archived** tabs, inline title renaming, archiving/deletion, and **Export as Markdown** (`.md`).
- **Workspace & Usage Analytics Dashboard**:
  - Interactive charts for daily document/chat activity, source types, chunk distribution, and **Token Usage & Latency Analytics** (prompt/completion tokens and average/P95 response times across days and sessions).
- **Authentication & User Profiles**: JWT authentication stored in HTTP-only `access_token` cookies, bcrypt password hashing, account profile editing, and full account deletion.

---

## Architecture

### System Overview

```mermaid
flowchart LR
    Client["Vue 3 Frontend"]
    Backend["FastAPI + Socket.IO (:8000)"]
    Postgres[("PostgreSQL (:5432)")]
    Qdrant[("Qdrant (:6333)")]
    Providers["LLM & Embedding Providers (Gemini / OpenAI / Anthropic / Ollama)"]

    Client -- "REST & Socket.IO" --> Backend
    Backend -- "Users, Docs, Chats & Metrics" --> Postgres
    Backend -- "Vector Search & Upsert" --> Qdrant
    Backend -- "Embeddings & Streaming Chat" --> Providers
```

- **Frontend (`frontend/`)**: Vue 3 + TypeScript SPA using Axios/TanStack Query for REST calls (`/api/*`) and `socket.io-client` (`/ws/socket.io`) for streaming chat, authenticated via HTTP-only `access_token` cookies.
- **Backend (`backend/`)**: FastAPI application serving REST endpoints and a mounted `python-socketio` ASGI server, using `BackgroundTasks` for async ingestion and LangChain for RAG orchestration.
- **PostgreSQL + pgAdmin**: Stores users, profiles (`models_config`, `api_keys`), document metadata & status, chat sessions, messages, citations, and per-turn token/latency metrics.
- **Qdrant**: Stores cosine similarity vectors in isolated per-user / per-embedding-model collections.

### Document Ingestion Pipeline

```mermaid
flowchart LR
    Source["Files (.pdf, .csv, .txt, .md, .docx) / GitHub / URL"] --> API["FastAPI BackgroundTask"]
    API --> Extract["LangChain Loaders / GitHub Zipball"]
    Extract --> Split["RecursiveCharacterTextSplitter (1000 / 200)"]
    Split --> Embed["Batched Embeddings + 429 Retry (Gemini / OpenAI / Ollama)"]
    Embed --> Store[("Qdrant Collection")]
    API -. "Status & chunk_count" .-> DB[("PostgreSQL")]
```

1. Clients submit a file (`/api/documents/ingest-file`), GitHub repo (`/api/documents/ingest-github`), or website (`/api/documents/ingest-website`).
2. A `Document` row is created in PostgreSQL with `status="processing"` and processed in a background task.
3. Text is extracted via `PyPDFLoader`, `CSVLoader`, `TextLoader`, `Docx2txtLoader`, `WebBaseLoader`, or `_fetch_github_repo_sections`, split into `1000`-char chunks (`200`-char overlap), embedded in batches of `50` with automatic rate-limit retry, and upserted into Qdrant before marking the document `completed` (or cleaning up partial vectors and marking `failed`).

### RAG Chat Flow

```mermaid
sequenceDiagram
    participant UI as Vue Chat UI
    participant API as FastAPI + Socket.IO
    participant DB as Postgres & Qdrant
    participant LLM as Configured Chat LLM

    UI->>API: send_message (session_id, message, model?, doc_ids?)
    API->>DB: Save user message & load history
    API-->>UI: message_saved
    API->>DB: Similarity search in Qdrant (k=5, optional doc_id filter)
    DB-->>API: Relevant chunks & metadata
    API->>LLM: Stream prompt (history + numbered excerpts)
    LLM-->>API: Token chunks & usage_metadata
    API-->>UI: message_chunk (streamed)
    API->>DB: Save assistant reply, citations, tokens & latency_ms
    API-->>UI: message_done
```

### Data Storage

| Store | Purpose | Schema / Structure |
| --- | --- | --- |
| **PostgreSQL** | Relational state (`backend/app/models/orm.py`) | `users`, `profiles` (`models_config`, `api_keys`), `documents` (`status`, `chunk_count`), `sessions` (`title`, `archived`), `chats` (`content`, `citations`, `prompt_tokens`, `completion_tokens`, `total_tokens`, `latency_ms`, `model`, `provider`) |
| **Qdrant** | Vector index (`backend/app/services/llm/vector_store.py`) | Collection `user_<user_id>` (for `google` + `gemini-embedding-001`) or `user_<user_id>_<provider>_<model>`, cosine vectors with `doc_id`, `source_name`, `source_type`, `file_path`, `chunk_index`, and `total_chunks` payloads |

---

## Tech Stack

| Layer | Technologies |
| --- | --- |
| **Frontend** | Vue 3, TypeScript, Vite, Vue Router, TanStack Vue Query, Tailwind CSS, shadcn-vue / Reka UI / Radix Vue, Axios, `socket.io-client`, Zod, Lucide Icons, `marked`, `highlight.js`, `dompurify` |
| **Backend** | Python 3.14+, FastAPI, Uvicorn, `python-socketio`, SQLAlchemy, Pydantic & Pydantic Settings, `python-jose`, `bcrypt`, `httpx` |
| **AI & Ingestion** | LangChain (`langchain`, `langchain-community`, `langchain-google-genai`, `langchain-openai`, `langchain-anthropic`, `langchain-qdrant`), `pypdf`, `docx2txt`, `beautifulsoup4` |
| **Databases & Infra** | PostgreSQL, Qdrant, pgAdmin, Docker Compose, `uv` |

---

## Project Structure

```text
talk2docs/
├── .env.example                    # Docker Compose PostgreSQL & pgAdmin env template
├── docker-compose.yml              # PostgreSQL, pgAdmin, and Qdrant services
├── start_all.sh                    # Helper script to start backend and frontend servers
├── LICENSE                         # MIT License
├── README.md
├── backend/
│   ├── pyproject.toml              # Python dependencies and project metadata
│   ├── uv.lock
│   ├── .env.example                # Backend runtime env template
│   └── app/
│       ├── main.py                 # FastAPI & Socket.IO ASGI entrypoint & lifespan
│       ├── api/
│       │   ├── __init__.py         # Aggregates api_router (/api)
│       │   ├── auth.py             # Auth (register/login/logout), providers, and profile endpoints
│       │   ├── documents.py        # Document ingestion, listing, and deletion endpoints
│       │   └── sessions.py         # Chat sessions, history, and usage analytics endpoints
│       ├── core/
│       │   ├── config.py           # Pydantic environment configuration
│       │   ├── security.py         # JWT creation/verification and bcrypt helpers
│       │   └── socket.py           # Socket.IO server instance and cookie auth extraction
│       ├── db/
│       │   ├── database.py         # SQLAlchemy engine, DeclarativeBase, session, init_db()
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
│           ├── ingestion.py        # File, GitHub, and website ingestion processors
│           └── llm/
│               ├── catalog.py      # Multi-provider chat & embedding catalogs and key resolution
│               ├── client.py       # Chat & embedding model factories and async streaming
│               └── vector_store.py # Qdrant collection management, batched upsert, search, delete
└── frontend/
    ├── package.json
    ├── vite.config.ts
    ├── .env.example                # Frontend Vite env template
    ├── public/
    │   └── favicon.svg
    └── src/
        ├── api/                    # Axios client and TanStack Query hooks (auth, chat, ingestion)
        ├── components/             # UI primitives, auth, chat, dashboard, ingest, embeddings, settings
        ├── composables/            # useSocketChat.ts, useTheme.ts
        ├── lib/                    # llmProviders.ts, markdown.ts, utils.ts
        ├── views/                  # Login, MainLayout, Dashboard, ChatInterface, Ingest, Embeddings, Settings
        ├── router.ts               # Vue Router routes (/login, /signup, /secure/*)
        └── types/                  # TypeScript types & Zod schemas
```

---

## Getting Started

### Prerequisites

- **Docker & Docker Compose** (for PostgreSQL, Qdrant, and pgAdmin)
- **Python >= 3.14** and **[uv](https://docs.astral.sh/uv/)**
- **Node.js & npm**
- At least one configured **Chat LLM** provider key (Google Gemini, OpenAI, or Anthropic) and **Embedding** provider (Google Gemini, OpenAI, or a local Ollama instance) configured in **Settings** after signing in.

### 1. Start Infrastructure Services

Create the root `.env` file for PostgreSQL and pgAdmin credentials, then start PostgreSQL (`5432`), Qdrant (`6333`), and pgAdmin (`8080`) using Docker Compose:

```bash
cp .env.example .env
docker compose up -d
```

Database tables and metric columns are automatically created on backend startup via `init_db()` in `backend/app/main.py`.

### 2. Configure Environment Variables

Copy the example environment files and fill in your values:

```bash
cp backend/.env.example backend/.env
cp frontend/.env.example frontend/.env
```

`backend/.env` (`backend/app/core/config.py`):

```env
DATABASE_URL=postgresql://<USERNAME>:<PASSWORD>@localhost:5432/<DATABASE_NAME>
QDRANT_URL=http://localhost:6333
SECRET_KEY=<YOUR_SECRET_KEY>
ALGORITHM=HS256
ACCESS_TOKEN_EXPIRE_MINUTES=30060
```

`frontend/.env`:

```env
VITE_API_URL=http://127.0.0.1:8000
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
  - `POST /api/documents/ingest-github` — Ingest a public or private GitHub repository (`repo_url`, `branch`, `include_docs`, `visibility`, `access_token`)
  - `POST /api/documents/ingest-website` — Scrape and ingest a website URL
  - `GET /api/documents` — List user documents and ingestion status
  - `DELETE /api/documents/{doc_id}` — Delete document record and its Qdrant vectors
- **Sessions, Chats & Analytics** (`backend/app/api/sessions.py`)
  - `GET /api/sessions` — List chat sessions
  - `POST /api/sessions` — Create a new chat session
  - `PATCH /api/sessions/{session_id}` — Rename, archive, or unarchive a chat session
  - `GET /api/sessions/{session_id}/chats` — Fetch messages for a session (including citations, token counts, and latency)
  - `DELETE /api/sessions/{session_id}` — Delete a session and its messages
  - `GET /api/analytics/usage` — Aggregate token usage and response latency metrics (`summary`, `daily`, `sessions`)

### Socket.IO Events (`/ws/socket.io`)

- **Client → Server**: `send_message` (`{ session_id, message, provider?, model?, doc_ids? }`)
- **Server → Client**:
  - `message_saved` — Persisted user message object
  - `message_chunk` — Streamed assistant text (`{ chunk }`)
  - `message_done` — Final persisted assistant message with `citations`, token counts, and `latency_ms`
  - `message_error` — Error payload (`{ message }`)

---

## License

This project is licensed under the MIT License — see the [LICENSE](LICENSE) file for details.
