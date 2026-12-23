"""Phase 2 automated tests: FastAPI endpoints, validation, cleaning, and section detection."""

from __future__ import annotations

import sys
from pathlib import Path

from fastapi.testclient import TestClient

REPO_ROOT = Path(__file__).resolve().parents[2]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from backend.app.config import settings  # noqa: E402
from backend.app.main import app  # noqa: E402
from backend.app.parsing.cleaning import clean_resume_text  # noqa: E402
from backend.app.parsing.sections import detect_sections  # noqa: E402
from backend.app.schemas.candidate import Candidate  # noqa: E402

client = TestClient(app)


# --- API & validation tests ---


def test_health_endpoint() -> None:
    response = client.get("/api/health")
    assert response.status_code == 200
    assert response.json() == {
        "status": "ok",
        "service": "talent-screening-backend",
    }


def test_analyze_resume_success_matches_candidate_contract() -> None:
    sample_resume = (
        "Summary:\n"
        "Computer Science student focused on backend APIs.\n\n"
        "Technical Skills\n"
        "• Python   SQL\tFastAPI\n\n"
        "Experience\n"
        "Software Developer Intern (2025)\n\n"
        "Education\n"
        "B.Tech Computer Science, 2027\n\n"
        "Projects\n"
        "Resume Screening Platform\n"
    )
    response = client.post("/api/analyze", json={"resumeText": sample_resume})
    assert response.status_code == 200
    body = response.json()

    validated = Candidate.model_validate(body)
    assert validated.schema_version == "0.1"
    assert validated.candidate_id.startswith("tmp-")
    assert {s.name for s in validated.skills} >= {"Python", "SQL", "FastAPI"}
    assert len(validated.experience) == 1
    assert len(validated.education) == 1
    assert "summary" in validated.sections
    assert "skills" in validated.sections
    assert "experience" in validated.sections
    assert "education" in validated.sections
    assert "projects" in validated.sections


def test_analyze_empty_and_whitespace_return_empty_text_error() -> None:
    for bad_text in ("", "   ", "\n\t\r\n"):
        response = client.post("/api/analyze", json={"resumeText": bad_text})
        assert response.status_code == 400
        body = response.json()
        assert body["code"] == "EMPTY_TEXT"
        assert isinstance(body["error"], str) and body["error"]


def test_analyze_missing_or_invalid_body_returns_invalid_input() -> None:
    for payload in ({}, {"resumeText": 12345}, {"other": "value"}):
        response = client.post("/api/analyze", json=payload)
        assert response.status_code == 400
        body = response.json()
        assert body["code"] == "INVALID_INPUT"
        assert isinstance(body["error"], str) and body["error"]


def test_analyze_text_too_large_returns_413() -> None:
    oversized = "A" * (settings.max_resume_text_length + 1)
    response = client.post("/api/analyze", json={"resumeText": oversized})
    assert response.status_code == 413
    body = response.json()
    assert body["code"] == "TEXT_TOO_LARGE"
    assert isinstance(body["error"], str) and body["error"]


# --- Cleaning tests ---


def test_clean_resume_text_normalizes_whitespace_line_endings_and_bullets() -> None:
    raw = (
        "Summary\r\n"
        "  Built   REST\t\tAPIs   in  2025.  \r\n"
        "\r\n\r\n\r\n"
        "• Python, SQL, FastAPI\r"
        "▪ Email: user@example.com\n"
    )
    cleaned = clean_resume_text(raw)
    assert "\r" not in cleaned
    assert "\n\n\n" not in cleaned
    assert "Built REST APIs in 2025." in cleaned
    assert "- Python, SQL, FastAPI" in cleaned
    assert "- Email: user@example.com" in cleaned


# --- Section detection tests ---


def test_detect_sections_handles_variations_case_and_punctuation() -> None:
    text = (
        "Aarav Kulkarni\n"
        "aarav@example.com\n\n"
        "CAREER OBJECTIVE:\n"
        "Seeking a backend engineering internship.\n\n"
        "Core Competencies -\n"
        "Python, PostgreSQL, Docker\n\n"
        "Internships\n"
        "Worked on API development and testing.\n\n"
        "Academic Qualifications\n"
        "B.Tech Computer Science\n\n"
        "Courses:\n"
        "Database Systems\n\n"
        "Awards\n"
        "Hackathon Finalist 2025\n"
    )
    sections = detect_sections(text)
    assert sections["header"].startswith("Aarav Kulkarni")
    assert "summary" in sections
    assert "skills" in sections
    assert "experience" in sections
    assert "education" in sections
    assert "certifications" in sections
    assert "achievements" in sections


def test_detect_sections_ignores_ordinary_sentences_and_missing_sections() -> None:
    text = (
        "Experienced in building scalable backend services and APIs using Python.\n"
        "No headings are present in this short note.\n"
    )
    sections = detect_sections(text)
    assert "skills" not in sections
    assert "experience" not in sections
    assert "header" in sections
