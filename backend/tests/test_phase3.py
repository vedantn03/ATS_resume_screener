"""Phase 3 automated tests: contacts, skills, education, experience, and end-to-end pipeline."""

from __future__ import annotations

import json
import sys
from datetime import date
from pathlib import Path

import jsonschema
from fastapi.testclient import TestClient

REPO_ROOT = Path(__file__).resolve().parents[2]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from backend.app.main import app  # noqa: E402
from backend.app.parsing.cleaning import clean_resume_text  # noqa: E402
from backend.app.parsing.contacts import extract_contact  # noqa: E402
from backend.app.parsing.education import extract_education  # noqa: E402
from backend.app.parsing.experience import extract_experience  # noqa: E402
from backend.app.parsing.sections import detect_sections  # noqa: E402
from backend.app.parsing.skills import extract_skills  # noqa: E402
from backend.app.schemas.candidate import Candidate  # noqa: E402

client = TestClient(app)


# --- Contact extraction tests ---


def test_extract_contact_full_indian_and_urls() -> None:
    text = (
        "Aarav Kulkarni\n"
        "Pune, India\n"
        "aarav.kulkarni@example.com | +91 98765 43210\n"
        "linkedin.com/in/aarav-kulkarni\n"
        "https://github.com/aarav-kulkarni\n"
    )
    sections = detect_sections(clean_resume_text(text))
    contact = extract_contact(text, sections)
    assert contact.name == "Aarav Kulkarni"
    assert contact.email == "aarav.kulkarni@example.com"
    assert contact.phone is not None and "98765" in contact.phone
    assert contact.location == "Pune, India"
    assert contact.linkedin == "https://linkedin.com/in/aarav-kulkarni"
    assert contact.github == "https://github.com/aarav-kulkarni"


def test_extract_contact_international_phone_and_missing_fields() -> None:
    text = "Resume\n+1 (415) 555-0199\nNo email or links here.\n"
    sections = detect_sections(clean_resume_text(text))
    contact = extract_contact(text, sections)
    assert contact.name is None  # "Resume" must not be treated as a name
    assert contact.email is None
    assert contact.phone == "+1 (415) 555-0199"
    assert contact.linkedin is None
    assert contact.github is None


# --- Skill extraction tests ---


def test_extract_skills_aliases_dedup_and_section_evidence() -> None:
    sections = {
        "skills": "Python, JS, ReactJS, Postgres, Docker",
        "projects": "Built a backend using FastAPI and python.",
    }
    skills = extract_skills("", sections)
    by_name = {s.name: s for s in skills}
    assert {"Python", "JavaScript", "React", "PostgreSQL", "Docker", "FastAPI"} <= set(by_name)
    assert by_name["JavaScript"].found_as == "JS"
    assert by_name["JavaScript"].section == "skills"
    assert by_name["FastAPI"].section == "projects"
    assert len(skills) == len(by_name)  # deduplicated canonical names


def test_extract_skills_avoids_lowercase_ambiguous_prose_false_positives() -> None:
    sections = {
        "summary": "I want to go to a great team and build ai tools responsibly."
    }
    skills = extract_skills("", sections)
    names = {s.name for s in skills}
    assert "Go" not in names
    assert "AI" not in names


# --- Education extraction tests ---


def test_extract_education_multiple_degrees_and_missing_year() -> None:
    sections = {
        "education": (
            "B.Tech in Computer Science\n"
            "Sample Institute of Technology, 2023 - 2027, 8.4 CGPA\n\n"
            "MCA\n"
            "Demo State University\n"
        ),
        "experience": "Software Intern\nJan 2025 - Dec 2025\n",
    }
    records = extract_education(sections)
    assert len(records) == 2
    assert records[0].degree == "B.Tech"
    assert records[0].graduation_year == 2027
    assert records[0].institution is not None and "Institute" in records[0].institution
    assert records[1].degree == "MCA"
    assert records[1].graduation_year is None


# --- Experience extraction & overlap calculation tests ---


def test_extract_experience_overlap_and_present_status() -> None:
    ref = date(2026, 6, 1)
    sections = {
        "experience": (
            "Backend Intern - Alpha Labs\n"
            "Jan 2025 - Jun 2025\n"
            "Built FastAPI endpoints.\n\n"
            "Junior Developer - Beta Corp\n"
            "Apr 2025 - Present\n"
            "Maintained PostgreSQL services.\n"
        ),
        "projects": "Personal App\n2022 - 2024\nNot professional employment.\n",
    }
    records, total, warnings = extract_experience(sections, today=ref)
    assert len(records) == 2
    assert records[0].duration_months == 6  # Jan 2025 .. Jun 2025 inclusive
    assert records[1].end_date == "present"
    assert records[1].duration_months == 15  # Apr 2025 .. Jun 2026 inclusive
    # Merged interval Jan 2025 .. Jun 2026 = 18 months (no double counting Apr-Jun 2025)
    assert total == 18
    assert warnings == []


def test_extract_experience_missing_and_invalid_dates() -> None:
    sections = {
        "experience": (
            "Developer - Gamma Inc\n"
            "Built internal tools.\n\n"
            "Analyst - Delta Co\n"
            "Dec 2025 - Jan 2025\n"
        )
    }
    records, total, warnings = extract_experience(sections)
    assert len(records) == 2
    assert total is None
    assert len(warnings) == 2


# --- End-to-end API & JSON Schema validation + mini skill eval ---


def test_end_to_end_analyze_validates_against_json_schema() -> None:
    schema = json.loads(
        (REPO_ROOT / "contracts" / "candidate.schema.json").read_text(encoding="utf-8")
    )
    resume = (
        "Meera Nair\n"
        "Bengaluru, India\n"
        "meera.nair@example.com | +91 91234 56789\n"
        "https://github.com/meera-nair\n\n"
        "Technical Skills:\n"
        "Python, SQL, Postgres, Docker, ReactJS\n\n"
        "Experience:\n"
        "Data Analyst - Northstar Demo\n"
        "06/2024 - 12/2025\n"
        "Maintained SQL analytics views.\n\n"
        "Education:\n"
        "B.Sc in Computer Science\n"
        "National Demo College, 2024\n"
    )
    resp = client.post("/api/analyze", json={"resumeText": resume})
    assert resp.status_code == 200
    data = resp.json()
    jsonschema.validate(instance=data, schema=schema)
    candidate = Candidate.model_validate(data)
    assert candidate.contact.name == "Meera Nair"
    assert candidate.contact.email == "meera.nair@example.com"
    assert {s.name for s in candidate.skills} >= {"Python", "SQL", "PostgreSQL", "Docker", "React"}
    assert candidate.education[0].degree == "B.Sc"
    assert candidate.education[0].graduation_year == 2024
    assert candidate.total_experience_months == 19


def test_experience_individual_fields_and_supported_date_formats() -> None:
    ref = date(2026, 6, 1)
    sections = {
        "experience": (
            "Software Engineering Intern at Alpha Labs\n"
            "Jan 2024 \u2013 Dec 2024\n"
            "- Built FastAPI endpoints.\n"
            "- Wrote automated pytest checks.\n\n"
            "Backend Developer\n"
            "06/2023 - 12/2023\n"
            "Maintained PostgreSQL migrations.\n\n"
            "CloudOps Demo\n"
            "Apr 2025 - Present\n"
            "Supported Docker deployments.\n"
        ),
        "projects": (
            "Academic Resume Screener\n"
            "Jan 2022 - Dec 2022\n"
            "Built for semester coursework.\n"
        ),
    }
    records, total, warnings = extract_experience(sections, today=ref)
    assert len(records) == 3
    assert warnings == []

    # Record 1: internship with all fields populated
    r1 = records[0]
    assert r1.title == "Software Engineering Intern"
    assert r1.company == "Alpha Labs"
    assert r1.start_date == "2024-01"
    assert r1.end_date == "2024-12"
    assert r1.duration_months == 12
    assert r1.description == "Built FastAPI endpoints. Wrote automated pytest checks."

    # Record 2: missing company, MM/YYYY format
    r2 = records[1]
    assert r2.title == "Backend Developer"
    assert r2.company is None
    assert r2.start_date == "2023-06"
    assert r2.end_date == "2023-12"
    assert r2.duration_months == 7
    assert r2.description == "Maintained PostgreSQL migrations."

    # Record 3: missing title (company only), current employment
    r3 = records[2]
    assert r3.title is None
    assert r3.company == "CloudOps Demo"
    assert r3.start_date == "2025-04"
    assert r3.end_date == "present"
    assert r3.duration_months == 15
    assert r3.description == "Supported Docker deployments."

    # Total = 7 + 12 + 15 = 34 months (projects in 2022 excluded)
    assert total == 34
