"""Matching adapter enforcing privacy boundaries and contract validation.

Decouples the backend from any specific matcher implementation so Member 3's
real matcher (``matching.match``) runs in production while ``mock_match``
remains available strictly when explicitly configured.
"""

from __future__ import annotations

from collections.abc import Callable

from pydantic import ValidationError

from ..config import settings
from ..schemas.candidate import Candidate
from ..schemas.job import ParsedJob
from ..schemas.match import MatchResult
from .mock_matcher import mock_match

MatcherFn = Callable[[dict, list[dict]], list[dict]]


class MatcherOutputError(Exception):
    """Raised when a matcher returns data violating MatchResult v0.1."""


def sanitize_candidate_for_matching(candidate: Candidate) -> dict:
    """Strip personal contact details and adapt Candidate v0.1 fields for matchers.

    Note: ``sections`` are forwarded (without ``contact``) so Member 3's semantic
    matcher can extract grounded evidence; ``matching/privacy.py`` additionally
    redacts emails, phones, URLs, honorifics, and gendered terms from text.
    Experience dates and education field names are mirrored to the keys expected
    by ``matching/fit.py`` (``start``/``end`` and ``field``) without altering the
    shared Candidate v0.1 contract.
    """
    experience_items = []
    for e in candidate.experience:
        item = e.model_dump()
        if item.get("start_date") is not None:
            item["start"] = item["start_date"]
        if item.get("end_date") is not None:
            item["end"] = item["end_date"]
        experience_items.append(item)

    education_items = []
    for ed in candidate.education:
        item = ed.model_dump()
        if item.get("field_of_study") is not None:
            item["field"] = item["field_of_study"]
        education_items.append(item)

    return {
        "schema_version": candidate.schema_version,
        "candidate_id": candidate.candidate_id,
        "skills": [s.model_dump() for s in candidate.skills],
        "experience": experience_items,
        "education": education_items,
        "total_experience_months": candidate.total_experience_months,
        "sections": dict(candidate.sections),
    }


def _adapt_member3_result(raw: dict) -> dict:
    """Map Member 3's MatchResult dict into strict MatchResult v0.1 schema."""
    details = raw.get("details") or {}
    evidence_details = details.get("evidence_details") or []

    mapped_evidence: list[dict] = []
    if evidence_details:
        for ev in evidence_details[:10]:
            req = str(ev.get("requirement") or "").strip()
            snippet = str(ev.get("resume_text") or "").strip()
            if req and snippet:
                mapped_evidence.append(
                    {
                        "category": "semantic",
                        "claim": req,
                        "snippet": snippet,
                        "section": ev.get("source"),
                    }
                )
    else:
        for ev in raw.get("evidence") or []:
            if isinstance(ev, dict):
                if "claim" in ev and "snippet" in ev:
                    mapped_evidence.append(ev)
                else:
                    req = str(ev.get("requirement") or "").strip()
                    snippet = str(ev.get("resume_text") or "").strip()
                    if req and snippet:
                        mapped_evidence.append(
                            {
                                "category": "semantic",
                                "claim": req,
                                "snippet": snippet,
                                "section": None,
                            }
                        )

    overall = raw.get("overall_score")
    if overall is None:
        overall = 0.0

    scores = raw.get("scores") or {}
    return {
        "schema_version": "0.1",
        "job_id": raw["job_id"],
        "candidate_id": raw["candidate_id"],
        "rank": raw.get("rank"),
        "overall_score": overall,
        "scores": {
            "skill": scores.get("skill"),
            "semantic": scores.get("semantic"),
            "experience": scores.get("experience"),
            "education": scores.get("education"),
        },
        "matched_skills": list(raw.get("matched_skills") or []),
        "missing_skills": list(raw.get("missing_skills") or []),
        "evidence": mapped_evidence,
        "status": raw.get("status", "new"),
        "is_mock": bool(raw.get("is_mock", False)),
    }


def member3_match(job: dict, candidates: list[dict]) -> list[dict]:
    """Invoke Member 3's matching.match() and adapt results to MatchResult v0.1."""
    from matching import match as m3_match  # lazy import keeps core startup fast

    raw_results = m3_match(
        job,
        candidates,
        semantic_mode=settings.semantic_mode,
        local_files_only=True,
    )
    return [_adapt_member3_result(item) for item in raw_results]


def get_configured_matcher() -> MatcherFn:
    """Return the configured matcher backend (never silently falls back to mock)."""
    mode = (settings.matcher_backend or "real").strip().lower()
    if mode == "mock":
        return mock_match
    return member3_match


def run_matcher(
    job: ParsedJob,
    candidates: list[Candidate],
    matcher: MatcherFn | None = None,
) -> list[MatchResult]:
    """Invoke ``matcher`` with PII-free dicts and validate MatchResult v0.1 outputs."""
    if not candidates:
        return []

    selected_matcher = matcher or get_configured_matcher()
    job_payload = job.model_dump()
    candidate_payloads = [sanitize_candidate_for_matching(c) for c in candidates]

    raw_outputs = selected_matcher(job_payload, candidate_payloads)
    if not isinstance(raw_outputs, list):
        raise MatcherOutputError("Matcher output must be a list of match result objects.")

    validated: list[MatchResult] = []
    for item in raw_outputs:
        try:
            validated.append(MatchResult.model_validate(item))
        except ValidationError as exc:
            raise MatcherOutputError("Matcher returned an invalid MatchResult payload.") from exc

    return validated
