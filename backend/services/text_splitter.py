"""Split documents into overlapping chunks by token count (embedding model tokenizer)."""

from backend.config import CHUNK_OVERLAP, CHUNK_SIZE
from backend.services.embeddings import get_embedding_model


def get_tokenizer():
    """Reuse the tokenizer from the loaded sentence-transformers model."""
    return get_embedding_model().tokenizer


def split_text(
    text: str,
    chunk_size: int = CHUNK_SIZE,
    overlap: int = CHUNK_OVERLAP,
) -> list[str]:
    """
    Split text into token-based chunks with overlap.

    chunk_size and overlap are counted in tokens (not characters).
    """
    text = text.strip()
    if not text:
        return []

    if overlap >= chunk_size:
        overlap = max(0, chunk_size // 5)

    tokenizer = get_tokenizer()
    token_ids = tokenizer.encode(text, add_special_tokens=False)

    if len(token_ids) <= chunk_size:
        return [text]

    chunks: list[str] = []
    start = 0
    step = chunk_size - overlap

    while start < len(token_ids):
        chunk_ids = token_ids[start : start + chunk_size]
        if chunk_ids:
            chunk_text = tokenizer.decode(chunk_ids, skip_special_tokens=True).strip()
            if chunk_text:
                chunks.append(chunk_text)
        start += step

    return chunks
