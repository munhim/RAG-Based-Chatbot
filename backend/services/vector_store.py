"""ChromaDB vector store — chunks scoped per chat session."""

import shutil
import uuid

import chromadb
from chromadb.config import Settings

from backend.config import CHROMA_DIR, TOP_K_RESULTS, UPLOAD_DIR
from backend.services.embeddings import embed_texts

_client: chromadb.ClientAPI | None = None
COLLECTION_NAME = "documents"


def get_client() -> chromadb.ClientAPI:
    global _client
    if _client is None:
        _client = chromadb.PersistentClient(
            path=str(CHROMA_DIR),
            settings=Settings(anonymized_telemetry=False),
        )
    return _client


def get_collection():
    client = get_client()
    return client.get_or_create_collection(
        name=COLLECTION_NAME,
        metadata={"hnsw:space": "cosine"},
    )


def add_documents(chunks: list[str], source_filename: str, session_id: str) -> int:
    """Embed chunks and store them for a specific session."""
    if not chunks:
        return 0

    collection = get_collection()
    embeddings = embed_texts(chunks)
    ids = [str(uuid.uuid4()) for _ in chunks]
    metadatas = [
        {"source": source_filename, "session_id": session_id}
        for _ in chunks
    ]

    collection.add(
        ids=ids,
        documents=chunks,
        embeddings=embeddings,
        metadatas=metadatas,
    )
    return len(chunks)


def search_similar(query: str, session_id: str, top_k: int = TOP_K_RESULTS) -> list[dict]:
    """Retrieve relevant chunks only from the given session."""
    collection = get_collection()
    session_count = get_document_count(session_id)

    if session_count == 0:
        return []

    query_embedding = embed_texts([query])[0]
    results = collection.query(
        query_embeddings=[query_embedding],
        n_results=min(top_k, session_count),
        where={"session_id": session_id},
        include=["documents", "metadatas", "distances"],
    )

    chunks: list[dict] = []
    if results["documents"] and results["documents"][0]:
        for doc, meta, dist in zip(
            results["documents"][0],
            results["metadatas"][0],
            results["distances"][0],
        ):
            chunks.append({
                "text": doc,
                "source": meta.get("source", "unknown"),
                "distance": dist,
            })
    return chunks


def get_session_sources(session_id: str) -> list[str]:
    """Unique filenames indexed in this session."""
    collection = get_collection()
    result = collection.get(where={"session_id": session_id}, include=["metadatas"])
    sources: set[str] = set()
    for meta in result.get("metadatas") or []:
        if meta and meta.get("source"):
            sources.add(meta["source"])
    return sorted(sources)


def get_document_count(session_id: str) -> int:
    """Number of indexed chunks for this session."""
    collection = get_collection()
    result = collection.get(where={"session_id": session_id}, include=[])
    return len(result["ids"]) if result["ids"] else 0


def delete_session_documents(session_id: str) -> None:
    """Remove all vectors and uploaded files for a session."""
    collection = get_collection()
    try:
        collection.delete(where={"session_id": session_id})
    except Exception:
        pass

    session_upload_dir = UPLOAD_DIR / session_id
    if session_upload_dir.exists():
        shutil.rmtree(session_upload_dir, ignore_errors=True)
