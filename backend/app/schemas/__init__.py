"""Shared Pydantic schemas (contract version 0.1) for the ATS platform."""

from .candidate import (
    Candidate,
    CandidateContact,
    CandidateEducation,
    CandidateExperience,
    CandidateSkill,
)
from .job import ParsedJob
from .match import MatchEvidence, MatchResult, MatchScores

__all__ = [
    "Candidate",
    "CandidateContact",
    "CandidateEducation",
    "CandidateExperience",
    "CandidateSkill",
    "MatchEvidence",
    "MatchResult",
    "MatchScores",
    "ParsedJob",
]
