"""Repository for transactional persistence and retrieval of candidates."""

from __future__ import annotations

from sqlalchemy import or_, select
from sqlalchemy.orm import Session, selectinload

from ..models.candidate import CandidateRecord, CandidateSkillRecord


class CandidateRepository:
    """Encapsulates SQLAlchemy queries for CandidateRecord and its children."""

    def __init__(self, db: Session) -> None:
        self._db = db

    def create(self, record: CandidateRecord) -> CandidateRecord:
        """Persist a candidate graph inside a single transaction."""
        try:
            self._db.add(record)
            self._db.commit()
            self._db.refresh(record)
            return record
        except Exception:
            self._db.rollback()
            raise

    def get_by_id(self, candidate_id: str) -> CandidateRecord | None:
        """Retrieve a candidate and all related records by primary key."""
        stmt = (
            select(CandidateRecord)
            .where(CandidateRecord.id == candidate_id)
            .options(
                selectinload(CandidateRecord.skills),
                selectinload(CandidateRecord.education),
                selectinload(CandidateRecord.experience),
            )
        )
        return self._db.execute(stmt).scalar_one_or_none()

    def list_candidates(
        self,
        limit: int,
        offset: int,
        search: str | None = None,
    ) -> list[CandidateRecord]:
        """List stored candidates with optional parameterized search and pagination."""
        stmt = select(CandidateRecord).options(
            selectinload(CandidateRecord.skills),
            selectinload(CandidateRecord.education),
            selectinload(CandidateRecord.experience),
        )
        term = (search or "").strip()
        if term:
            pattern = f"%{term}%"
            stmt = (
                stmt.outerjoin(CandidateRecord.skills)
                .where(
                    or_(
                        CandidateRecord.name.ilike(pattern),
                        CandidateRecord.location.ilike(pattern),
                        CandidateSkillRecord.name.ilike(pattern),
                    )
                )
                .distinct()
            )
        stmt = (
            stmt.order_by(CandidateRecord.created_at.desc(), CandidateRecord.id.asc())
            .limit(limit)
            .offset(offset)
        )
        return list(self._db.execute(stmt).scalars().all())

    def delete(self, candidate_id: str) -> bool:
        """Delete a candidate and cascade-delete related records transactionally."""
        record = self.get_by_id(candidate_id)
        if record is None:
            return False
        try:
            self._db.delete(record)
            self._db.commit()
            return True
        except Exception:
            self._db.rollback()
            raise
