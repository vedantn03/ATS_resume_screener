"""Service layer coordinating job description parsing and persistence."""

from __future__ import annotations

from uuid import uuid4

from sqlalchemy.orm import Session

from ..models.job import JobRecord
from ..parsing.jobs import parse_job_description
from ..repositories.job_repository import JobRepository
from ..schemas.job import ParsedJob


def _to_schema(record: JobRecord) -> ParsedJob:
    return ParsedJob(
        schema_version=record.schema_version,  # type: ignore[arg-type]
        job_id=record.id,
        title=record.title,
        required_skills=list(record.required_skills_json or []),
        preferred_skills=list(record.preferred_skills_json or []),
        min_experience_months=record.min_experience_months,
        education=list(record.education_json or []),
        raw_text=record.raw_text,
    )


class JobService:
    """Coordinates job parsing, persistence, and retrieval."""

    def __init__(self, db: Session) -> None:
        self._repo = JobRepository(db)

    def create_job(self, title: str, text: str) -> ParsedJob:
        parsed = parse_job_description(title=title, raw_text=text)
        record = JobRecord(
            id=f"j_{uuid4().hex[:12]}",
            schema_version="0.1",
            title=parsed.title,
            required_skills_json=parsed.required_skills,
            preferred_skills_json=parsed.preferred_skills,
            min_experience_months=parsed.min_experience_months,
            education_json=parsed.education,
            raw_text=parsed.raw_text,
        )
        saved = self._repo.create(record)
        return _to_schema(saved)

    def get_job(self, job_id: str) -> ParsedJob | None:
        record = self._repo.get_by_id(job_id)
        if record is None:
            return None
        return _to_schema(record)

    def list_jobs(self, limit: int = 20, offset: int = 0) -> list[ParsedJob]:
        records = self._repo.list_jobs(limit=limit, offset=offset)
        return [_to_schema(r) for r in records]
