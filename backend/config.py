"""Application settings — loaded from environment variables."""

import os
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()

# Paths
BASE_DIR = Path(__file__).resolve().parent.parent
UPLOAD_DIR = BASE_DIR / "data" / "uploads"
CHROMA_DIR = BASE_DIR / "data" / "chroma_db"
FRONTEND_DIR = BASE_DIR / "frontend"

UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
CHROMA_DIR.mkdir(parents=True, exist_ok=True)

# Groq LLM
GROQ_API_KEY = os.getenv("GROQ_API_KEY", "")
GROQ_MODEL = os.getenv("GROQ_MODEL", "llama-3.3-70b-versatile")

# Embeddings (local, no API key needed)
EMBEDDING_MODEL = os.getenv("EMBEDDING_MODEL", "all-MiniLM-L6-v2")

# RAG tuning (token counts — uses EMBEDDING_MODEL tokenizer)
CHUNK_SIZE = int(os.getenv("CHUNK_SIZE", "128"))
CHUNK_OVERLAP = int(os.getenv("CHUNK_OVERLAP", "16"))
TOP_K_RESULTS = int(os.getenv("TOP_K_RESULTS", "4"))

# Allowed upload extensions
ALLOWED_EXTENSIONS = {".pdf", ".docx", ".txt"}
