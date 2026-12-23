"""Repository for transactional persistence and retrieval of jobs."""

from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.orm import Session

from ..models.job import JobRecord


class JobRepository:
    """Encapsulates SQLAlchemy queries for JobRecord."""

    def __init__(self, db: Session) -> None:
        self._db = db

    def create(self, record: JobRecord) -> JobRecord:
        try:
            self._db.add(record)
            self._db.commit()
            self._db.refresh(record)
            return record
        except Exception:
            self._db.rollback()
            raise

    def get_by_id(self, job_id: str) -> JobRecord | None:
        stmt = select(JobRecord).where(JobRecord.id == job_id)
        return self._db.execute(stmt).scalar_one_or_none()

    def list_jobs(self, limit: int, offset: int) -> list[JobRecord]:
        stmt = (
            select(JobRecord)
            .order_by(JobRecord.created_at.desc(), JobRecord.id.asc())
            .limit(limit)
            .offset(offset)
        )
        return list(self._db.execute(stmt).scalars().all())
