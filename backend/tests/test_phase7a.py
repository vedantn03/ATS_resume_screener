"""Phase 7A automated tests: POST /api/extract for DOCX and text-based PDFs."""

from __future__ import annotations

import io
import sys
from pathlib import Path
from unittest.mock import patch

import docx
from fastapi.testclient import TestClient

REPO_ROOT = Path(__file__).resolve().parents[2]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from backend.app.config import settings  # noqa: E402
from backend.app.main import app  # noqa: E402

client = TestClient(app)


def _make_docx_bytes(paragraphs: list[str]) -> bytes:
    doc = docx.Document()
    for p in paragraphs:
        doc.add_paragraph(p)
    buf = io.BytesIO()
    doc.save(buf)
    return buf.getvalue()


def _make_minimal_text_pdf_bytes(text: str) -> bytes:
    """Build a minimal valid single-page PDF containing ``text`` (no external deps)."""
    escaped = text.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")
    stream = f"BT /F1 12 Tf 72 720 Td ({escaped}) Tj ET".encode("latin-1")
    objects = [
        b"1 0 obj << /Type /Catalog /Pages 2 0 R >> endobj\n",
        b"2 0 obj << /Type /Pages /Kids [3 0 R] /Count 1 >> endobj\n",
        (
            b"3 0 obj << /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] "
            b"/Contents 4 0 R /Resources << /Font << /F1 5 0 R >> >> >> endobj\n"
        ),
        b"4 0 obj << /Length " + str(len(stream)).encode("ascii") + b" >> stream\n" + stream + b"\nendstream endobj\n",
        b"5 0 obj << /Type /Font /Subtype /Type1 /BaseFont /Helvetica >> endobj\n",
    ]
    out = bytearray(b"%PDF-1.4\n")
    offsets = [0]
    for obj in objects:
        offsets.append(len(out))
        out.extend(obj)
    xref_pos = len(out)
    out.extend(f"xref\n0 {len(offsets)}\n0000000000 65535 f \n".encode("ascii"))
    for off in offsets[1:]:
        out.extend(f"{off:010d} 00000 n \n".encode("ascii"))
    out.extend(
        f"trailer << /Size {len(offsets)} /Root 1 0 R >>\nstartxref\n{xref_pos}\n%%EOF\n".encode("ascii")
    )
    return bytes(out)


def _make_blank_pdf_bytes() -> bytes:
    """Build a valid single-page PDF with no text operators (simulates scanned/blank PDF)."""
    objects = [
        b"1 0 obj << /Type /Catalog /Pages 2 0 R >> endobj\n",
        b"2 0 obj << /Type /Pages /Kids [3 0 R] /Count 1 >> endobj\n",
        b"3 0 obj << /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] >> endobj\n",
    ]
    out = bytearray(b"%PDF-1.4\n")
    offsets = [0]
    for obj in objects:
        offsets.append(len(out))
        out.extend(obj)
    xref_pos = len(out)
    out.extend(f"xref\n0 {len(offsets)}\n0000000000 65535 f \n".encode("ascii"))
    for off in offsets[1:]:
        out.extend(f"{off:010d} 00000 n \n".encode("ascii"))
    out.extend(
        f"trailer << /Size {len(offsets)} /Root 1 0 R >>\nstartxref\n{xref_pos}\n%%EOF\n".encode("ascii")
    )
    return bytes(out)


def test_extract_valid_docx() -> None:
    payload = _make_docx_bytes(["Aarav Kulkarni", "Skills: Python, FastAPI, SQL"])
    resp = client.post(
        "/api/extract",
        files={"file": ("resume.docx", payload, "application/vnd.openxmlformats-officedocument.wordprocessingml.document")},
    )
    assert resp.status_code == 200
    body = resp.json()
    assert "resumeText" in body
    assert "Aarav Kulkarni" in body["resumeText"]
    assert "Python, FastAPI, SQL" in body["resumeText"]


def test_extract_valid_text_pdf() -> None:
    payload = _make_minimal_text_pdf_bytes("Meera Nair - Python SQL Docker")
    resp = client.post(
        "/api/extract",
        files={"file": ("resume.pdf", payload, "application/pdf")},
    )
    assert resp.status_code == 200
    body = resp.json()
    assert "Meera Nair" in body["resumeText"]


def test_extract_empty_docx_returns_422() -> None:
    payload = _make_docx_bytes(["   ", ""])
    resp = client.post(
        "/api/extract",
        files={"file": ("empty.docx", payload, "application/vnd.openxmlformats-officedocument.wordprocessingml.document")},
    )
    assert resp.status_code == 422
    assert resp.json()["code"] == "EMPTY_DOCUMENT"


def test_extract_empty_file_returns_400() -> None:
    resp = client.post(
        "/api/extract",
        files={"file": ("empty.pdf", b"", "application/pdf")},
    )
    assert resp.status_code == 400
    assert resp.json()["code"] == "EMPTY_FILE"


def test_extract_pdf_with_no_extractable_text_returns_422() -> None:
    payload = _make_blank_pdf_bytes()
    resp = client.post(
        "/api/extract",
        files={"file": ("scanned.pdf", payload, "application/pdf")},
    )
    assert resp.status_code == 422
    assert resp.json()["code"] == "NO_EXTRACTABLE_TEXT"


def test_extract_unsupported_extension_returns_400() -> None:
    resp = client.post(
        "/api/extract",
        files={"file": ("notes.txt", b"hello", "text/plain")},
    )
    assert resp.status_code == 400
    assert resp.json()["code"] == "UNSUPPORTED_FILE_TYPE"


def test_extract_corrupted_file_returns_400() -> None:
    resp = client.post(
        "/api/extract",
        files={"file": ("bad.docx", b"not-a-zip-docx", "application/vnd.openxmlformats-officedocument.wordprocessingml.document")},
    )
    assert resp.status_code == 400
    assert resp.json()["code"] == "INVALID_DOCUMENT"


def test_extract_oversized_upload_returns_413() -> None:
    with patch.object(settings, "max_upload_file_bytes", 16):
        resp = client.post(
            "/api/extract",
            files={"file": ("big.pdf", b"A" * 32, "application/pdf")},
        )
    assert resp.status_code == 413
    assert resp.json()["code"] == "FILE_TOO_LARGE"
