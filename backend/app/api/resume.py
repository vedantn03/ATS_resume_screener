"""Resume analysis API routes."""

from __future__ import annotations

from fastapi import APIRouter
from fastapi.responses import JSONResponse
from pydantic import BaseModel, ConfigDict

from ..schemas.candidate import Candidate
from ..services.resume_analysis import ResumeAnalysisError, analyze_resume_text

router = APIRouter(tags=["resume"])


class AnalyzeResumeRequest(BaseModel):
    """Request body matching the existing frontend POST /api/analyze contract."""

    model_config = ConfigDict(extra="forbid")

    resumeText: str


@router.post("/analyze", response_model=Candidate)
def analyze_resume(payload: AnalyzeResumeRequest) -> Candidate | JSONResponse:
    """Accept extracted resume text, clean it, detect sections, and return Candidate v0.1."""
    try:
        return analyze_resume_text(payload.resumeText)
    except ResumeAnalysisError as exc:
        return JSONResponse(
            status_code=exc.status_code,
            content={"error": exc.message, "code": exc.code},
        )
