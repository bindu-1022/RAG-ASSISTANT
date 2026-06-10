# Production-Ready RAG Application Implementation Plan

This document outlines the detailed design and implementation plan for a production-grade Retrieval-Augmented Generation (RAG) system. The application features a FastAPI backend with clean modular architecture, a hybrid retrieval and reranking pipeline combining LangChain and LlamaIndex, JWT-based user authentication, and a stunning React frontend utilizing a premium glassmorphic dark theme.

## Architecture Overview

```mermaid
graph TD
    Client[React Frontend] -->|HTTP/SSE| API[FastAPI Backend]
    API --> Auth[Auth Service]
    API --> DocSvc[Document Service]
    API --> ChatSvc[Chat & RAG Service]
    
    DocSvc -->|Parser/Chunker| Parser[LlamaIndex SentenceParser]
    Parser -->|Embeddings| Emb[OpenAI text-embedding-3-small]
    Emb -->|Store| DB[(Chroma Vector DB)]
    
    ChatSvc -->|Hybrid Retrieve| ChromaRetriever[Chroma Semantic Search]
    ChatSvc -->|Hybrid Retrieve| BM25[BM25 Keyword Search]
    ChromaRetriever & BM25 -->|Merge| RRF[Reciprocal Rank Fusion]
    RRF -->|Rerank| Reranker[Flashrank Rerank]
    Reranker -->|Context + Query| LLM[OpenAI GPT-4o / GPT-4]
    LLM -->|Streamed Response| Client
    
    DB_SQL[(SQLite Metadata Store)] <--> DocSvc & ChatSvc & Auth
```

---

## Technical Architecture & Folder Structure

```
RAG_Project/
├── backend/
│   ├── app/
│   │   ├── __init__.py
│   │   ├── main.py                     # App initialization, CORS, Middleware
│   │   ├── config.py                   # Environment configuration (Pydantic settings)
│   │   ├── api/
│   │   │   ├── __init__.py
│   │   │   ├── deps.py                 # Dependency injections (Auth, DB session, RAG engine)
│   │   │   ├── router.py               # Main router
│   │   │   └── endpoints/
│   │   │       ├── auth.py             # User signup, login, profile
│   │   │       ├── document.py         # Upload, list, process, delete docs
│   │   │       ├── rag.py              # Ask, stream-ask endpoints
│   │   │       └── history.py          # Session and message history
│   │   ├── models/
│   │   │   ├── __init__.py
│   │   │   ├── schemas.py              # Pydantic schemas (requests/responses)
│   │   │   └── database.py             # SQL database models (User, Document, ChatSession, ChatMessage)
│   │   ├── services/
│   │   │   ├── __init__.py
│   │   │   ├── document_service.py     # Handle document uploads, indexing logic
│   │   │   ├── rag_service.py          # Hybrid retrieval, RRF, Flashrank, LangChain LLM execution
│   │   │   ├── chat_service.py         # Session management, conversation history SQLite operations
│   │   │   └── llm_service.py          # GPT-4o wrappers, semantic caching
│   │   ├── embeddings/
│   │   │   ├── __init__.py
│   │   │   └── embedding_manager.py    # OpenAI Embedding wrapper
│   │   ├── prompts/
│   │   │   ├── __init__.py
│   │   │   └── rag_prompts.py          # Core prompts with strict grounding & formatting instructions
│   │   ├── vectorstore/
│   │   │   ├── __init__.py
│   │   │   └── vector_manager.py       # Chroma database connection & management
│   │   └── utils/
│   │       ├── __init__.py
│   │       ├── parser.py               # Text/PDF/Docx parsers
│   │       ├── chunker.py              # Paragraph/Sentence chunking wrappers
│   │       └── logger.py               # Custom structured logs
│   ├── tests/
│   │   ├── __init__.py
│   │   ├── test_ingestion.py
│   │   └── test_rag.py
│   ├── .env.example
│   ├── Dockerfile
│   └── requirements.txt
├── frontend/
│   ├── public/
│   ├── src/
│   │   ├── components/
│   │   │   ├── Sidebar.jsx             # Chat session sidebar & Document lists
│   │   │   ├── ChatWindow.jsx          # Chat message window (Markdown + citations)
│   │   │   ├── DocumentManager.jsx     # Upload, status tracking, delete UI
│   │   │   └── AuthCard.jsx            # Sleek login/register forms
│   │   ├── utils/
│   │   │   └── api.js                  # Axios client, auth interceptors
│   │   ├── App.jsx
│   │   ├── index.css                   # Custom glassmorphic styles
│   │   └── main.jsx
│   ├── index.html
│   ├── vite.config.js
│   ├── package.json
│   └── Dockerfile
├── docker-compose.yml
└── README.md
```

---

## Detailed RAG Pipeline Specification

1. **Ingestion & Advanced Chunking**:
   * Supported Types: `.pdf`, `.docx`, `.txt`, `.md`.
   * Parsing: Use standard Python parsers (`pypdf` for PDF, `docx` for Word, text extraction for Markdown/Text).
   * Chunking: Use **LlamaIndex's `SentenceWindowNodeParser`** or a hybrid chunker that splits text into sentences/paragraphs (e.g., chunk size 500 characters, overlap 100 characters) and maintains parent-child relationship metadata. We will embed metadata like: `document_id`, `filename`, `page_number` (PDFs only), `chunk_index`, and `ingested_at`.
   * Embedding: Compute 1536-dimensional embeddings using OpenAI's `text-embedding-3-small` (or `text-embedding-ada-002`).

2. **Hybrid Retrieval (Keyword + Semantic)**:
   * **Semantic Path**: Run a cosine similarity search on the Chroma Vector Database with top-K candidates (e.g., $K=10$).
   * **Keyword Path**: Run a BM25 keyword search on all chunks loaded in memory or via index (using LangChain's `BM25Retriever`) to get top-K candidates.
   * **Fusion**: Apply Reciprocal Rank Fusion (RRF) to merge and score search results from both lists.
   * **Reranking**: Use **Flashrank** (`ms-marco-MiniLM-L-12-v2`) to compute relevance scores for the top merged documents and down-select to the final top-N chunks (e.g., $N=4$) to fit the LLM context window efficiently.

3. **Grounded Answer Generation**:
   * LLM: GPT-4o (configurable to GPT-4).
   * Prompting: Inject custom instructions requiring the LLM to base answers **strictly** on the provided context, avoid hallucinated facts, and output references to source chunks in the text using markdown format `[source_filename, page X]` or indices `[1]`, `[2]`.
   * Citations: Parse citations and return them alongside the answer as a structured payload.
   * Streaming: Implement server-sent events (SSE) for real-time text rendering.

4. **Memory and Cache**:
   * Chat History: Saved to SQLite (backed by SQLAlchemy).
   * Semantic Caching: Optional Redis-based cache or local cache that stores query embedding similarity results to instantly answer repeated/similar questions.

---

## API Routes Specification

### 1. Authentication
* `POST /api/auth/register` - Create user account
* `POST /api/auth/token` - Authenticate & obtain JWT
* `GET /api/auth/me` - Retrieve current user profile

### 2. Document Management
* `POST /api/documents/upload` - Drag-and-drop file upload (metadata saved, parsing triggered)
* `GET /api/documents` - Fetch all documents uploaded by user
* `DELETE /api/documents/{doc_id}` - Remove a document and delete its index chunks

### 3. RAG & Chat
* `POST /api/chat/ask` - Send query, returns JSON response with answer + sources + chat history update
* `POST /api/chat/stream` - Send query, returns Server-Sent Events (SSE) streaming tokens + final JSON sources payload
* `GET /api/chat/sessions` - List user's active/past chat sessions
* `GET /api/chat/sessions/{session_id}/history` - Load history of a specific chat session
* `DELETE /api/chat/sessions/{session_id}` - Delete a chat session

### 4. Health
* `GET /api/health` - Check backend system health, SQLite connection, and Vector Database status

---

## Frontend Design & UX (Glassmorphism Dark Theme)

We will construct a stunning dashboard application:
* **Background**: Soft gradient dark theme (`linear-gradient(135deg, #0d0f1b, #151a30)`) with animated gradient glowing spots.
* **Layout**: A persistent collapsable sidebar (showing Chat history & active document listings) and a main interaction viewport (chat chat window or file upload board).
* **Glassmorphic Cards**: Cards and modal elements with semi-transparent frosted glass textures (`background: rgba(255, 255, 255, 0.03)`, `backdrop-filter: blur(12px)`), subtle neon borders, and elegant shadows.
* **Interactive Elements**: Hover scales, loading indicators (shimmer gradients), smooth scroll animations, drag-and-drop zone highlight transitions.
* **Components**:
  * **Sidebar**: User info, new chat button, session history list, document counts.
  * **Auth Screen**: Clean login/register fields with glowing visual status.
  * **Chat Frame**: Displays user bubble vs system answer bubble. Markdown renderer with Syntax Highlighter for code.
  * **Citation Drawer**: Accordion dropdowns under each chat bubble showing source document snippets, match scores, and metadata.
  * **Document Dashboard**: File upload zone, list of processed documents with status badge (Pending / Parsing / Indexed / Error), and trash icons.

---

## Verification Plan

### Automated Tests
1. **Pipeline Unit Tests**:
   * Create `tests/test_ingestion.py` using `pytest`. Test custom chunker splitting boundaries and metadata preservation.
   * Create `tests/test_rag.py` to mock OpenAI embeddings/LLM calls and verify the semantic retrieval accuracy, hybrid fusions, and prompt injection structures.
2. **FastAPI Endpoints Integration Tests**:
   * Use `fastapi.testclient.TestClient` to mock requests to `/api/health`, document uploads, and authentication flow.

### Manual Verification
1. **User Authentication Flow**:
   * Log in, log out, token expiry, checking API access boundaries (unauthenticated requests rejected with 401).
2. **Document Lifecycle**:
   * Upload PDF, DOCX, TXT.
   * Verify status changes from parsing to indexed in real-time.
   * Query the document to ensure the retrieved context matches document contents.
   * Delete the document and confirm that queries no longer pull context from it.
3. **Chat Citation**:
   * Ask questions that rely on specific facts in uploaded files.
   * Confirm that output cites references correctly and displays snippets in the citation drawer.

---

## Open Questions & Review Required

> [!IMPORTANT]
> **OpenAI Credentials**: The application will require a valid `OPENAI_API_KEY` to run. We will configure this in `.env`.
> **Local Testing**: We will use SQLite as the relational storage, ChromaDB (local persistence format) as the vector database, and mock Redis caching if Redis is not locally installed. This enables full offline testing.

Please review this implementation plan. Once approved, I will initiate execution by creating the directory structure, configuration files, and installing dependencies.
