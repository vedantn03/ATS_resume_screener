"""Phase 7B automated tests: candidate search, candidate delete, and match status PATCH."""

from __future__ import annotations

import sys
from collections.abc import Generator
from pathlib import Path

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


def _create_candidate(client: TestClient, name: str, location: str, skills: list[str]) -> dict:
    resp = client.post(
        "/api/candidates",
        json={
            "candidate_id": "tmp",
            "contact": {"name": name, "location": location},
            "skills": [{"name": s, "found_as": s, "section": "skills"} for s in skills],
        },
    )
    assert resp.status_code == 201
    return resp.json()


def test_candidate_search_by_name_skill_and_pagination(client: TestClient) -> None:
    _create_candidate(client, "Aarav Kulkarni", "Pune, India", ["Python", "FastAPI"])
    _create_candidate(client, "Meera Nair", "Bengaluru, India", ["Python", "Docker"])
    _create_candidate(client, "Rohan Verma", "Delhi, India", ["React", "TypeScript"])

    # Search by skill with pagination
    p1 = client.get("/api/candidates?search=python&limit=1&offset=0")
    assert p1.status_code == 200
    assert len(p1.json()) == 1

    p2 = client.get("/api/candidates?search=python&limit=1&offset=1")
    assert p2.status_code == 200
    assert len(p2.json()) == 1
    assert p1.json()[0]["candidate_id"] != p2.json()[0]["candidate_id"]

    # Search by name
    by_name = client.get("/api/candidates?search=rohan")
    assert by_name.status_code == 200
    assert len(by_name.json()) == 1
    assert by_name.json()[0]["contact"]["name"] == "Rohan Verma"

    # No results
    none = client.get("/api/candidates?search=nonexistent-skill-xyz")
    assert none.status_code == 200
    assert none.json() == []

    # Empty search behaves like normal listing
    empty_search = client.get("/api/candidates?search=   ")
    assert empty_search.status_code == 200
    assert len(empty_search.json()) == 3


def test_delete_candidate_and_missing_404(client: TestClient) -> None:
    cand = _create_candidate(client, "Temp Candidate", "Pune, India", ["Python"])
    cid = cand["candidate_id"]

    del_resp = client.delete(f"/api/candidates/{cid}")
    assert del_resp.status_code == 200
    assert del_resp.json() == {"deleted": True, "candidate_id": cid}

    assert client.get(f"/api/candidates/{cid}").status_code == 404
    assert client.delete(f"/api/candidates/{cid}").status_code == 404


def test_patch_match_result_status_shortlist_reject_and_errors(client: TestClient) -> None:
    job = client.post(
        "/api/jobs",
        json={"title": "Backend Intern", "text": "Required Skills:\nPython"},
    ).json()
    cand = _create_candidate(client, "Aarav Kulkarni", "Pune, India", ["Python"])

    match_resp = client.post(f"/api/jobs/{job['job_id']}/match")
    assert match_resp.status_code == 200
    original = match_resp.json()[0]

    # Shortlist
    shortlist = client.patch(
        f"/api/jobs/{job['job_id']}/results/{cand['candidate_id']}",
        json={"status": "shortlisted"},
    )
    assert shortlist.status_code == 200
    s_body = shortlist.json()
    assert s_body["status"] == "shortlisted"
    assert s_body["overall_score"] == original["overall_score"]
    assert s_body["rank"] == original["rank"]
    assert s_body["evidence"] == original["evidence"]

    # Reject
    reject = client.patch(
        f"/api/jobs/{job['job_id']}/results/{cand['candidate_id']}",
        json={"status": "rejected"},
    )
    assert reject.status_code == 200
    assert reject.json()["status"] == "rejected"

    # Invalid status
    bad_status = client.patch(
        f"/api/jobs/{job['job_id']}/results/{cand['candidate_id']}",
        json={"status": "hired"},
    )
    assert bad_status.status_code == 400
    assert bad_status.json()["code"] == "INVALID_INPUT"

    # Missing job or candidate result
    assert (
        client.patch(
            f"/api/jobs/j_missing/results/{cand['candidate_id']}",
            json={"status": "shortlisted"},
        ).status_code
        == 404
    )
    assert (
        client.patch(
            f"/api/jobs/{job['job_id']}/results/c_missing",
            json={"status": "shortlisted"},
        ).status_code
        == 404
    )
