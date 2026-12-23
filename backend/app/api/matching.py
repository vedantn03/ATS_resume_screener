"""Matching and result retrieval API routes (Phase 6)."""

from __future__ import annotations

from fastapi import APIRouter, Depends
from fastapi.responses import JSONResponse
from pydantic import BaseModel, ConfigDict
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from ..db.session import get_db
from ..schemas.match import MatchResult, MatchStatus
from ..services.matching_adapter import MatcherOutputError
from ..services.matching_service import MatchingService

router = APIRouter(prefix="/jobs", tags=["matching"])


class UpdateMatchStatusRequest(BaseModel):
    """Recruiter status update payload for PATCH /api/jobs/{job_id}/results/{candidate_id}."""

    model_config = ConfigDict(extra="forbid")

    status: MatchStatus


@router.post("/{job_id}/match", response_model=list[MatchResult])
def match_job_candidates(
    job_id: str,
    db: Session = Depends(get_db),
) -> list[MatchResult] | JSONResponse:
    """Run the matching adapter for a stored job and persist ranked results."""
    service = MatchingService(db)
    try:
        results = service.run_for_job(job_id)
    except MatcherOutputError:
        return JSONResponse(
            status_code=500,
            content={
                "error": "Matcher returned an invalid result payload.",
                "code": "MATCHER_ERROR",
            },
        )
    except SQLAlchemyError:
        return JSONResponse(
            status_code=500,
            content={
                "error": "Failed to persist matching results.",
                "code": "DATABASE_ERROR",
            },
        )
    if results is None:
        return JSONResponse(
            status_code=404,
            content={"error": "Job not found.", "code": "NOT_FOUND"},
        )
    return results


@router.patch("/{job_id}/results/{candidate_id}", response_model=MatchResult)
def update_job_match_result_status(
    job_id: str,
    candidate_id: str,
    payload: UpdateMatchStatusRequest,
    db: Session = Depends(get_db),
) -> MatchResult | JSONResponse:
    """Update recruiter status (new/reviewed/shortlisted/rejected) on a match result."""
    service = MatchingService(db)
    try:
        updated = service.update_result_status(
            job_id=job_id,
            candidate_id=candidate_id,
            status=payload.status,
        )
    except SQLAlchemyError:
        return JSONResponse(
            status_code=500,
            content={
                "error": "Failed to update matching result status.",
                "code": "DATABASE_ERROR",
            },
        )
    if updated is None:
        return JSONResponse(
            status_code=404,
            content={"error": "Job or match result not found.", "code": "NOT_FOUND"},
        )
    return updated


@router.get("/{job_id}/results", response_model=list[MatchResult])
def get_job_match_results(
    job_id: str,
    db: Session = Depends(get_db),
) -> list[MatchResult] | JSONResponse:
    """Retrieve previously stored match results for a job in rank order."""
    service = MatchingService(db)
    try:
        results = service.get_results(job_id)
    except SQLAlchemyError:
        return JSONResponse(
            status_code=500,
            content={
                "error": "Failed to retrieve matching results.",
                "code": "DATABASE_ERROR",
            },
        )
    if results is None:
        return JSONResponse(
            status_code=404,
            content={"error": "Job not found.", "code": "NOT_FOUND"},
        )
    return results


@router.patch("/{job_id}/results/{candidate_id}", response_model=MatchResult)
def update_job_match_result_status(
    job_id: str,
    candidate_id: str,
    payload: UpdateMatchStatusRequest,
    db: Session = Depends(get_db),
) -> MatchResult | JSONResponse:
    """Update recruiter status (new/reviewed/shortlisted/rejected) on a match result."""
    service = MatchingService(db)
    try:
        updated = service.update_result_status(
            job_id=job_id,
            candidate_id=candidate_id,
            status=payload.status,
        )
    except SQLAlchemyError:
        return JSONResponse(
            status_code=500,
            content={
                "error": "Failed to update matching result status.",
                "code": "DATABASE_ERROR",
            },
        )
    if updated is None:
        return JSONResponse(
            status_code=404,
            content={"error": "Job or match result not found.", "code": "NOT_FOUND"},
        )
    return updated
