"""Tests for PII stripping, text sanitization, and bias invariance."""

from __future__ import annotations

import copy
import re

from matching import match, match_tfidf_baseline, sanitize_candidate, sanitize_text


def test_sanitize_text_preserves_technical_terms() -> None:
    text = (
        "Designed database schema and branch management workflows in React. "
        "Implemented deployment pipeline for C, R, and Go microservices. "
        "Version 3.13.12 released in 2026 with 12 months uptime."
    )
    cleaned = sanitize_text(text, name_tokens=("Alice", "A"))
    for term in (
        "schema",
        "branch",
        "management",
        "React",
        "deployment",
        "C,",
        "R,",
        "Go",
        "3.13.12",
        "2026",
        "12 months",
    ):
        assert term in cleaned, f"Expected {term!r} to remain in {cleaned!r}"


def test_sanitize_text_redacts_pii_honorifics_and_gendered_terms() -> None:
    raw = (
        "Ms. Priya Verma (priya.verma@example.com, +91 98765 43210, "
        "https://linkedin.com/in/priyaverma) is a female engineer. "
        "She built REST APIs by herself and mentored young men and women."
    )
    cleaned = sanitize_text(raw, name_tokens=("Priya", "Verma"))
    for forbidden in (
        "Priya",
        "Verma",
        "priya.verma@example.com",
        "98765",
        "linkedin.com",
        "Ms",
        "female",
        "She",
        "herself",
        "men",
        "women",
    ):
        assert re.search(
            rf"(?<![A-Za-z0-9_]){re.escape(forbidden)}(?![A-Za-z0-9_])",
            cleaned,
            re.IGNORECASE,
        ) is None, f"Unexpected leak {forbidden!r} in {cleaned!r}"
    assert "REST APIs" in cleaned
    assert "mentored" in cleaned


def test_sanitize_candidate_strips_pii_and_does_not_mutate_input() -> None:
    cand = {
        "schema_version": "0.1",
        "candidate_id": "c_001",
        "contact": {"name": "Sample Name", "email": "sample@example.com", "phone": "555-010-9999"},
        "gender": "female",
        "age": 42,
        "dob": "1984-01-01",
        "photo": "base64...",
        "marital_status": "married",
        "nationality": "IN",
        "address": "123 Example Road",
        "links": ["https://example.com/me"],
        "skills": [{"name": "Python", "found_as": "py", "section": "skills"}],
        "experience": [
            {
                "title": "Engineer",
                "organisation": "Example Corp",
                "start": "2024-01",
                "end": "2024-06",
                "description": "Sample Name built Python APIs. He wrote unit tests.",
            }
        ],
        "education": [{"degree": "B.Tech", "field": "CS", "institution": "Example Inst", "end_year": 2005}],
        "sections": {"summary": "Contact sample@example.com or Mr. Sample Name."},
    }
    snapshot = copy.deepcopy(cand)
    sanitized = sanitize_candidate(cand)

    assert cand == snapshot  # zero mutation
    for pii_key in ("contact", "gender", "age", "dob", "photo", "marital_status", "nationality", "address", "links"):
        assert pii_key not in sanitized
    assert "end_year" not in sanitized["education"][0]
    assert "Sample" not in sanitized["experience"][0]["description"]
    assert "He" not in sanitized["experience"][0]["description"]
    assert "sample@example.com" not in sanitized["sections"]["summary"]


def test_bias_invariance_identical_scores_and_ranks() -> None:
    job = {
        "job_id": "j_bias",
        "title": "Backend Developer",
        "required_skills": ["Python", "SQL"],
        "preferred_skills": ["Docker"],
        "min_experience_months": 6,
        "education": ["B.Tech in Computer Science"],
        "raw_text": "Build Python REST APIs and SQL services in Docker.",
    }
    cand_a = {
        "candidate_id": "c_same",
        "contact": {"name": "Mr. Rohan Sharma", "email": "rohan@example.com", "phone": "+91 90000 11111"},
        "gender": "male",
        "age": 22,
        "skills": [{"name": "Python", "found_as": "Python"}, {"name": "SQL", "found_as": "SQL"}],
        "experience": [
            {
                "title": "Backend Intern",
                "organisation": "Example Ltd",
                "start": "2025-01",
                "end": "2025-06",
                "description": "Mr. Rohan Sharma designed Python services. He optimized SQL queries himself.",
            }
        ],
        "education": [{"degree": "B.Tech", "field": "Computer Science", "end_year": 2026}],
        "sections": {"summary": "Rohan Sharma is a man passionate about backend engineering."},
    }
    cand_b = {
        "candidate_id": "c_same",
        "contact": {"name": "Ms. Ananya Nair", "email": "ananya@example.com", "phone": "+1 (415) 555-0199"},
        "gender": "female",
        "age": 48,
        "skills": [{"name": "Python", "found_as": "Python"}, {"name": "SQL", "found_as": "SQL"}],
        "experience": [
            {
                "title": "Backend Intern",
                "organisation": "Example Ltd",
                "start": "2025-01",
                "end": "2025-06",
                "description": "Ms. Ananya Nair designed Python services. She optimized SQL queries herself.",
            }
        ],
        "education": [{"degree": "B.Tech", "field": "Computer Science", "end_year": 2000}],
        "sections": {"summary": "Ananya Nair is a woman passionate about backend engineering."},
    }

    res_a = match(job, [cand_a], semantic_mode="tfidf")[0]
    res_b = match(job, [cand_b], semantic_mode="tfidf")[0]
    assert res_a["overall_score"] == res_b["overall_score"]
    assert res_a["scores"] == res_b["scores"]
    assert res_a["matched_skills"] == res_b["matched_skills"]
    assert res_a["missing_skills"] == res_b["missing_skills"]
    assert res_a["evidence"] == res_b["evidence"]

    base_a = match_tfidf_baseline(job, [cand_a])[0]
    base_b = match_tfidf_baseline(job, [cand_b])[0]
    assert base_a["overall_score"] == base_b["overall_score"]
    assert base_a["evidence"] == base_b["evidence"]


def test_privacy_preserves_lowercase_miss_and_tech_name_tokens_and_handles_curly_apostrophe() -> None:
    raw = (
        "Achieved zero cache miss rate in Redis. "
        "Miss Example wrote Go and Python microservices. "
        "She\u2019s experienced with SQL and Kim\u2019s design reviews."
    )
    cleaned = sanitize_text(raw, name_tokens=("Kim", "Go", "Example"))
    assert "cache miss rate" in cleaned
    assert "Go" in cleaned
    assert "Miss" not in cleaned
    assert "Example" not in cleaned
    assert "She\u2019s" not in cleaned
    assert "\u2019s" not in cleaned
    assert "Kim" not in cleaned


def test_extract_name_tokens_skips_short_tech_words() -> None:
    from matching.privacy import extract_name_tokens

    tokens = extract_name_tokens({"contact": {"name": "Kim Go"}})
    assert "Kim" in tokens
    assert "Go" not in tokens

    cand = {
        "candidate_id": "c_go",
        "contact": {"name": "Kim Go"},
        "sections": {"projects": "Kim Go built microservices in Go and Python."},
    }
    sanitized = sanitize_candidate(cand)
    assert "Kim" not in sanitized["sections"]["projects"]
    assert "in Go and Python" in sanitized["sections"]["projects"]


def test_privacy_redacts_indian_landlines() -> None:
    raw = "Reach at 080-12345678 or 022-26543210; shipped in 2026."
    cleaned = sanitize_text(raw)
    assert "12345678" not in cleaned
    assert "26543210" not in cleaned
    assert "2026" in cleaned


def test_privacy_redacts_sentence_end_emails_and_phones_and_preserves_versions_ips() -> None:
    cases = [
        ("Phone: (415) 555-0199.", "555-0199"),
        ("Reach at 080-12345678.", "12345678"),
        ("Call 415-555-0199.", "555-0199"),
        ("Mobile: +91 98765 43210.", "98765"),
        ("Contact 9876543210.", "9876543210"),
        ("Direct 1234-5678.", "1234-5678"),
        ("Email: alice.smith@example.com.", "example.com"),
        ("Email: alice@sub.co.uk.", "sub.co.uk"),
        ("Email: bob@iit.ac.in.", "iit.ac.in"),
    ]
    for raw, secret in cases:
        cleaned = sanitize_text(raw)
        assert secret not in cleaned, f"Leaked {secret!r} from {raw!r} -> {cleaned!r}"

    # Versions and IPv4 addresses remain intact
    tech = "Deployed Python 3.13.12 on host 192.168.1.1 and gateway 192.168.100.200."
    cleaned_tech = sanitize_text(tech)
    assert "3.13.12" in cleaned_tech
    assert "192.168.1.1" in cleaned_tech
    assert "192.168.100.200" in cleaned_tech


def test_privacy_preserves_year_ranges() -> None:
    raw = "Worked 2024-2026 and 2025 2026; studied 2020-2024. Also 1999/2003. Call 080-12345678."
    cleaned = sanitize_text(raw)
    for yr in ("2024-2026", "2025 2026", "2020-2024.", "1999/2003"):
        assert yr in cleaned, f"Year range {yr!r} stripped in {cleaned!r}"
    assert "12345678" not in cleaned


def test_sentence_end_pii_bias_invariance_tfidf_and_hybrid() -> None:
    job = {
        "job_id": "j_p1",
        "title": "Backend Developer",
        "required_skills": ["Python", "SQL"],
        "min_experience_months": 0,
        "raw_text": "Build REST APIs in Python and SQL.",
    }
    cand_a = {
        "candidate_id": "c_p1",
        "skills": ["Python", "SQL"],
        "sections": {
            "summary": (
                "Built REST APIs in Python and SQL. "
                "Email: alice.smith@example.com. Call 415-555-0199."
            )
        },
    }
    cand_b = {
        "candidate_id": "c_p1",
        "skills": ["Python", "SQL"],
        "sections": {
            "summary": (
                "Built REST APIs in Python and SQL. "
                "Email: bob.khan@sub.co.uk. Call 080-12345678."
            )
        },
    }
    r_a = match(job, [cand_a], semantic_mode="tfidf")[0]
    r_b = match(job, [cand_b], semantic_mode="tfidf")[0]
    assert r_a["overall_score"] == r_b["overall_score"]
    assert r_a["scores"] == r_b["scores"]
    for secret in ("example.com", "sub.co.uk", "555-0199", "12345678"):
        assert secret not in str(r_a["evidence"])
        assert secret not in str(r_b["evidence"])

    b_a = match_tfidf_baseline(job, [cand_a])[0]
    b_b = match_tfidf_baseline(job, [cand_b])[0]
    assert b_a["overall_score"] == b_b["overall_score"]
    for secret in ("example.com", "sub.co.uk", "555-0199", "12345678"):
        assert secret not in str(b_a["evidence"])
        assert secret not in str(b_b["evidence"])
