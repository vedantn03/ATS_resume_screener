"""Deterministic mock matcher for Phase 6 integration.

NOTE: This module does NOT perform real AI matching, semantic similarity, or
SBERT scoring. It produces reproducible, clearly labelled mock results
(``is_mock=True``) to verify the backend matching pipeline until Member 3's
real matcher is plugged in through ``matching_adapter.py``.
"""

from __future__ import annotations


def mock_match(job: dict, candidates: list[dict]) -> list[dict]:
    """Return deterministic mock MatchResult dicts for each supplied candidate.

    Contract:
        match(job: dict, candidates: list[dict]) -> list[dict]

    Only non-PII fields (``skills``, ``candidate_id``) are inspected.
    """
    required_skills: list[str] = list(job.get("required_skills") or [])
    required_lower = {s.lower(): s for s in required_skills}

    raw_results: list[dict] = []
    for candidate in candidates:
        candidate_id = candidate["candidate_id"]
        cand_skills = {
            s["name"].lower()
            for s in (candidate.get("skills") or [])
            if isinstance(s, dict) and s.get("name")
        }

        matched = [
            original for key, original in required_lower.items() if key in cand_skills
        ]
        missing = [
            original for key, original in required_lower.items() if key not in cand_skills
        ]

        if required_lower:
            skill_score = round((len(matched) / len(required_lower)) * 100, 2)
        else:
            skill_score = 0.0

        # Illustrative mock score: skill overlap only; semantic/exp/edu left null.
        overall_score = skill_score
        evidence = [
            {
                "category": "skill",
                "claim": f"Candidate profile includes required skill '{skill}'.",
                "snippet": skill,
                "section": "skills",
            }
            for skill in matched
        ]

        raw_results.append(
            {
                "schema_version": "0.1",
                "job_id": job["job_id"],
                "candidate_id": candidate_id,
                "rank": None,
                "overall_score": overall_score,
                "scores": {
                    "skill": skill_score,
                    "semantic": None,
                    "experience": None,
                    "education": None,
                },
                "matched_skills": matched,
                "missing_skills": missing,
                "evidence": evidence,
                "status": "new",
                "is_mock": True,
            }
        )

    # Deterministic sort: highest score first, then candidate_id ascending.
    raw_results.sort(key=lambda r: (-r["overall_score"], r["candidate_id"]))
    for index, result in enumerate(raw_results, start=1):
        result["rank"] = index

    return raw_results
