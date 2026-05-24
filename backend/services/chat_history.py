"""Persistent chat sessions and message history (JSON file storage)."""

import json
import uuid
from datetime import datetime, timezone
from pathlib import Path
from threading import Lock

from backend.config import BASE_DIR
from backend.services import vector_store

SESSIONS_FILE = BASE_DIR / "data" / "sessions.json"
MAX_HISTORY_MESSAGES = 20
TITLE_MAX_LEN = 48

_lock = Lock()


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _default_store() -> dict:
    return {"sessions": {}}


def _load_store() -> dict:
    if not SESSIONS_FILE.exists():
        return _default_store()
    try:
        data = json.loads(SESSIONS_FILE.read_text(encoding="utf-8"))
        if "sessions" not in data:
            return _default_store()
        return data
    except (json.JSONDecodeError, OSError):
        return _default_store()


def _save_store(store: dict) -> None:
    SESSIONS_FILE.parent.mkdir(parents=True, exist_ok=True)
    SESSIONS_FILE.write_text(json.dumps(store, indent=2), encoding="utf-8")


def _make_title(text: str) -> str:
    cleaned = " ".join(text.strip().split())
    if len(cleaned) <= TITLE_MAX_LEN:
        return cleaned or "New chat"
    return cleaned[: TITLE_MAX_LEN - 3] + "..."


def create_session(title: str = "New chat") -> dict:
    """Create a new empty session and return its metadata."""
    session_id = f"session_{uuid.uuid4()}"
    now = _now()

    session = {
        "id": session_id,
        "title": title,
        "created_at": now,
        "updated_at": now,
        "messages": [],
        "document_filename": None,
    }

    with _lock:
        store = _load_store()
        store["sessions"][session_id] = session
        _save_store(store)

    return _session_summary(session)


def ensure_session(session_id: str) -> None:
    """Create session record if it does not exist (e.g. legacy client IDs)."""
    with _lock:
        store = _load_store()
        if session_id not in store["sessions"]:
            now = _now()
            store["sessions"][session_id] = {
                "id": session_id,
                "title": "New chat",
                "created_at": now,
                "updated_at": now,
                "messages": [],
                "document_filename": None,
            }
            _save_store(store)


def list_sessions() -> list[dict]:
    """Return all sessions sorted by most recently updated."""
    with _lock:
        session_ids = list(_load_store()["sessions"].keys())

    for sid in session_ids:
        sync_document_from_index(sid)

    with _lock:
        sessions = list(_load_store()["sessions"].values())

    sessions.sort(key=lambda s: s.get("updated_at", ""), reverse=True)
    return [_session_summary(s) for s in sessions]


def sync_document_from_index(session_id: str) -> None:
    """Backfill document_filename for sessions created before one-doc limit."""
    sources = vector_store.get_session_sources(session_id)
    if len(sources) != 1:
        return
    with _lock:
        store = _load_store()
        session = store["sessions"].get(session_id)
        if not session or session.get("document_filename"):
            return
        session["document_filename"] = sources[0]
        _save_store(store)


def get_document_filename(session_id: str) -> str | None:
    sync_document_from_index(session_id)
    with _lock:
        store = _load_store()
        session = store["sessions"].get(session_id)
    if not session:
        return None
    return session.get("document_filename")


def has_document(session_id: str) -> bool:
    return bool(get_document_filename(session_id))


def set_document_filename(session_id: str, filename: str) -> None:
    ensure_session(session_id)
    with _lock:
        store = _load_store()
        store["sessions"][session_id]["document_filename"] = filename
        store["sessions"][session_id]["updated_at"] = _now()
        _save_store(store)


def clear_document_filename(session_id: str) -> None:
    with _lock:
        store = _load_store()
        session = store["sessions"].get(session_id)
        if not session:
            return
        session["document_filename"] = None
        _save_store(store)


def get_session(session_id: str) -> dict | None:
    sync_document_from_index(session_id)
    with _lock:
        store = _load_store()
        session = store["sessions"].get(session_id)
    if not session:
        return None
    return _session_summary(session)


def get_history(session_id: str) -> list[dict]:
    ensure_session(session_id)
    with _lock:
        store = _load_store()
        session = store["sessions"].get(session_id, {})
    return list(session.get("messages", []))


def add_message(
    session_id: str,
    role: str,
    content: str,
    sources: list[str] | None = None,
) -> None:
    ensure_session(session_id)

    message: dict = {"role": role, "content": content}
    if sources:
        message["sources"] = sources

    with _lock:
        store = _load_store()
        session = store["sessions"][session_id]
        session["messages"].append(message)

        if role == "user" and session.get("title") == "New chat":
            session["title"] = _make_title(content)

        if len(session["messages"]) > MAX_HISTORY_MESSAGES:
            session["messages"] = session["messages"][-MAX_HISTORY_MESSAGES:]

        session["updated_at"] = _now()
        _save_store(store)


def clear_history(session_id: str) -> bool:
    with _lock:
        store = _load_store()
        if session_id not in store["sessions"]:
            return False
        store["sessions"][session_id]["messages"] = []
        store["sessions"][session_id]["updated_at"] = _now()
        _save_store(store)
    return True


def delete_session(session_id: str) -> bool:
    with _lock:
        store = _load_store()
        if session_id not in store["sessions"]:
            return False
        del store["sessions"][session_id]
        _save_store(store)
    return True


def _session_summary(session: dict) -> dict:
    messages = session.get("messages", [])
    preview = ""
    for msg in messages:
        if msg.get("role") == "user":
            preview = _make_title(msg.get("content", ""))
            break

    doc_name = session.get("document_filename")
    if doc_name and not preview:
        preview = doc_name

    return {
        "id": session["id"],
        "title": session.get("title", "New chat"),
        "preview": preview,
        "created_at": session.get("created_at", ""),
        "updated_at": session.get("updated_at", ""),
        "message_count": len(messages),
        "document_filename": doc_name,
    }
