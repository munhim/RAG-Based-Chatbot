"""File upload endpoint — one document per session."""

import shutil
from pathlib import Path

from fastapi import APIRouter, File, Form, HTTPException, UploadFile

from backend.config import ALLOWED_EXTENSIONS, UPLOAD_DIR
from backend.models.schemas import UploadResponse
from backend.services import chat_history
from backend.services.document_loader import extract_text
from backend.services.text_splitter import split_text
from backend.services import vector_store

router = APIRouter(prefix="/api", tags=["upload"])


@router.post("/upload", response_model=UploadResponse)
async def upload_file(
    file: UploadFile = File(...),
    session_id: str = Form(...),
):
    if not file.filename:
        raise HTTPException(status_code=400, detail="No filename provided.")

    if not session_id.strip():
        raise HTTPException(status_code=400, detail="session_id is required.")

    session_id = session_id.strip()
    chat_history.ensure_session(session_id)

    existing = chat_history.get_document_filename(session_id)
    if existing:
        raise HTTPException(
            status_code=400,
            detail=(
                f"This session already has '{existing}'. "
                "Click + New to start a new chat with a different file."
            ),
        )

    suffix = Path(file.filename).suffix.lower()
    if suffix not in ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=400,
            detail=f"Unsupported file type. Allowed: {', '.join(ALLOWED_EXTENSIONS)}",
        )

    session_dir = UPLOAD_DIR / session_id
    session_dir.mkdir(parents=True, exist_ok=True)
    save_path = session_dir / file.filename

    try:
        with save_path.open("wb") as buffer:
            shutil.copyfileobj(file.file, buffer)

        text = extract_text(save_path)
        chunks = split_text(text)
        if not chunks:
            raise ValueError("No text chunks could be created from this file.")

        count = vector_store.add_documents(chunks, file.filename, session_id)
        chat_history.set_document_filename(session_id, file.filename)

    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to process file: {e}")

    return UploadResponse(
        message="Document linked to this session.",
        filename=file.filename,
        chunks_indexed=count,
    )


@router.get("/documents/count")
async def document_count(session_id: str):
    if not session_id.strip():
        raise HTTPException(status_code=400, detail="session_id is required.")
    return {
        "count": vector_store.get_document_count(session_id.strip()),
        "filename": chat_history.get_document_filename(session_id.strip()),
    }
