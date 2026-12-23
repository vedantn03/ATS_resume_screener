"""Service layer converting between Candidate v0.1 schemas and ORM records."""

from __future__ import annotations

from uuid import uuid4

from sqlalchemy.orm import Session

from ..models.candidate import (
    CandidateEducationRecord,
    CandidateExperienceRecord,
    CandidateRecord,
    CandidateSkillRecord,
)
from ..repositories.candidate_repository import CandidateRepository
from ..schemas.candidate import (
    Candidate,
    CandidateContact,
    CandidateEducation,
    CandidateExperience,
    CandidateSkill,
)


def _to_schema(record: CandidateRecord) -> Candidate:
    """Reconstruct a validated Candidate v0.1 schema from an ORM record."""
    return Candidate(
        schema_version=record.schema_version,  # type: ignore[arg-type]
        candidate_id=record.id,
        contact=CandidateContact(
            name=record.name,
            email=record.email,
            phone=record.phone,
            location=record.location,
            linkedin=record.linkedin,
            github=record.github,
        ),
        skills=[
            CandidateSkill(name=s.name, found_as=s.found_as, section=s.section)
            for s in record.skills
        ],
        education=[
            CandidateEducation(
                degree=e.degree,
                field_of_study=e.field_of_study,
                institution=e.institution,
                graduation_year=e.graduation_year,
                grade=e.grade,
            )
            for e in record.education
        ],
        experience=[
            CandidateExperience(
                title=x.title,
                company=x.company,
                start_date=x.start_date,
                end_date=x.end_date,
                duration_months=x.duration_months,
                description=x.description,
            )
            for x in record.experience
        ],
        total_experience_months=record.total_experience_months,
        sections=dict(record.sections_json or {}),
        warnings=list(record.warnings_json or []),
    )


def _to_record(payload: Candidate) -> CandidateRecord:
    """Convert a validated Candidate v0.1 payload to an ORM graph.

    Always generates a fresh server-side ID so client-supplied IDs are never
    trusted blindly.
    """
    server_id = f"c_{uuid4().hex[:12]}"
    return CandidateRecord(
        id=server_id,
        schema_version=payload.schema_version,
        name=payload.contact.name,
        email=payload.contact.email,
        phone=payload.contact.phone,
        location=payload.contact.location,
        linkedin=payload.contact.linkedin,
        github=payload.contact.github,
        total_experience_months=payload.total_experience_months,
        sections_json=dict(payload.sections),
        warnings_json=list(payload.warnings),
        skills=[
            CandidateSkillRecord(
                name=s.name,
                found_as=s.found_as,
                section=s.section,
            )
            for s in payload.skills
        ],
        education=[
            CandidateEducationRecord(
                degree=e.degree,
                field_of_study=e.field_of_study,
                institution=e.institution,
                graduation_year=e.graduation_year,
                grade=e.grade,
            )
            for e in payload.education
        ],
        experience=[
            CandidateExperienceRecord(
                title=x.title,
                company=x.company,
                start_date=x.start_date,
                end_date=x.end_date,
                duration_months=x.duration_months,
                description=x.description,
            )
            for x in payload.experience
        ],
    )


class CandidateService:
    """Coordinates candidate persistence and retrieval."""

    def __init__(self, db: Session) -> None:
        self._repo = CandidateRepository(db)

    def save_candidate(self, payload: Candidate) -> Candidate:
        record = _to_record(payload)
        saved = self._repo.create(record)
        return _to_schema(saved)

    def get_candidate(self, candidate_id: str) -> Candidate | None:
        record = self._repo.get_by_id(candidate_id)
        if record is None:
            return None
        return _to_schema(record)

    def list_candidates(
        self,
        limit: int = 20,
        offset: int = 0,
        search: str | None = None,
    ) -> list[Candidate]:
        records = self._repo.list_candidates(limit=limit, offset=offset, search=search)
        return [_to_schema(r) for r in records]

    def delete_candidate(self, candidate_id: str) -> bool:
        return self._repo.delete(candidate_id)
