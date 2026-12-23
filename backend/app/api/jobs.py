"""Job description parsing and persistence API routes (Phase 5)."""

from __future__ import annotations

from fastapi import APIRouter, Depends, Query, status
from fastapi.responses import JSONResponse
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from ..db.session import get_db
from ..schemas.job import ParsedJob
from ..services.job_service import JobService

router = APIRouter(prefix="/jobs", tags=["jobs"])


class CreateJobRequest(BaseModel):
    """Input payload for POST /api/jobs."""

    model_config = ConfigDict(extra="forbid")

    title: str = Field(..., min_length=1, max_length=255)
    text: str = Field(..., min_length=1)


@router.post("", response_model=ParsedJob, status_code=status.HTTP_201_CREATED)
def create_job(
    payload: CreateJobRequest,
    db: Session = Depends(get_db),
) -> ParsedJob | JSONResponse:
    """Parse a job description and persist it in PostgreSQL."""
    if not payload.title.strip() or not payload.text.strip():
        return JSONResponse(
            status_code=400,
            content={
                "error": "Job title and description text cannot be empty or whitespace only.",
                "code": "EMPTY_TEXT",
            },
        )
    service = JobService(db)
    try:
        return service.create_job(title=payload.title, text=payload.text)
    except SQLAlchemyError:
        return JSONResponse(
            status_code=500,
            content={
                "error": "Failed to persist job record.",
                "code": "DATABASE_ERROR",
            },
        )


@router.get("", response_model=list[ParsedJob])
def list_jobs(
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
) -> list[ParsedJob] | JSONResponse:
    """List saved jobs with bounded pagination."""
    service = JobService(db)
    try:
        return service.list_jobs(limit=limit, offset=offset)
    except SQLAlchemyError:
        return JSONResponse(
            status_code=500,
            content={
                "error": "Failed to list job records.",
                "code": "DATABASE_ERROR",
            },
        )


@router.get("/{job_id}", response_model=ParsedJob)
def get_job(
    job_id: str,
    db: Session = Depends(get_db),
) -> ParsedJob | JSONResponse:
    """Retrieve a single saved job by ID."""
    service = JobService(db)
    try:
        job = service.get_job(job_id)
    except SQLAlchemyError:
        return JSONResponse(
            status_code=500,
            content={
                "error": "Failed to retrieve job record.",
                "code": "DATABASE_ERROR",
            },
        )
    if job is None:
        return JSONResponse(
            status_code=404,
            content={
                "error": "Job not found.",
                "code": "NOT_FOUND",
            },
        )
    return job
