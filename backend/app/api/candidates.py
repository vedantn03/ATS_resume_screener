"""Candidate persistence API routes (Phase 4)."""

from __future__ import annotations

from fastapi import APIRouter, Depends, Query, status
from fastapi.responses import JSONResponse
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from ..db.session import get_db
from ..schemas.candidate import Candidate
from ..services.candidate_service import CandidateService

router = APIRouter(prefix="/candidates", tags=["candidates"])


@router.post("", response_model=Candidate, status_code=status.HTTP_201_CREATED)
def create_candidate(
    payload: Candidate,
    db: Session = Depends(get_db),
) -> Candidate | JSONResponse:
    """Persist a validated Candidate v0.1 profile transactionally."""
    service = CandidateService(db)
    try:
        return service.save_candidate(payload)
    except SQLAlchemyError:
        return JSONResponse(
            status_code=500,
            content={
                "error": "Failed to persist candidate record.",
                "code": "DATABASE_ERROR",
            },
        )


@router.get("/{candidate_id}", response_model=Candidate)
def get_candidate(
    candidate_id: str,
    db: Session = Depends(get_db),
) -> Candidate | JSONResponse:
    """Retrieve a stored candidate and all related records by ID."""
    service = CandidateService(db)
    try:
        candidate = service.get_candidate(candidate_id)
    except SQLAlchemyError:
        return JSONResponse(
            status_code=500,
            content={
                "error": "Failed to retrieve candidate record.",
                "code": "DATABASE_ERROR",
            },
        )
    if candidate is None:
        return JSONResponse(
            status_code=404,
            content={
                "error": "Candidate not found.",
                "code": "NOT_FOUND",
            },
        )
    return candidate


@router.get("", response_model=list[Candidate])
def list_candidates(
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    search: str | None = Query(default=None, max_length=100),
    db: Session = Depends(get_db),
) -> list[Candidate] | JSONResponse:
    """List stored candidates with optional search and bounded pagination."""
    service = CandidateService(db)
    try:
        return service.list_candidates(limit=limit, offset=offset, search=search)
    except SQLAlchemyError:
        return JSONResponse(
            status_code=500,
            content={
                "error": "Failed to list candidate records.",
                "code": "DATABASE_ERROR",
            },
        )


@router.delete("/{candidate_id}")
def delete_candidate(
    candidate_id: str,
    db: Session = Depends(get_db),
) -> JSONResponse:
    """Delete a candidate and related records transactionally."""
    service = CandidateService(db)
    try:
        deleted = service.delete_candidate(candidate_id)
    except SQLAlchemyError:
        return JSONResponse(
            status_code=500,
            content={
                "error": "Failed to delete candidate record.",
                "code": "DATABASE_ERROR",
            },
        )
    if not deleted:
        return JSONResponse(
            status_code=404,
            content={"error": "Candidate not found.", "code": "NOT_FOUND"},
        )
    return JSONResponse(
        status_code=200,
        content={"deleted": True, "candidate_id": candidate_id},
    )
