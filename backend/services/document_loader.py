"""Extract plain text from PDF, DOCX, and TXT files."""

from pathlib import Path

from pypdf import PdfReader
from docx import Document


def load_pdf(file_path: Path) -> str:
    reader = PdfReader(str(file_path))
    pages = [page.extract_text() or "" for page in reader.pages]
    return "\n".join(pages)


def load_docx(file_path: Path) -> str:
    doc = Document(str(file_path))
    paragraphs = [p.text for p in doc.paragraphs if p.text.strip()]
    return "\n".join(paragraphs)


def load_txt(file_path: Path) -> str:
    return file_path.read_text(encoding="utf-8", errors="ignore")


def extract_text(file_path: Path) -> str:
    """Route to the correct loader based on file extension."""
    suffix = file_path.suffix.lower()

    if suffix == ".pdf":
        text = load_pdf(file_path)
    elif suffix == ".docx":
        text = load_docx(file_path)
    elif suffix == ".txt":
        text = load_txt(file_path)
    else:
        raise ValueError(f"Unsupported file type: {suffix}")

    text = text.strip()
    if not text:
        raise ValueError("No text could be extracted from the document.")

    return text
