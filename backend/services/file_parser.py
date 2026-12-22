"""Extract and validate study text from PDF, DOCX, TXT, or raw text."""

from io import BytesIO
from pathlib import Path
from docx import Document
from PyPDF2 import PdfReader


ALLOWED_EXTENSIONS = {".pdf", ".docx", ".txt"}
MIN_TEXT_LENGTH = 30


class FileParseError(Exception):
    """Raised when an uploaded file or text input cannot be parsed or is empty."""


def _clean_text(text: str) -> str:
    lines = [line.strip() for line in text.splitlines()]
    cleaned = "\n".join(line for line in lines if line)
    return cleaned.strip()


def validate_extracted_text(text: str) -> str:
    """Normalize and validate extracted study material text."""
    cleaned = _clean_text(text or "")
    if not cleaned:
        raise FileParseError("No readable text found in the provided material.")
    if len(cleaned) < MIN_TEXT_LENGTH:
        raise FileParseError(
            f"Study material is too short (minimum {MIN_TEXT_LENGTH} characters required)."
        )
    return cleaned


def extract_text_from_bytes(filename: str, file_bytes: bytes) -> str:
    """Extract text from uploaded PDF, DOCX, or TXT bytes."""
    if not filename:
        raise FileParseError("Filename is missing.")

    ext = Path(filename).suffix.lower()
    if ext not in ALLOWED_EXTENSIONS:
        raise FileParseError(
            f"Unsupported file type '{ext}'. Allowed types: PDF, DOCX, TXT."
        )

    if not file_bytes:
        raise FileParseError("Uploaded file is empty.")

    try:
        if ext == ".pdf":
            reader = PdfReader(BytesIO(file_bytes))
            pages = [page.extract_text() or "" for page in reader.pages]
            raw_text = "\n".join(pages)
        elif ext == ".docx":
            doc = Document(BytesIO(file_bytes))
            paragraphs = [p.text for p in doc.paragraphs if p.text]
            raw_text = "\n".join(paragraphs)
        else:
            try:
                raw_text = file_bytes.decode("utf-8")
            except UnicodeDecodeError:
                raw_text = file_bytes.decode("latin-1")
    except FileParseError:
        raise
    except Exception as exc:
        raise FileParseError(f"Failed to read {ext} file: {exc}") from exc

    return validate_extracted_text(raw_text)
