"""Matching result contract models (schema version 0.1).

Owned structurally as a shared boundary between Member 3 (matching/scoring)
and Member 2 (recruiter dashboard), persisted by Member 4 (backend).
"""

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

MatchStatus = Literal["new", "reviewed", "shortlisted", "rejected"]


class MatchScores(BaseModel):
    """Component scores (0-100) for a candidate-job match.

    Individual components may be null when a component does not apply.
    """

    model_config = ConfigDict(extra="forbid")

    skill: float | None = Field(default=None, ge=0, le=100)
    semantic: float | None = Field(default=None, ge=0, le=100)
    experience: float | None = Field(default=None, ge=0, le=100)
    education: float | None = Field(default=None, ge=0, le=100)


class MatchEvidence(BaseModel):
    """Traceable snippet linking a match decision to source text."""

    model_config = ConfigDict(extra="forbid")

    category: Literal["skill", "semantic", "experience", "education"]
    claim: str = Field(..., min_length=1)
    snippet: str = Field(..., min_length=1)
    section: str | None = None


class MatchResult(BaseModel):
    """Match and ranking output for one candidate against one job (v0.1)."""

    model_config = ConfigDict(extra="forbid")

    schema_version: Literal["0.1"] = "0.1"
    job_id: str = Field(..., min_length=1)
    candidate_id: str = Field(..., min_length=1)
    rank: int | None = Field(default=None, ge=1)
    overall_score: float = Field(..., ge=0, le=100)
    scores: MatchScores = Field(default_factory=MatchScores)
    matched_skills: list[str] = Field(default_factory=list)
    missing_skills: list[str] = Field(default_factory=list)
    evidence: list[MatchEvidence] = Field(default_factory=list)
    status: MatchStatus = "new"
    is_mock: bool = False
