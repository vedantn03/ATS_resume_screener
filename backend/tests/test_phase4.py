"""Phase 4 automated tests: SQLAlchemy models, repository, service, and candidates API.

NOTE: These tests use an explicit, isolated SQLite database configured only
for the test environment (via FastAPI dependency override on ``get_db``).
They do not modify production PostgreSQL configuration and do not substitute
for live PostgreSQL integration testing.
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
from sqlalchemy import create_engine, event
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

REPO_ROOT = Path(__file__).resolve().parents[2]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from backend.app.db.base import Base  # noqa: E402
from backend.app.db.session import get_db  # noqa: E402
from backend.app.main import app  # noqa: E402
from backend.app.models.candidate import CandidateRecord  # noqa: E402
from backend.app.repositories.candidate_repository import CandidateRepository  # noqa: E402
from backend.app.schemas.candidate import Candidate  # noqa: E402


@pytest.fixture()
def db_session() -> Generator[Session, None, None]:
    """Create a fresh isolated in-memory SQLite database per test."""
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
    """Provide a TestClient wired to the isolated test DB session."""

    def _override_get_db() -> Generator[Session, None, None]:
        yield db_session

    app.dependency_overrides[get_db] = _override_get_db
    try:
        yield TestClient(app)
    finally:
        app.dependency_overrides.clear()


def _sample_candidate_payload(client_id: str = "tmp-client-id") -> dict:
    return {
        "schema_version": "0.1",
        "candidate_id": client_id,
        "contact": {
            "name": "Aarav Kulkarni",
            "email": "aarav.kulkarni@example.com",
            "phone": "+91 98765 43210",
            "location": "Pune, India",
            "linkedin": "https://linkedin.com/in/aarav-kulkarni",
            "github": "https://github.com/aarav-kulkarni",
        },
        "skills": [
            {"name": "Python", "found_as": "Python", "section": "skills"},
            {"name": "JavaScript", "found_as": "JS", "section": "projects"},
        ],
        "education": [
            {
                "degree": "B.Tech",
                "field_of_study": "Computer Science",
                "institution": "Sample Institute of Technology",
                "graduation_year": 2027,
                "grade": "8.4 CGPA",
            },
            {
                "degree": "Diploma",
                "field_of_study": "Information Technology",
                "institution": "Demo Polytechnic",
                "graduation_year": 2023,
                "grade": "88%",
            },
        ],
        "experience": [
            {
                "title": "Software Engineering Intern",
                "company": "Alpha Labs",
                "start_date": "2025-01",
                "end_date": "2025-06",
                "duration_months": 6,
                "description": "Built FastAPI endpoints.",
            },
            {
                "title": "Backend Developer",
                "company": "Beta Systems",
                "start_date": "2025-07",
                "end_date": "present",
                "duration_months": 12,
                "description": "Maintained PostgreSQL services.",
            },
        ],
        "total_experience_months": 18,
        "sections": {"skills": "Python, JS", "projects": "Resume Screener"},
        "warnings": ["Synthetic test record."],
    }


def test_create_and_retrieve_candidate_round_trip(client: TestClient) -> None:
    schema = json.loads(
        (REPO_ROOT / "contracts" / "candidate.schema.json").read_text(encoding="utf-8")
    )
    payload = _sample_candidate_payload()
    create_resp = client.post("/api/candidates", json=payload)
    assert create_resp.status_code == 201
    saved = create_resp.json()

    # Server must assign a stable ID rather than blindly trusting client ID.
    assert saved["candidate_id"] != payload["candidate_id"]
    assert saved["candidate_id"].startswith("c_")
    jsonschema.validate(instance=saved, schema=schema)
    Candidate.model_validate(saved)

    get_resp = client.get(f"/api/candidates/{saved['candidate_id']}")
    assert get_resp.status_code == 200
    retrieved = get_resp.json()
    assert retrieved == saved
    assert len(retrieved["skills"]) == 2
    assert len(retrieved["education"]) == 2
    assert len(retrieved["experience"]) == 2
    assert retrieved["total_experience_months"] == 18


def test_get_nonexistent_candidate_returns_404(client: TestClient) -> None:
    resp = client.get("/api/candidates/c_doesnotexist")
    assert resp.status_code == 404
    body = resp.json()
    assert body["code"] == "NOT_FOUND"


def test_list_candidates_and_pagination(client: TestClient) -> None:
    created_ids = []
    for i in range(3):
        p = _sample_candidate_payload(f"tmp-{i}")
        p["contact"]["name"] = f"Candidate {i}"
        resp = client.post("/api/candidates", json=p)
        assert resp.status_code == 201
        created_ids.append(resp.json()["candidate_id"])

    page1 = client.get("/api/candidates?limit=2&offset=0")
    assert page1.status_code == 200
    assert len(page1.json()) == 2

    page2 = client.get("/api/candidates?limit=2&offset=2")
    assert page2.status_code == 200
    assert len(page2.json()) == 1

    returned_ids = {c["candidate_id"] for c in page1.json() + page2.json()}
    assert returned_ids == set(created_ids)


def test_nullable_optional_fields_persist_cleanly(client: TestClient) -> None:
    minimal = {"candidate_id": "tmp-min"}
    resp = client.post("/api/candidates", json=minimal)
    assert resp.status_code == 201
    saved = resp.json()
    assert saved["contact"]["name"] is None
    assert saved["contact"]["email"] is None
    assert saved["skills"] == []
    assert saved["education"] == []
    assert saved["experience"] == []
    assert saved["total_experience_months"] is None


def test_invalid_candidate_payload_rejected(client: TestClient) -> None:
    resp = client.post(
        "/api/candidates",
        json={"candidate_id": "tmp-bad", "total_experience_months": -5},
    )
    assert resp.status_code == 400
    assert resp.json()["code"] == "INVALID_INPUT"


def test_repository_rolls_back_on_commit_failure(db_session: Session) -> None:
    repo = CandidateRepository(db_session)
    record = CandidateRecord(id="c_rollback", schema_version="0.1")
    with patch.object(db_session, "commit", side_effect=SQLAlchemyError("boom")):
        with pytest.raises(SQLAlchemyError):
            repo.create(record)
    # Nothing should have been persisted after rollback.
    assert repo.get_by_id("c_rollback") is None
