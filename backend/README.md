# Backend — Phases 1 to 4

FastAPI backend foundation, shared data contracts (v0.1), resume analysis pipeline (`POST /api/analyze`), and PostgreSQL/SQLAlchemy persistence layer (`POST/GET /api/candidates`) for the **AI-Powered Intelligent Talent Screening and Candidate Ranking Platform** (C-DAC Problem Statement No. 20).

> **Important:** The current API does not yet include authentication/access control and is **not production-ready** for unrestricted access to candidate personal data.

## Prerequisites
- Python 3.11+ (tested locally with Python 3.14.7)
- PostgreSQL 15+ (for persistent development/production storage)

## Environment Configuration
Copy `backend/.env.example` to `backend/.env` and set your local values (`.env` is gitignored):

```env
DATABASE_URL=postgresql+psycopg://postgres:CHANGE_ME@localhost:5432/ats_screener
APP_ENV=development
DEBUG=true
API_PREFIX=/api
```

## Database Setup (PostgreSQL)
1. Create the database in PostgreSQL:
   ```sql
   CREATE DATABASE ats_screener;
   ```
2. Recommended schema migration tool: install `alembic` when initializing production migrations (`alembic init backend/alembic`, configure `target_metadata = Base.metadata`, then `alembic revision --autogenerate -m "init candidates"` and `alembic upgrade head`). For rollback use `alembic downgrade -1`.

## Running the Backend
From the repository root using the project virtual environment:

```powershell
.venv\Scripts\python.exe -m uvicorn backend.app.main:app --reload
```

- Swagger UI: `http://127.0.0.1:8000/docs`

## API Endpoints

| Method | Path | Description |
| --- | --- | --- |
| `GET` | `/api/health` | Service liveness check |
| `POST` | `/api/analyze` | Clean, segment, and extract structured `Candidate` v0.1 (non-persistent; compatible with `app.js`) |
| `POST` | `/api/candidates` | Persist a validated `Candidate` v0.1 payload transactionally (`201 Created`) |
| `GET` | `/api/candidates/{candidate_id}` | Retrieve a stored candidate and related records (`404` if missing) |
| `GET` | `/api/candidates?limit=20&offset=0` | List stored candidates with bounded pagination (`limit`: 1–100) |

## Running Automated Tests
```powershell
.venv\Scripts\pytest.exe backend/tests/test_phase1.py backend/tests/test_phase2.py backend/tests/test_phase3.py backend/tests/test_phase4.py -v
```
*Note:* `test_phase4.py` uses an explicit, isolated in-memory SQLite database via FastAPI's `get_db` dependency override. It verifies ORM relationships, repository transactions, rollback behavior, and API contract compatibility, and does **not** substitute for live PostgreSQL integration verification.
