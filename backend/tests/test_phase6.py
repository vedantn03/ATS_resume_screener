"""Phase 6 automated tests: matching adapter, mock matcher, persistence, and APIs.

Uses an explicit, isolated in-memory SQLite database via FastAPI dependency
override on ``get_db``. Does not substitute for live PostgreSQL verification.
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
from backend.app.schemas.candidate import Candidate, CandidateContact, CandidateSkill  # noqa: E402
from backend.app.schemas.job import ParsedJob  # noqa: E402
from backend.app.schemas.match import MatchResult  # noqa: E402
from backend.app.services.matching_adapter import (  # noqa: E402
    MatcherOutputError,
    run_matcher,
)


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


def _create_job(client: TestClient) -> dict:
    resp = client.post(
        "/api/jobs",
        json={
            "title": "Backend Engineer",
            "text": "Required Skills:\nPython, SQL, Docker",
        },
    )
    assert resp.status_code == 201
    return resp.json()


def _create_candidate(client: TestClient, name: str, skills: list[str]) -> dict:
    resp = client.post(
        "/api/candidates",
        json={
            "candidate_id": "tmp",
            "contact": {"name": name, "email": f"{name.lower()}@example.com"},
            "skills": [{"name": s, "found_as": s, "section": "skills"} for s in skills],
        },
    )
    assert resp.status_code == 201
    return resp.json()


def test_matching_ranks_deterministically_persists_and_labels_mock(client: TestClient) -> None:
    from backend.app.config import settings

    schema = json.loads(
        (REPO_ROOT / "contracts" / "match_result.schema.json").read_text(encoding="utf-8")
    )
    job = _create_job(client)
    c1 = _create_candidate(client, "Alpha", ["Python"])
    c2 = _create_candidate(client, "Beta", ["Python", "SQL", "Docker"])

    # Before matching is run, results list is empty.
    pre = client.get(f"/api/jobs/{job['job_id']}/results")
    assert pre.status_code == 200
    assert pre.json() == []

    # Run explicitly in mock mode to verify deterministic mock matcher & is_mock=True.
    with patch.object(settings, "matcher_backend", "mock"):
        run1 = client.post(f"/api/jobs/{job['job_id']}/match")
        assert run1.status_code == 200
        results1 = run1.json()
        assert len(results1) == 2

        for item in results1:
            jsonschema.validate(instance=item, schema=schema)
            MatchResult.model_validate(item)
            assert item["is_mock"] is True

        # Beta (3/3 skills) must rank #1 ahead of Alpha (1/3 skills).
        assert results1[0]["candidate_id"] == c2["candidate_id"]
        assert results1[0]["rank"] == 1
        assert results1[0]["overall_score"] == 100.0
        assert results1[1]["candidate_id"] == c1["candidate_id"]
        assert results1[1]["rank"] == 2
        assert results1[1]["missing_skills"] == ["SQL", "Docker"]

        run2 = client.post(f"/api/jobs/{job['job_id']}/match")
        assert run2.status_code == 200
        assert run2.json() == results1

    stored = client.get(f"/api/jobs/{job['job_id']}/results")
    assert stored.status_code == 200
    assert stored.json() == results1


def test_matching_strips_candidate_pii_before_calling_matcher() -> None:
    captured_candidates: list[dict] = []

    def spy_matcher(job: dict, candidates: list[dict]) -> list[dict]:
        captured_candidates.extend(candidates)
        return [
            {
                "schema_version": "0.1",
                "job_id": job["job_id"],
                "candidate_id": c["candidate_id"],
                "rank": 1,
                "overall_score": 50.0,
                "is_mock": True,
            }
            for c in candidates
        ]

    job = ParsedJob(job_id="j_1", title="Backend", required_skills=["Python"])
    candidate = Candidate(
        candidate_id="c_1",
        contact=CandidateContact(
            name="Private Name",
            email="private@example.com",
            phone="+91 99999 00000",
            location="Secret City",
        ),
        skills=[CandidateSkill(name="Python", found_as="Python", section="skills")],
    )
    run_matcher(job, [candidate], matcher=spy_matcher)
    assert len(captured_candidates) == 1
    assert "contact" not in captured_candidates[0]
    assert "email" not in captured_candidates[0]
    assert "phone" not in captured_candidates[0]
    assert "name" not in captured_candidates[0]


def test_matching_missing_job_and_no_candidates(client: TestClient) -> None:
    assert client.post("/api/jobs/j_missing/match").status_code == 404
    assert client.get("/api/jobs/j_missing/results").status_code == 404

    job = _create_job(client)
    empty_run = client.post(f"/api/jobs/{job['job_id']}/match")
    assert empty_run.status_code == 200
    assert empty_run.json() == []


def test_invalid_matcher_output_rejected_safely() -> None:
    job = ParsedJob(job_id="j_1", title="Dev", required_skills=["Python"])
    cand = Candidate(candidate_id="c_1")

    def bad_matcher(_job: dict, _cands: list[dict]) -> list[dict]:
        return [{"job_id": "j_1", "candidate_id": "c_1", "overall_score": 999}]

    with pytest.raises(MatcherOutputError):
        run_matcher(job, [cand], matcher=bad_matcher)


def test_match_database_error_handled_safely(client: TestClient, db_session: Session) -> None:
    job = _create_job(client)
    _create_candidate(client, "Gamma", ["Python"])
    with patch.object(db_session, "commit", side_effect=SQLAlchemyError("db fail")):
        resp = client.post(f"/api/jobs/{job['job_id']}/match")
    assert resp.status_code == 500
    assert resp.json()["code"] == "DATABASE_ERROR"
