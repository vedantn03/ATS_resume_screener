"""Tests for skill alias normalization, boundary safety, and required/preferred scoring."""

from __future__ import annotations

import pytest

from matching import compute_skill_score, normalize_skill, skill_in_text


def test_alias_normalization() -> None:
    assert normalize_skill("JS") == "JavaScript"
    assert normalize_skill("ts") == "TypeScript"
    assert normalize_skill("py") == "Python"
    assert normalize_skill("Postgres") == "PostgreSQL"
    assert normalize_skill("k8s") == "Kubernetes"
    assert normalize_skill("NodeJS") == "Node.js"
    assert normalize_skill("sklearn") == "scikit-learn"
    assert normalize_skill("ML") == "Machine Learning"
    assert normalize_skill("c++") == "C++"
    assert normalize_skill("csharp") == "C#"


def test_critical_boundary_edge_cases() -> None:
    # Java vs JavaScript
    assert not skill_in_text("Java", "Built frontend in JavaScript and React.")
    assert skill_in_text("Java", "Built backend services in Java and Spring Boot.")
    assert skill_in_text("JavaScript", "Used JS for UI widgets.")

    # SQL vs NoSQL vs PostgreSQL
    assert not skill_in_text("SQL", "Worked with NoSQL document stores like MongoDB.")
    assert not skill_in_text("SQL", "Administered PostgreSQL clusters.")
    assert skill_in_text("NoSQL", "Hands-on experience with NoSQL databases.")
    assert skill_in_text("SQL", "Wrote complex SQL joins and indexes.")

    # C vs C++ vs C# vs CSS vs prose words
    assert not skill_in_text("C", "Expert in C++, C#, CSS, and CI/CD pipelines.")
    assert not skill_in_text("C", "Built clean code for cloud computing.")
    assert skill_in_text("C", "Systems programming in C, Python, and Linux.")
    assert skill_in_text("C++", "Low-latency engine in C++.")
    assert skill_in_text("C#", "Backend API built using C#.")

    # Short ambiguous tokens in prose require uppercase
    assert not skill_in_text("R", "Worked with React and REST APIs.")
    assert skill_in_text("R", "Statistical modeling in R, Python, and SQL.")
    assert not skill_in_text("Go", "Ready to go to production.")
    assert skill_in_text("Go", "Microservices written in Go and Docker.")


def test_required_preferred_weighting_and_deduplication() -> None:
    job = {
        "required_skills": ["Python", "py", "SQL", "Java"],
        "preferred_skills": ["Docker", "SQL", "Kubernetes"],  # SQL duplicated from required
    }
    cand = {
        "skills": [
            {"name": "Python", "found_as": "py", "section": "skills"},
            {"name": "JavaScript", "found_as": "JS", "section": "projects"},
            "Docker",
            "NoSQL",
        ]
    }
    res = compute_skill_score(job, cand, preferred_weight=0.20)
    # Required unique: Python, SQL, Java -> 1/3 matched (Java != JavaScript, SQL != NoSQL)
    assert res["matched_skills"] == ["Python"]
    assert res["missing_skills"] == ["SQL", "Java"]
    # Preferred unique (excluding SQL): Docker, Kubernetes -> 1/2 matched
    assert res["preferred_matched_skills"] == ["Docker"]
    assert res["preferred_missing_skills"] == ["Kubernetes"]
    expected = 0.80 * (100.0 / 3.0) + 0.20 * 50.0
    assert res["score"] == pytest.approx(expected)


def test_only_required_only_preferred_and_neither() -> None:
    cand = {"skills": ["Docker"]}

    only_req = compute_skill_score({"required_skills": ["Python", "Docker"]}, cand)
    assert only_req["score"] == pytest.approx(50.0)
    assert only_req["required_weight_used"] == 1.0

    only_pref = compute_skill_score({"preferred_skills": ["Docker", "AWS"]}, cand)
    assert only_pref["score"] == pytest.approx(50.0)
    assert only_pref["preferred_weight_used"] == 1.0
    assert only_pref["matched_skills"] == []
    assert only_pref["preferred_matched_skills"] == ["Docker"]

    neither = compute_skill_score({"required_skills": [], "preferred_skills": []}, cand)
    assert neither["score"] is None
    assert neither["required_weight_used"] is None


def test_scan_sections_flag() -> None:
    job = {"required_skills": ["Python", "SQL"]}
    cand = {
        "skills": ["Python"],
        "sections": {"projects": "Built reporting dashboard using SQL queries."},
    }
    strict = compute_skill_score(job, cand, scan_sections=False)
    assert strict["score"] == pytest.approx(50.0)
    assert strict["missing_skills"] == ["SQL"]

    scanned = compute_skill_score(job, cand, scan_sections=True)
    assert scanned["score"] == pytest.approx(100.0)
    assert scanned["missing_skills"] == []


def test_invalid_preferred_weight_raises() -> None:
    with pytest.raises(ValueError):
        compute_skill_score({"required_skills": ["Python"]}, {"skills": []}, preferred_weight=1.0)
    with pytest.raises(ValueError):
        compute_skill_score({"required_skills": ["Python"]}, {"skills": []}, preferred_weight=-0.1)


def test_found_as_not_ingested_as_free_text_when_name_present() -> None:
    cand = {
        "skills": [
            {"name": "Python", "found_as": "python3 scripting"},
            {"found_as": "Docker"},
        ]
    }
    res = compute_skill_score({"required_skills": ["Python", "Docker"]}, cand)
    assert res["candidate_skills"] == ["Python", "Docker"]
    assert res["score"] == pytest.approx(100.0)
