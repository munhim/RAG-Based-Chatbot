"""Pydantic models for API request/response validation."""

from pydantic import BaseModel, Field


class ChatRequest(BaseModel):
    question: str = Field(..., min_length=1, description="User question")
    session_id: str = Field(..., description="Unique session identifier")


class ChatResponse(BaseModel):
    answer: str
    sources: list[str] = Field(default_factory=list)


class UploadResponse(BaseModel):
    message: str
    filename: str
    chunks_indexed: int


class HistoryMessage(BaseModel):
    role: str
    content: str
    sources: list[str] | None = None


class HistoryResponse(BaseModel):
    session_id: str
    messages: list[HistoryMessage]


class SessionSummary(BaseModel):
    id: str
    title: str
    preview: str = ""
    created_at: str
    updated_at: str
    message_count: int = 0
    document_count: int = 0
    document_filename: str | None = None


class SessionListResponse(BaseModel):
    sessions: list[SessionSummary]
    active_session_id: str | None = None


class CreateSessionResponse(BaseModel):
    session: SessionSummary
