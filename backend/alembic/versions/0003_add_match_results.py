"""Add match_results table for Phase 6 matching integration.

Revision ID: 0003_add_match_results
Revises: 0002_add_jobs
Create Date: 2026-12-23
"""

from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0003_add_match_results"
down_revision: str | None = "0002_add_jobs"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "match_results",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("job_id", sa.String(length=64), nullable=False),
        sa.Column("candidate_id", sa.String(length=64), nullable=False),
        sa.Column("rank", sa.Integer(), nullable=True),
        sa.Column("overall_score", sa.Float(), nullable=False),
        sa.Column("scores_json", sa.JSON(), nullable=False),
        sa.Column("matched_skills_json", sa.JSON(), nullable=False),
        sa.Column("missing_skills_json", sa.JSON(), nullable=False),
        sa.Column("evidence_json", sa.JSON(), nullable=False),
        sa.Column("status", sa.String(length=32), nullable=False),
        sa.Column("is_mock", sa.Boolean(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["candidate_id"], ["candidates.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["job_id"], ["jobs.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("job_id", "candidate_id", name="uq_match_results_job_candidate"),
    )
    op.create_index("ix_match_results_job_id", "match_results", ["job_id"], unique=False)
    op.create_index("ix_match_results_candidate_id", "match_results", ["candidate_id"], unique=False)
    op.create_index("ix_match_results_created_at", "match_results", ["created_at"], unique=False)


def downgrade() -> None:
    op.drop_index("ix_match_results_created_at", table_name="match_results")
    op.drop_index("ix_match_results_candidate_id", table_name="match_results")
    op.drop_index("ix_match_results_job_id", table_name="match_results")
    op.drop_table("match_results")
