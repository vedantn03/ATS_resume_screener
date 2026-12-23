"""End-to-end integration tests wiring Member 3's matching module to Member 4's backend."""

from __future__ import annotations

import json
import sys
from collections.abc import Generator
from pathlib import Path

import jsonschema
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, event
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

REPO_ROOT = Path(__file__).resolve().parents[2]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from backend.app.db.base import Base  # noqa: E402
from backend.app.db.session import get_db  # noqa: E402
from backend.app.main import app  # noqa: E402
from backend.app.schemas.match import MatchResult  # noqa: E402


@pytest.fixture()
def db_session() -> Generator[Session, None, None]:
    test_engine = create_engine(
        "sqlite+pysqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
        future=True,
    )

    @event.listens_for(test_engine, "connect")
    def _enable_sqlite_fks(dbapi_conn, _connection_record) -> None:
        cursor = dbapi_conn.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()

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


def test_real_member3_matcher_end_to_end_via_api(client: TestClient) -> None:
    schema = json.loads(
        (REPO_ROOT / "contracts" / "match_result.schema.json").read_text(encoding="utf-8")
    )

    # Create a job requiring Python, SQL, Docker, 12 months experience, B.Tech
    job_resp = client.post(
        "/api/jobs",
        json={
            "title": "Backend Engineer",
            "text": (
                "Required Skills:\n"
                "Python, SQL, Docker\n\n"
                "Minimum Experience:\n"
                "1 year\n\n"
                "Education:\n"
                "B.Tech in Computer Science\n"
            ),
        },
    )
    assert job_resp.status_code == 201
    job = job_resp.json()

    # Strong candidate
    strong = client.post(
        "/api/candidates",
        json={
            "candidate_id": "tmp-strong",
            "contact": {"name": "Strong Candidate", "email": "strong@example.com"},
            "skills": [
                {"name": "Python", "found_as": "Python", "section": "skills"},
                {"name": "SQL", "found_as": "SQL", "section": "skills"},
                {"name": "Docker", "found_as": "Docker", "section": "skills"},
            ],
            "education": [{"degree": "B.Tech", "field_of_study": "Computer Science"}],
            "experience": [
                {
                    "title": "Backend Developer",
                    "company": "Alpha Corp",
                    "start_date": "2024-01",
                    "end_date": "2025-12",
                    "duration_months": 24,
                    "description": "Built Python SQL Docker microservices.",
                }
            ],
            "total_experience_months": 24,
            "sections": {"projects": "Built backend APIs using Python, SQL, and Docker."},
        },
    ).json()

    # Weak candidate
    weak = client.post(
        "/api/candidates",
        json={
            "candidate_id": "tmp-weak",
            "contact": {"name": "Weak Candidate", "email": "weak@example.com"},
            "skills": [{"name": "HTML", "found_as": "HTML", "section": "skills"}],
            "education": [{"degree": "Diploma", "field_of_study": "IT"}],
            "total_experience_months": 0,
            "sections": {"projects": "Built static HTML landing pages."},
        },
    ).json()

    # Run default (real Member 3) matcher
    match_resp = client.post(f"/api/jobs/{job['job_id']}/match")
    assert match_resp.status_code == 200
    results = match_resp.json()
    assert len(results) == 2

    for item in results:
        jsonschema.validate(instance=item, schema=schema)
        MatchResult.model_validate(item)
        assert item["is_mock"] is False
        assert item["scores"]["skill"] is not None
        assert item["scores"]["experience"] is not None
        assert item["scores"]["education"] is not None

    assert results[0]["candidate_id"] == strong["candidate_id"]
    assert results[0]["rank"] == 1
    assert results[1]["candidate_id"] == weak["candidate_id"]
    assert results[1]["rank"] == 2
    assert results[0]["overall_score"] > results[1]["overall_score"]

    # Recruiter action preserves real score and persists
    patch_resp = client.patch(
        f"/api/jobs/{job['job_id']}/results/{strong['candidate_id']}",
        json={"status": "shortlisted"},
    )
    assert patch_resp.status_code == 200
    assert patch_resp.json()["status"] == "shortlisted"
    assert patch_resp.json()["overall_score"] == results[0]["overall_score"]
    assert patch_resp.json()["is_mock"] is False


def test_real_matcher_bias_and_pii_invariance(client: TestClient) -> None:
    job = client.post(
        "/api/jobs",
        json={
            "title": "Python Developer",
            "text": "Required Skills:\nPython, SQL\nEducation:\nB.Tech",
        },
    ).json()

    def _post(name: str, email: str, phone: str, location: str) -> str:
        return client.post(
            "/api/candidates",
            json={
                "candidate_id": "tmp",
                "contact": {
                    "name": name,
                    "email": email,
                    "phone": phone,
                    "location": location,
                },
                "skills": [{"name": "Python", "found_as": "Python", "section": "skills"}],
                "education": [{"degree": "B.Tech", "field_of_study": "Computer Science"}],
                "sections": {"summary": "Developed REST APIs with Python."},
            },
        ).json()["candidate_id"]

    c1 = _post("Aarav Kulkarni", "aarav@example.com", "+91 98765 43210", "Pune, India")
    c2 = _post("Priya Sharma", "priya@example.com", "+91 91234 56789", "Delhi, India")

    results = client.post(f"/api/jobs/{job['job_id']}/match").json()
    by_id = {r["candidate_id"]: r for r in results}
    assert by_id[c1]["overall_score"] == by_id[c2]["overall_score"]
    assert by_id[c1]["scores"] == by_id[c2]["scores"]
