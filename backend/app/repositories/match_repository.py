"""Repository for transactional persistence and retrieval of match results."""

from __future__ import annotations

from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from ..models.match_result import MatchResultRecord


class MatchRepository:
    """Encapsulates SQLAlchemy operations for MatchResultRecord."""

    def __init__(self, db: Session) -> None:
        self._db = db

    def replace_for_job(
        self,
        job_id: str,
        records: list[MatchResultRecord],
    ) -> list[MatchResultRecord]:
        """Atomically replace stored match results for a given job.

        Repeated matching runs delete the previous snapshot for ``job_id`` and
        insert the new ranked results in one transaction, avoiding duplicate
        ``(job_id, candidate_id)`` rows.
        """
        try:
            self._db.execute(
                delete(MatchResultRecord).where(MatchResultRecord.job_id == job_id)
            )
            self._db.add_all(records)
            self._db.commit()
            for record in records:
                self._db.refresh(record)
            return records
        except Exception:
            self._db.rollback()
            raise

    def list_by_job(self, job_id: str) -> list[MatchResultRecord]:
        """Return persisted results for a job in deterministic rank order."""
        stmt = (
            select(MatchResultRecord)
            .where(MatchResultRecord.job_id == job_id)
            .order_by(
                MatchResultRecord.rank.asc(),
                MatchResultRecord.candidate_id.asc(),
            )
        )
        return list(self._db.execute(stmt).scalars().all())

    def update_status(
        self,
        job_id: str,
        candidate_id: str,
        status: str,
    ) -> MatchResultRecord | None:
        """Update only the recruiter status for a stored (job_id, candidate_id) result."""
        stmt = select(MatchResultRecord).where(
            MatchResultRecord.job_id == job_id,
            MatchResultRecord.candidate_id == candidate_id,
        )
        record = self._db.execute(stmt).scalar_one_or_none()
        if record is None:
            return None
        try:
            record.status = status
            self._db.commit()
            self._db.refresh(record)
            return record
        except Exception:
            self._db.rollback()
            raise
