"""Document text extraction utilities for DOCX and text-based PDFs (Phase 7A).

Operates strictly in-memory on uploaded bytes without writing permanent files.
Scanned/image-only PDFs are not OCR'd on the backend (the frontend handles
browser-side OCR via Tesseract.js).
"""

from __future__ import annotations

import io
from pathlib import Path

import docx
import pdfplumber

from .cleaning import clean_resume_text

ALLOWED_EXTENSIONS = {".docx", ".pdf"}


class DocumentExtractionError(Exception):
    """Domain error mapped to a stable HTTP status and error code."""

    def __init__(self, message: str, code: str, status_code: int) -> None:
        super().__init__(message)
        self.message = message
        self.code = code
        self.status_code = status_code


def extract_text_from_docx(data: bytes) -> str:
    """Extract paragraph text from a .docx payload, preserving line breaks."""
    try:
        document = docx.Document(io.BytesIO(data))
    except Exception as exc:
        raise DocumentExtractionError(
            message="The uploaded DOCX file is invalid or unreadable.",
            code="INVALID_DOCUMENT",
            status_code=400,
        ) from exc

    paragraphs = [p.text.strip() for p in document.paragraphs if p.text and p.text.strip()]
    cleaned = clean_resume_text("\n".join(paragraphs))
    if not cleaned:
        raise DocumentExtractionError(
            message="The uploaded DOCX file contains no extractable text.",
            code="EMPTY_DOCUMENT",
            status_code=422,
        )
    return cleaned


def extract_text_from_pdf(data: bytes) -> str:
    """Extract text from a text-based .pdf payload, preserving page breaks."""
    try:
        with pdfplumber.open(io.BytesIO(data)) as pdf:
            pages_text: list[str] = []
            for page in pdf.pages:
                text = page.extract_text() or ""
                if text.strip():
                    pages_text.append(text.strip())
    except Exception as exc:
        raise DocumentExtractionError(
            message="The uploaded PDF file is invalid, encrypted, or unreadable.",
            code="INVALID_DOCUMENT",
            status_code=400,
        ) from exc

    cleaned = clean_resume_text("\n\n".join(pages_text))
    if not cleaned:
        raise DocumentExtractionError(
            message="No extractable text was found in this PDF. Scanned PDFs require browser OCR.",
            code="NO_EXTRACTABLE_TEXT",
            status_code=422,
        )
    return cleaned


def extract_document_text(filename: str | None, data: bytes) -> str:
    """Validate extension and extract cleaned text from DOCX or text-based PDF bytes."""
    ext = Path(filename or "").suffix.lower()
    if ext not in ALLOWED_EXTENSIONS:
        raise DocumentExtractionError(
            message="Unsupported file type. Upload a .docx or .pdf file.",
            code="UNSUPPORTED_FILE_TYPE",
            status_code=400,
        )

    if not data:
        raise DocumentExtractionError(
            message="The uploaded file is empty.",
            code="EMPTY_FILE",
            status_code=400,
        )

    if ext == ".docx":
        return extract_text_from_docx(data)
    return extract_text_from_pdf(data)
