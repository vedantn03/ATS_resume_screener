"""Tests for Section 11 schema contract, weight rescaling, ranking, and samples."""

from __future__ import annotations

import copy
import json
from pathlib import Path

import pytest

from matching import combine_scores, match, match_tfidf_baseline, validate_weights

SAMPLES_DIR = Path(__file__).resolve().parent.parent / "samples"
REQUIRED_TOP_LEVEL_KEYS = {
    "job_id",
    "candidate_id",
    "rank",
    "overall_score",
    "scores",
    "matched_skills",
    "missing_skills",
    "evidence",
    "status",
    "is_mock",
}


def test_section_11_output_contract_and_non_mutation() -> None:
    job = {
        "job_id": "j_001",
        "title": "Backend Developer Intern",
        "required_skills": ["Python", "SQL"],
        "preferred_skills": ["Docker"],
        "min_experience_months": 0,
        "education": ["B.Tech"],
        "raw_text": "Build Python APIs.",
    }
    candidates = [
        {
            "schema_version": "0.1",
            "candidate_id": "c_001",
            "contact": {"name": "Sample Candidate", "email": "sample@example.com"},
            "skills": [{"name": "Python", "found_as": "py", "section": "projects"}],
            "experience": [
                {
                    "title": "Intern",
                    "organisation": "Example Ltd",
                    "start": "2026-06",
                    "end": "2026-08",
                    "description": "Built an API in Python",
                }
            ],
            "education": [{"degree": "B.Tech", "field": "CS", "institution": "Example Inst", "end_year": 2028}],
            "total_experience_months": 3,
            "sections": {"projects": "REST service in Python"},
            "warnings": [],
        }
    ]
    job_snap = copy.deepcopy(job)
    cands_snap = copy.deepcopy(candidates)

    results = match(job, candidates, semantic_mode="tfidf")
    assert job == job_snap
    assert candidates == cands_snap
    assert len(results) == 1

    r = results[0]
    assert REQUIRED_TOP_LEVEL_KEYS.issubset(r.keys())
    assert r["job_id"] == "j_001"
    assert r["candidate_id"] == "c_001"
    assert r["rank"] == 1
    assert r["status"] == "new"
    assert r["is_mock"] is False
    assert set(r["scores"].keys()) == {"skill", "semantic", "experience", "education"}
    assert r["scores"]["experience"] is None
    assert r["scores"]["education"] == 100.0
    assert r["matched_skills"] == ["Python"]
    assert r["missing_skills"] == ["SQL"]
    assert 0.0 <= r["overall_score"] <= 100.0
    assert "experience" not in r["details"]["weights_used"]
    assert sum(r["details"]["weights_used"].values()) == pytest.approx(1.0, abs=1e-5)
    for ev in r["evidence"]:
        assert set(ev.keys()) == {"requirement", "resume_text"}


def test_weight_validation_and_rescaling_math() -> None:
    overall, used = combine_scores(
        {"skill": 50.0, "semantic": 70.0, "experience": None, "education": 100.0}
    )
    # Active weights: skill 0.4, semantic 0.3, education 0.1 -> sum 0.8
    assert used["skill"] == pytest.approx(0.5)
    assert used["semantic"] == pytest.approx(0.375)
    assert used["education"] == pytest.approx(0.125)
    assert overall == pytest.approx(0.5 * 50.0 + 0.375 * 70.0 + 0.125 * 100.0)

    all_null, used_null = combine_scores(
        {"skill": None, "semantic": None, "experience": None, "education": None}
    )
    assert all_null is None
    assert used_null == {}

    with pytest.raises(ValueError):
        validate_weights({"unknown": 1.0})
    with pytest.raises(ValueError):
        validate_weights({"skill": -0.2, "semantic": 1.2})
    with pytest.raises(ValueError):
        validate_weights({"skill": 0.0, "semantic": 0.0, "experience": 0.0, "education": 0.0})
    with pytest.raises(ValueError):
        validate_weights({"skill": float("nan")})


def test_empty_candidates_and_all_null_job() -> None:
    assert match({"job_id": "j0"}, []) == []
    assert match_tfidf_baseline({"job_id": "j0"}, []) == []

    res = match({"job_id": "j_empty"}, [{"candidate_id": "c1"}])
    assert len(res) == 1
    assert res[0]["overall_score"] is None
    assert res[0]["scores"] == {
        "skill": None,
        "semantic": None,
        "experience": None,
        "education": None,
    }


def test_deterministic_tie_breaking() -> None:
    job = {"job_id": "j_tie", "required_skills": ["Python"], "min_experience_months": 0}
    c_b = {"candidate_id": "c_b", "skills": ["Python"]}
    c_a = {"candidate_id": "c_a", "skills": ["Python"]}
    res = match(job, [c_b, c_a], semantic_mode="tfidf")
    assert [r["candidate_id"] for r in res] == ["c_a", "c_b"]
    assert [r["rank"] for r in res] == [1, 2]


def test_synthetic_samples_end_to_end() -> None:
    job = json.loads((SAMPLES_DIR / "sample_job.json").read_text(encoding="utf-8"))
    candidates = json.loads((SAMPLES_DIR / "sample_candidates.json").read_text(encoding="utf-8"))["candidates"]

    results = match(job, candidates, semantic_mode="tfidf")
    assert len(results) == 4
    assert [r["rank"] for r in results] == [1, 2, 3, 4]
    assert results[0]["candidate_id"] == "c_synth_001"
    assert results[0]["overall_score"] > results[1]["overall_score"] > results[2]["overall_score"]
    # Candidate c_synth_002 has overlapping experience 2025-05..2025-08 + 2025-07..2025-10 = 6 months
    c2 = next(r for r in results if r["candidate_id"] == "c_synth_002")
    assert c2["details"]["experience_months_used"] == 6.0
    assert c2["scores"]["experience"] == 100.0
    # Candidate c_synth_003 has NoSQL (NOT SQL)
    c3 = next(r for r in results if r["candidate_id"] == "c_synth_003")
    assert "SQL" in c3["missing_skills"]
    # Candidate c_synth_004 has C and Java (NOT REST/SQL/Python)
    c4 = next(r for r in results if r["candidate_id"] == "c_synth_004")
    assert c4["matched_skills"] == []
