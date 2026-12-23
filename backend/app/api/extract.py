"""Document text extraction API route (Phase 7A)."""

from __future__ import annotations

from fastapi import APIRouter, File, UploadFile
from fastapi.responses import JSONResponse
from pydantic import BaseModel

from ..config import settings
from ..parsing.documents import DocumentExtractionError, extract_document_text

router = APIRouter(tags=["extract"])


class ExtractTextResponse(BaseModel):
    """Response format compatible with the existing frontend resumeText expectation."""

    resumeText: str


@router.post("/extract", response_model=ExtractTextResponse)
async def extract_document(file: UploadFile = File(...)) -> ExtractTextResponse | JSONResponse:
    """Accept a .docx or text-based .pdf upload and return extracted resumeText."""
    try:
        data = await file.read(settings.max_upload_file_bytes + 1)
        if len(data) > settings.max_upload_file_bytes:
            return JSONResponse(
                status_code=413,
                content={
                    "error": (
                        f"Uploaded file exceeds the maximum allowed size of "
                        f"{settings.max_upload_file_bytes} bytes."
                    ),
                    "code": "FILE_TOO_LARGE",
                },
            )
        extracted = extract_document_text(filename=file.filename, data=data)
        return ExtractTextResponse(resumeText=extracted)
    except DocumentExtractionError as exc:
        return JSONResponse(
            status_code=exc.status_code,
            content={"error": exc.message, "code": exc.code},
        )
    finally:
        await file.close()
