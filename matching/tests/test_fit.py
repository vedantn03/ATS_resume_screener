"""Tests for experience fit (overlapping date merge) and education fit."""

from __future__ import annotations

from datetime import date

import pytest

from matching import compute_education_fit, compute_experience_fit, merge_month_intervals


def test_experience_not_applicable_when_zero_or_missing() -> None:
    assert compute_experience_fit({"min_experience_months": 0}, {})["score"] is None
    assert compute_experience_fit({"min_experience_months": None}, {})["score"] is None
    assert compute_experience_fit({}, {})["score"] is None


def test_experience_uses_total_months_when_provided() -> None:
    job = {"min_experience_months": 12}
    assert compute_experience_fit(job, {"total_experience_months": 6})["score"] == pytest.approx(50.0)
    assert compute_experience_fit(job, {"total_experience_months": 24})["score"] == pytest.approx(100.0)
    assert compute_experience_fit(job, {"total_experience_months": 0})["score"] == pytest.approx(0.0)


def test_experience_merges_overlapping_and_adjacent_ranges() -> None:
    # 2025-05..2025-08 (4m) overlaps 2025-07..2025-10 (4m) -> merged 2025-05..2025-10 (6m, NOT 8m)
    # plus 2025-11..2025-12 (adjacent, 2m) -> total 8m
    cand = {
        "experience": [
            {"title": "Intern A", "start": "2025-05", "end": "2025-08"},
            {"title": "Intern B", "start": "2025-07", "end": "2025-10"},
            {"title": "Intern C", "start": "2025-11-01", "end": "2025-12-31"},
        ]
    }
    res = compute_experience_fit({"min_experience_months": 10}, cand)
    assert res["months_used"] == 8.0
    assert res["source"] == "merged_experience_dates"
    assert res["score"] == pytest.approx(80.0)


def test_experience_present_and_year_formats_with_reference_date() -> None:
    cand = {
        "experience": [
            {"title": "Role 1", "start": "2024", "end": "2024"},  # 12 months
            {"title": "Role 2", "start": "2026-06", "end": "present"},  # Jun..Aug = 3 months
        ]
    }
    res = compute_experience_fit(
        {"min_experience_months": 20},
        cand,
        reference_date=date(2026, 8, 15),
    )
    assert res["months_used"] == 15.0
    assert res["score"] == pytest.approx(75.0)


def test_experience_skips_invalid_ranges_with_warning() -> None:
    cand = {
        "experience": [
            {"title": "Bad", "start": "2026-08", "end": "2026-01"},
            {"title": "NoEnd", "start": "2025-01"},
        ]
    }
    res = compute_experience_fit({"min_experience_months": 6}, cand)
    assert res["months_used"] == 0.0
    assert res["score"] == 0.0
    assert len(res["warnings"]) == 2


def test_merge_month_intervals_empty() -> None:
    assert merge_month_intervals([]) == []


def test_education_hierarchy_field_and_no_age_penalty() -> None:
    assert compute_education_fit({}, {"education": []})["score"] is None
    assert compute_education_fit({"education": []}, {"education": []})["score"] is None

    job_btech_cs = {"education": ["B.Tech in Computer Science"]}
    # Exact match
    assert compute_education_fit(
        job_btech_cs,
        {"education": [{"degree": "B.Tech", "field": "Computer Science", "end_year": 2027}]},
    )["score"] == 100.0
    # Higher degree, related field family
    assert compute_education_fit(
        job_btech_cs,
        {"education": [{"degree": "M.Tech", "field": "Computer Engineering", "end_year": 2001}]},
    )["score"] == 100.0
    # Doctorate without age penalty (1985 vs 2026 identical!)
    early = compute_education_fit(
        job_btech_cs,
        {"education": [{"degree": "PhD", "field": "Computer Science", "end_year": 1985}]},
    )["score"]
    recent = compute_education_fit(
        job_btech_cs,
        {"education": [{"degree": "PhD", "field": "Computer Science", "end_year": 2026}]},
    )["score"]
    assert early == recent == 100.0
    # Matching level, different field -> partial credit 80.0
    diff_field = compute_education_fit(
        job_btech_cs,
        {"education": [{"degree": "B.Tech", "field": "Civil Engineering"}]},
    )
    assert diff_field["score"] == 80.0
    # Matching level, unspecified field -> 85.0
    no_field = compute_education_fit(
        job_btech_cs,
        {"education": [{"degree": "B.Tech"}]},
    )
    assert no_field["score"] == 85.0
    # Lower degree (Diploma=2 vs Bachelor=3 -> 66.67)
    lower = compute_education_fit(
        job_btech_cs,
        {"education": [{"degree": "Diploma", "field": "Computer Science"}]},
    )
    assert lower["score"] == pytest.approx(200.0 / 3.0)
    # Missing education listed
    assert compute_education_fit(job_btech_cs, {"education": []})["score"] == 0.0
    # Bachelor vs Master
    b_vs_m = compute_education_fit(
        {"education": ["M.Sc"]},
        {"education": [{"degree": "B.Sc"}]},
    )
    assert b_vs_m["score"] == pytest.approx(75.0)


def test_education_preserves_trailing_n_in_degree_label() -> None:
    res = compute_education_fit(
        {"education": ["B.A. in Design"]},
        {"education": [{"degree": "B.A.", "field": "Design"}]},
    )
    assert res["best_candidate_degree"] == "B.A. in Design"
    assert res["score"] == 100.0


def test_education_field_substring_false_positives_fixed() -> None:
    # Known different families must NOT match via substring (e.g. 'cs' in 'physics').
    for req_field, cand_field in (
        ("CS", "Physics"),
        ("CS", "Economics"),
        ("CS", "Mathematics"),
        ("IT", "Hospitality"),
        ("AI", "Retail"),
    ):
        res = compute_education_fit(
            {"education": [f"B.Sc in {req_field}"]},
            {"education": [{"degree": "B.Sc", "field": cand_field}]},
        )
        assert res["score"] == 80.0, (req_field, cand_field, res)
        assert res["reason"] == "degree_level_met_different_field"


def test_education_generic_degree_title_of_not_parsed_as_field() -> None:
    res_ms = compute_education_fit(
        {"education": ["Master of Science"]},
        {"education": [{"degree": "M.Sc", "field": "Physics"}]},
    )
    assert res_ms["score"] == 100.0
    assert res_ms["reason"] == "degree_level_met"

    res_be = compute_education_fit(
        {"education": ["Bachelor of Engineering"]},
        {"education": [{"degree": "B.Tech", "field": "CSE"}]},
    )
    assert res_be["score"] == 100.0
    assert res_be["reason"] == "degree_level_met"

    # Explicit "of ... in <field>" still enforces the field after "in"
    res_in = compute_education_fit(
        {"education": ["Master of Science in Data Science"]},
        {"education": [{"degree": "M.Sc", "field": "Civil Engineering"}]},
    )
    assert res_in["score"] == 80.0
    assert res_in["reason"] == "degree_level_met_different_field"


def test_education_short_degree_abbreviations_reject_title_case_prose() -> None:
    for bad_text in ("As a developer", "Be fluent in Python", "Ms. Example"):
        res = compute_education_fit(
            {"education": ["Bachelor"]},
            {"education": [bad_text]},
        )
        assert res["score"] == 0.0, (bad_text, res)

    # Proper uppercase / dotted degrees still match.
    assert compute_education_fit(
        {"education": ["Master"]},
        {"education": [{"degree": "M.S."}]},
    )["score"] == 100.0
    assert compute_education_fit(
        {"education": ["Bachelor"]},
        {"education": [{"degree": "BE"}]},
    )["score"] == 100.0


def test_experience_warns_on_unparseable_start_and_invalid_total() -> None:
    res = compute_experience_fit(
        {"min_experience_months": 6},
        {
            "total_experience_months": -3,
            "experience": [{"title": "Role", "start": "not-a-date", "end": "2026-06"}],
        },
    )
    assert res["months_used"] == 0.0
    assert res["source"] == "none_provided"
    assert any("Invalid total_experience_months" in w for w in res["warnings"])
    assert any("unparseable start date" in w for w in res["warnings"])

    res_bool = compute_experience_fit(
        {"min_experience_months": 6},
        {"total_experience_months": True, "experience": []},
    )
    assert any("Invalid total_experience_months" in w for w in res_bool["warnings"])


def test_computer_applications_degree_field_matching() -> None:
    # Unrelated degrees must NOT score 100.0 against Computer Applications requirements.
    assert compute_education_fit(
        {"education": ["Bachelor of Computer Applications"]},
        {"education": [{"degree": "B.A.", "field": "History"}]},
    )["score"] == 80.0
    assert compute_education_fit(
        {"education": ["Bachelor of Computer Applications"]},
        {"education": [{"degree": "B.Tech", "field": "Civil Engineering"}]},
    )["score"] == 80.0
    assert compute_education_fit(
        {"education": ["Master of Computer Applications"]},
        {"education": [{"degree": "M.A.", "field": "English"}]},
    )["score"] == 80.0

    # Standalone BCA/MCA (no explicit field) infer computing family -> 100.0.
    assert compute_education_fit(
        {"education": ["Bachelor of Computer Applications"]},
        {"education": [{"degree": "BCA"}]},
    )["score"] == 100.0
    assert compute_education_fit(
        {"education": ["B.Tech in Computer Science"]},
        {"education": [{"degree": "BCA"}]},
    )["score"] == 100.0
    assert compute_education_fit(
        {"education": ["Master of Computer Applications"]},
        {"education": [{"degree": "MCA"}]},
    )["score"] == 100.0
