# RAG Document Chatbot

A **Retrieval-Augmented Generation (RAG)** web application that lets you upload a document, ask questions about it, and continue the conversation with follow-up messages. Answers are grounded in your uploaded file using semantic search and a Groq LLM.

Built with **FastAPI** (backend), **HTML/CSS/JavaScript** (frontend), **ChromaDB** (vectors), **sentence-transformers** (local embeddings), and **Groq** (text generation).

---

## Features

- **Document upload** — PDF, DOCX, and TXT
- **One document per chat session** — each session is tied to a single file
- **RAG Q&A** — retrieves relevant text chunks, then generates an answer with Groq
- **Follow-up questions** — conversation history is sent to the LLM for context
- **Multiple chat sessions** — create, switch, resume, or delete sessions
- **Persistent storage** — sessions, messages, vectors, and uploads survive server restarts
- **Web UI** — dark-themed interface with session sidebar and chat panel
- **Interactive API docs** — FastAPI Swagger at `/docs`

---

## How It Works

```
## How It Works

+---------------------------+
|      File Upload          |
|   PDF / DOCX / TXT        |
+---------------------------+
            |
            v
+---------------------------+
|   Text Extraction         |
+---------------------------+
            |
            v
+---------------------------+
| Token-based Chunking      |
+---------------------------+
            |
            v
+---------------------------+
|   Generate Embeddings     |
+---------------------------+
            |
            v
+---------------------------+
|  ChromaDB (Vector Store)  |
+---------------------------+
            |
            v
+---------------------------+
|        Groq LLM           |
+---------------------------+
            |
            v
+---------------------------+
|      Final Answer         |
+---------------------------+
```

1. **Ingest** — Text is extracted, split into overlapping **token-based** chunks, embedded locally, and stored in ChromaDB with a `session_id`.
2. **Retrieve** — The user question is embedded; the most similar chunks for that session are fetched.
3. **Generate** — Retrieved text plus recent chat history is sent to Groq; the answer is saved to session history.

---

## Tech Stack

| Component | Technology | Notes |
|-----------|------------|--------|
| Frontend | HTML, CSS, JavaScript | No framework; served by FastAPI |
| Backend | FastAPI + Uvicorn | REST API |
| LLM | [Groq API](https://console.groq.com/) | Default: `llama-3.3-70b-versatile` |
| Embeddings | sentence-transformers | Default: `all-MiniLM-L6-v2` (384 dimensions, runs locally) |
| Vector DB | ChromaDB | Persistent storage on disk |
| PDF | pypdf | Text extraction |
| DOCX | python-docx | Text extraction |
| Config | python-dotenv | `.env` for secrets and tuning |

---

## Project Structure

```
RAG-Based-Chatbot/
├── backend/
│   ├── main.py                 # FastAPI app, CORS, static files
│   ├── config.py               # Environment variables and paths
│   ├── models/
│   │   └── schemas.py          # Pydantic request/response models
│   ├── routers/
│   │   ├── upload.py           # File upload and document count
│   │   └── chat.py             # Chat, sessions, history
│   └── services/
│       ├── document_loader.py  # PDF, DOCX, TXT text extraction
│       ├── text_splitter.py    # Token-based chunking
│       ├── embeddings.py       # Local embedding model
│       ├── vector_store.py     # ChromaDB read/write
│       ├── chat_history.py     # Session and message persistence (JSON)
│       ├── llm.py              # Groq chat completions
│       └── rag.py              # RAG orchestration
├── frontend/
│   ├── index.html              # Single-page UI
│   └── styles.css              # Styling
├── sample_docs/
│   └── sample.txt              # Example file for testing
├── data/                       # Created at runtime (gitignored)
│   ├── uploads/{session_id}/   # Original uploaded files
│   ├── chroma_db/              # Vector index
│   └── sessions.json           # Chat sessions and messages
├── requirements.txt
├── .env.example
├── .gitignore
└── README.md
```

---

## Prerequisites

- **Python 3.10+** (3.12 recommended)
- **Groq API key** — free tier available at [console.groq.com/keys](https://console.groq.com/keys)
- ~2 GB disk space for Python packages and the embedding model (first run downloads ~90 MB)

---

## Setup

### 1. Clone or open the project

```bash
cd RAG-Based-Chatbot
```

### 2. Create a virtual environment

**Windows (PowerShell):**

```powershell
python -m venv venv
.\venv\Scripts\activate
```

**macOS / Linux:**

```bash
python3 -m venv venv
source venv/bin/activate
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

The first run will download the embedding model when you upload a file or start the server.

### 4. Configure environment variables

```bash
copy .env.example .env    # Windows
# cp .env.example .env    # macOS/Linux
```

Edit `.env` and set your Groq API key:

```env
GROQ_API_KEY=gsk_your_actual_key_here
```

### 5. Run the server

From the project root (`RAG-Based-Chatbot`):

```bash
uvicorn backend.main:app --reload --host 0.0.0.0 --port 8000
```

### 6. Open the app

| URL | Description |
|-----|-------------|
| [http://localhost:8000](http://localhost:8000) | Web UI |
| [http://localhost:8000/docs](http://localhost:8000/docs) | Swagger API docs |
| [http://localhost:8000/health](http://localhost:8000/health) | Health check |

---

## Using the Web UI

1. **Start or select a session** — Use **+ New chat** in the sidebar, or click an existing session.
2. **Upload one document** — Click **Choose & upload document** (PDF, DOCX, or TXT). Only one file per session is allowed.
3. **Ask questions** — Type in the chat box and press **Send**.
4. **Follow up** — Ask related questions; the bot uses prior messages in that session.
5. **Switch sessions** — Click another session in the sidebar to load its document and chat history.
6. **Clear messages** — Removes chat messages but keeps the uploaded document.
7. **Delete session** — Removes the session, its messages, vectors, and uploaded file.

---

## API Reference

### General

| Method | Endpoint | Description |
|--------|----------|-------------|
| `GET` | `/` | Serve web UI |
| `GET` | `/health` | Health check |
| `GET` | `/docs` | OpenAPI / Swagger UI |

### Documents

| Method | Endpoint | Description |
|--------|----------|-------------|
| `POST` | `/api/upload` | Upload and index a document (multipart form) |
| `GET` | `/api/documents/count?session_id=` | Chunk count and linked filename for a session |

**Upload** — `multipart/form-data`:

| Field | Type | Required |
|-------|------|----------|
| `file` | file | Yes |
| `session_id` | string | Yes |

Returns `400` if the session already has a document.

### Chat

| Method | Endpoint | Description |
|--------|----------|-------------|
| `POST` | `/api/chat` | Ask a question (RAG) |
| `GET` | `/api/chat/history/{session_id}` | Get message history |
| `DELETE` | `/api/chat/history/{session_id}` | Clear messages (keeps document) |

### Sessions

| Method | Endpoint | Description |
|--------|----------|-------------|
| `GET` | `/api/sessions` | List all sessions |
| `POST` | `/api/sessions` | Create a new session |
| `GET` | `/api/sessions/{session_id}` | Get session metadata |
| `DELETE` | `/api/sessions/{session_id}` | Delete session and all its data |

### Example: Ask a question

```bash
curl -X POST http://localhost:8000/api/chat \
  -H "Content-Type: application/json" \
  -d "{\"question\": \"What is this document about?\", \"session_id\": \"session_your-id-here\"}"
```

Response:

```json
{
  "answer": "...",
  "sources": ["report.pdf"]
}
```

### Example: Upload a file

```bash
curl -X POST http://localhost:8000/api/upload \
  -F "file=@sample_docs/sample.txt" \
  -F "session_id=session_your-id-here"
```

---

## Configuration

All settings are read from `.env` (see `.env.example`):

| Variable | Default | Description |
|----------|---------|-------------|
| `GROQ_API_KEY` | — | **Required.** Groq API key |
| `GROQ_MODEL` | `llama-3.3-70b-versatile` | Groq chat model |
| `EMBEDDING_MODEL` | `all-MiniLM-L6-v2` | Hugging Face model for local embeddings |
| `CHUNK_SIZE` | `128` | Max tokens per chunk |
| `CHUNK_OVERLAP` | `16` | Overlapping tokens between chunks |
| `TOP_K_RESULTS` | `4` | Number of chunks retrieved per question |

Chunking uses the **same tokenizer** as the embedding model, so chunk boundaries align with how text is encoded.

---

## Data Storage

| Path | Contents |
|------|----------|
| `data/uploads/{session_id}/` | Original uploaded file(s) per session |
| `data/chroma_db/` | ChromaDB persistent vector index |
| `data/sessions.json` | Session metadata and chat messages |

These paths are created automatically and are listed in `.gitignore`.

---

## Troubleshooting

| Issue | Solution |
|-------|----------|
| `GROQ_API_KEY is not set` | Create `.env` from `.env.example` and add your key. Restart the server. |
| Upload blocked — session already has a file | Click **+ New chat** and upload in the new session. |
| `No documents indexed for this session` | Upload a file in the current session before chatting. |
| Slow first upload | Normal — embedding model downloads on first use (~90 MB). |
| Empty or wrong answers | PDF may be image-only (no extractable text). Try a text-based PDF or DOCX/TXT. |
| Port already in use | Use another port: `--port 8001` |

---

## Limitations

- **Text-only extraction** — Scanned PDFs (images) are not supported; no OCR.
- **One file per session** — To chat about another document, start a new session.
- **Local embeddings** — First query/upload can be slow on low-end hardware.
- **In-memory scale** — Designed for local/demo use; no authentication or multi-user isolation beyond session IDs.
- **Chat history cap** — Last 20 messages per session are stored; last 6 are sent to the LLM for context.

---

## License

This project is provided as-is for educational and evaluation purposes.
