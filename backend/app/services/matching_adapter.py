"""Matching adapter enforcing privacy boundaries and contract validation.

Decouples the backend from any specific matcher implementation so Member 3's
real matcher can replace ``mock_match`` without changing API or DB layers.
"""

from __future__ import annotations

from collections.abc import Callable

from pydantic import ValidationError

from ..schemas.candidate import Candidate
from ..schemas.job import ParsedJob
from ..schemas.match import MatchResult
from .mock_matcher import mock_match

MatcherFn = Callable[[dict, list[dict]], list[dict]]


class MatcherOutputError(Exception):
    """Raised when a matcher returns data violating MatchResult v0.1."""


def sanitize_candidate_for_matching(candidate: Candidate) -> dict:
    """Strip personal contact details before passing a candidate to any matcher."""
    return {
        "schema_version": candidate.schema_version,
        "candidate_id": candidate.candidate_id,
        "skills": [s.model_dump() for s in candidate.skills],
        "experience": [e.model_dump() for e in candidate.experience],
        "education": [e.model_dump() for e in candidate.education],
        "total_experience_months": candidate.total_experience_months,
    }


def run_matcher(
    job: ParsedJob,
    candidates: list[Candidate],
    matcher: MatcherFn = mock_match,
) -> list[MatchResult]:
    """Invoke ``matcher`` with PII-free dicts and validate MatchResult v0.1 outputs."""
    if not candidates:
        return []

    job_payload = job.model_dump()
    candidate_payloads = [sanitize_candidate_for_matching(c) for c in candidates]

    raw_outputs = matcher(job_payload, candidate_payloads)
    if not isinstance(raw_outputs, list):
        raise MatcherOutputError("Matcher output must be a list of match result objects.")

    validated: list[MatchResult] = []
    for item in raw_outputs:
        try:
            validated.append(MatchResult.model_validate(item))
        except ValidationError as exc:
            raise MatcherOutputError("Matcher returned an invalid MatchResult payload.") from exc

    return validated
