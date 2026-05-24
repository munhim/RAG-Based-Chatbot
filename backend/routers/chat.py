"""Chat and session endpoints — RAG Q&A, history, and session management."""

from fastapi import APIRouter, HTTPException

from backend.models.schemas import (
    ChatRequest,
    ChatResponse,
    CreateSessionResponse,
    HistoryMessage,
    HistoryResponse,
    SessionListResponse,
    SessionSummary,
)
from backend.services import chat_history, rag, vector_store

router = APIRouter(prefix="/api", tags=["chat"])


@router.get("/sessions", response_model=SessionListResponse)
async def list_sessions():
    sessions = []
    for s in chat_history.list_sessions():
        s["document_count"] = vector_store.get_document_count(s["id"])
        if not s.get("document_filename") and s["document_count"] > 0:
            s["document_filename"] = chat_history.get_document_filename(s["id"])
        sessions.append(SessionSummary(**s))
    return SessionListResponse(sessions=sessions)


@router.post("/sessions", response_model=CreateSessionResponse)
async def create_session():
    raw = chat_history.create_session()
    raw["document_count"] = 0
    session = SessionSummary(**raw)
    return CreateSessionResponse(session=session)


@router.get("/sessions/{session_id}", response_model=SessionSummary)
async def get_session(session_id: str):
    session = chat_history.get_session(session_id)
    if not session:
        raise HTTPException(status_code=404, detail="Session not found.")
    session["document_count"] = vector_store.get_document_count(session_id)
    session["document_filename"] = chat_history.get_document_filename(session_id)
    return SessionSummary(**session)


@router.delete("/sessions/{session_id}")
async def delete_session(session_id: str):
    if not chat_history.delete_session(session_id):
        raise HTTPException(status_code=404, detail="Session not found.")
    vector_store.delete_session_documents(session_id)
    return {"message": "Session deleted."}


@router.post("/chat", response_model=ChatResponse)
async def chat(request: ChatRequest):
    if vector_store.get_document_count(request.session_id) == 0:
        raise HTTPException(
            status_code=400,
            detail="No documents indexed for this session. Upload a PDF, DOCX, or TXT file in this chat first.",
        )

    chat_history.ensure_session(request.session_id)

    try:
        answer, sources = rag.ask(request.question.strip(), request.session_id)
    except ValueError as e:
        raise HTTPException(status_code=500, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to generate answer: {e}")

    return ChatResponse(answer=answer, sources=sources)


@router.get("/chat/history/{session_id}", response_model=HistoryResponse)
async def get_history(session_id: str):
    chat_history.ensure_session(session_id)
    messages = [
        HistoryMessage(
            role=m["role"],
            content=m["content"],
            sources=m.get("sources"),
        )
        for m in chat_history.get_history(session_id)
    ]
    return HistoryResponse(session_id=session_id, messages=messages)


@router.delete("/chat/history/{session_id}")
async def clear_history(session_id: str):
    if not chat_history.clear_history(session_id):
        raise HTTPException(status_code=404, detail="Session not found.")
    return {"message": "Chat history cleared."}
