"""Phase 5 automated tests: job description parser and /api/jobs persistence endpoints.

Uses an explicit, isolated in-memory SQLite database via FastAPI dependency
override on ``get_db``. Does not modify production PostgreSQL configuration.
"""

from __future__ import annotations

import json
import sys
from collections.abc import Generator
from pathlib import Path
from unittest.mock import patch

import jsonschema
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

REPO_ROOT = Path(__file__).resolve().parents[2]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from backend.app.db.base import Base  # noqa: E402
from backend.app.db.session import get_db  # noqa: E402
from backend.app.main import app  # noqa: E402
from backend.app.parsing.jobs import parse_job_description  # noqa: E402
from backend.app.schemas.job import ParsedJob  # noqa: E402


@pytest.fixture()
def db_session() -> Generator[Session, None, None]:
    test_engine = create_engine(
        "sqlite+pysqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
        future=True,
    )
    TestingSessionLocal = sessionmaker(
        bind=test_engine,
        autoflush=False,
        autocommit=False,
        expire_on_commit=False,
    )
    Base.metadata.create_all(bind=test_engine)
    session = TestingSessionLocal()
    try:
        yield session
    finally:
        session.close()
        Base.metadata.drop_all(bind=test_engine)
        test_engine.dispose()


@pytest.fixture()
def client(db_session: Session) -> Generator[TestClient, None, None]:
    def _override_get_db() -> Generator[Session, None, None]:
        yield db_session

    app.dependency_overrides[get_db] = _override_get_db
    try:
        yield TestClient(app)
    finally:
        app.dependency_overrides.clear()


# --- Parser tests ---


def test_parse_job_description_extracts_required_preferred_exp_and_education() -> None:
    text = (
        "Required Skills:\n"
        "- Python, SQL, Postgres, FastAPI\n\n"
        "Good to Have:\n"
        "- Docker, Python, AWS\n\n"
        "Minimum Experience:\n"
        "2+ years of backend engineering experience.\n\n"
        "Qualification:\n"
        "B.Tech or MCA in Computer Science.\n"
    )
    parsed = parse_job_description("Backend Engineer", text)
    assert parsed.title == "Backend Engineer"
    assert {"Python", "SQL", "PostgreSQL", "FastAPI"} <= set(parsed.required_skills)
    # Python is required so it must not be duplicated into preferred_skills.
    assert "Python" not in parsed.preferred_skills
    assert {"Docker", "AWS"} <= set(parsed.preferred_skills)
    assert parsed.min_experience_months == 24
    assert {"B.Tech", "MCA"} <= set(parsed.education)
    assert parsed.raw_text == text
    assert parsed.warnings == []


def test_parse_job_description_missing_fields_emit_warnings_without_inventing() -> None:
    parsed = parse_job_description("Generalist", "Join our growing team and collaborate well.")
    assert parsed.required_skills == []
    assert parsed.preferred_skills == []
    assert parsed.min_experience_months is None
    assert parsed.education == []
    assert len(parsed.warnings) == 4


def test_parse_job_description_fresher_maps_to_zero_months() -> None:
    parsed = parse_job_description("Intern", "Freshers welcome. Must have: Python.")
    assert parsed.min_experience_months == 0


# --- API & persistence tests ---


def test_create_get_and_list_jobs(client: TestClient) -> None:
    schema = json.loads(
        (REPO_ROOT / "contracts" / "job.schema.json").read_text(encoding="utf-8")
    )
    empty = client.get("/api/jobs")
    assert empty.status_code == 200
    assert empty.json() == []

    payload = {
        "title": "Backend Developer Intern",
        "text": "Required Skills:\nPython, SQL\nPreferred Skills:\nDocker\nExperience: 6 months\nEducation: B.Tech",
    }
    created = client.post("/api/jobs", json=payload)
    assert created.status_code == 201
    job = created.json()
    jsonschema.validate(instance=job, schema=schema)
    ParsedJob.model_validate(job)
    assert job["job_id"].startswith("j_")
    assert job["min_experience_months"] == 6
    assert "Python" in job["required_skills"]
    assert "Docker" in job["preferred_skills"]

    fetched = client.get(f"/api/jobs/{job['job_id']}")
    assert fetched.status_code == 200
    assert fetched.json() == job

    listing = client.get("/api/jobs?limit=10&offset=0")
    assert listing.status_code == 200
    assert len(listing.json()) == 1


def test_get_missing_job_returns_404(client: TestClient) -> None:
    resp = client.get("/api/jobs/j_missing")
    assert resp.status_code == 404
    assert resp.json()["code"] == "NOT_FOUND"


def test_create_job_rejects_empty_and_invalid_inputs(client: TestClient) -> None:
    assert client.post("/api/jobs", json={"title": "  ", "text": "Python"}).status_code == 400
    assert client.post("/api/jobs", json={"title": "Role", "text": "   "}).status_code == 400
    assert client.post("/api/jobs", json={"title": "Only title"}).status_code == 400


def test_create_job_handles_database_error_safely(client: TestClient, db_session: Session) -> None:
    with patch.object(db_session, "commit", side_effect=SQLAlchemyError("db down")):
        resp = client.post(
            "/api/jobs",
            json={"title": "Dev", "text": "Required Skills:\nPython"},
        )
    assert resp.status_code == 500
    assert resp.json()["code"] == "DATABASE_ERROR"
