"""SQLAlchemy 2.x ORM model for ParsedJob v0.1 persistence."""

from __future__ import annotations

from datetime import datetime, timezone

from sqlalchemy import DateTime, Integer, JSON, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from ..db.base import Base


class JobRecord(Base):
    """Persisted job description and extracted requirements."""

    __tablename__ = "jobs"

    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    schema_version: Mapped[str] = mapped_column(String(16), nullable=False, default="0.1")
    title: Mapped[str] = mapped_column(String(255), nullable=False, index=True)
    required_skills_json: Mapped[list] = mapped_column(JSON, nullable=False, default=list)
    preferred_skills_json: Mapped[list] = mapped_column(JSON, nullable=False, default=list)
    min_experience_months: Mapped[int | None] = mapped_column(Integer, nullable=True)
    education_json: Mapped[list] = mapped_column(JSON, nullable=False, default=list)
    raw_text: Mapped[str] = mapped_column(Text, nullable=False, default="")
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
        index=True,
    )
