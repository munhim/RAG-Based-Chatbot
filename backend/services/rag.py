"""RAG pipeline: retrieve relevant chunks, then generate an answer with Groq."""

from backend.services import chat_history, vector_store
from backend.services.llm import generate_answer


def build_context(retrieved_chunks: list[dict]) -> str:
    """Format retrieved chunks into a single context string for the LLM."""
    if not retrieved_chunks:
        return "No documents have been uploaded for this chat session yet."

    parts = []
    for i, chunk in enumerate(retrieved_chunks, 1):
        source = chunk.get("source", "unknown")
        text = chunk.get("text", "")
        parts.append(f"[Chunk {i} | Source: {source}]\n{text}")

    return "\n\n".join(parts)


def extract_sources(retrieved_chunks: list[dict]) -> list[str]:
    """Return unique source filenames from retrieved chunks."""
    sources = {chunk.get("source", "unknown") for chunk in retrieved_chunks}
    return sorted(sources)


def ask(question: str, session_id: str) -> tuple[str, list[str]]:
    """
    Full RAG flow:
    1. Retrieve similar chunks from vector DB
    2. Build context prompt
    3. Call Groq with history
    4. Save Q&A to session history
    """
    retrieved = vector_store.search_similar(question, session_id)
    context = build_context(retrieved)
    history = chat_history.get_history(session_id)

    answer = generate_answer(question, context, history)

    sources = extract_sources(retrieved)
    chat_history.add_message(session_id, "user", question)
    chat_history.add_message(session_id, "assistant", answer, sources=sources)

    return answer, sources
