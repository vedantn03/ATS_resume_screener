"""Service layer coordinating job/candidate loading, matching, and persistence."""

from __future__ import annotations

from sqlalchemy.orm import Session

from ..models.match_result import MatchResultRecord
from ..repositories.match_repository import MatchRepository
from ..schemas.match import MatchEvidence, MatchResult, MatchScores
from .candidate_service import CandidateService
from .job_service import JobService
from .matching_adapter import MatcherFn, get_configured_matcher, run_matcher


def _to_schema(record: MatchResultRecord) -> MatchResult:
    return MatchResult(
        schema_version="0.1",
        job_id=record.job_id,
        candidate_id=record.candidate_id,
        rank=record.rank,
        overall_score=record.overall_score,
        scores=MatchScores.model_validate(record.scores_json or {}),
        matched_skills=list(record.matched_skills_json or []),
        missing_skills=list(record.missing_skills_json or []),
        evidence=[MatchEvidence.model_validate(e) for e in (record.evidence_json or [])],
        status=record.status,  # type: ignore[arg-type]
        is_mock=record.is_mock,
    )


def _to_record(result: MatchResult) -> MatchResultRecord:
    return MatchResultRecord(
        job_id=result.job_id,
        candidate_id=result.candidate_id,
        rank=result.rank,
        overall_score=result.overall_score,
        scores_json=result.scores.model_dump(),
        matched_skills_json=list(result.matched_skills),
        missing_skills_json=list(result.missing_skills),
        evidence_json=[e.model_dump() for e in result.evidence],
        status=result.status,
        is_mock=result.is_mock,
    )


class MatchingService:
    """Orchestrates matching runs and result retrieval for stored jobs."""

    def __init__(self, db: Session, matcher: MatcherFn | None = None) -> None:
        self._db = db
        self._matcher = matcher or get_configured_matcher()
        self._jobs = JobService(db)
        self._candidates = CandidateService(db)
        self._repo = MatchRepository(db)

    def run_for_job(self, job_id: str) -> list[MatchResult] | None:
        """Run matching for a stored job and persist results.

        Returns ``None`` if the job does not exist, ``[]`` if no candidates are
        stored, or the persisted ranked ``list[MatchResult]``.
        """
        job = self._jobs.get_job(job_id)
        if job is None:
            return None

        candidates = self._candidates.list_candidates(limit=100, offset=0)
        if not candidates:
            return []

        results = run_matcher(job=job, candidates=candidates, matcher=self._matcher)
        records = [_to_record(r) for r in results]
        saved = self._repo.replace_for_job(job_id=job_id, records=records)
        return [_to_schema(r) for r in sorted(saved, key=lambda x: (x.rank or 0, x.candidate_id))]

    def get_results(self, job_id: str) -> list[MatchResult] | None:
        """Retrieve persisted match results for a job.

        Returns ``None`` if the job does not exist, or ranked results (possibly empty).
        """
        if self._jobs.get_job(job_id) is None:
            return None
        return [_to_schema(r) for r in self._repo.list_by_job(job_id)]

    def update_result_status(
        self,
        job_id: str,
        candidate_id: str,
        status: str,
    ) -> MatchResult | None:
        """Update recruiter status on a stored match result without altering scores."""
        if self._jobs.get_job(job_id) is None:
            return None
        updated = self._repo.update_status(
            job_id=job_id,
            candidate_id=candidate_id,
            status=status,
        )
        if updated is None:
            return None
        return _to_schema(updated)
