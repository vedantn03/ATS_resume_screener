# TalentLens — Recruiter Dashboard (Member 2 module)

Recruiter scoreboard for the AI-Powered Intelligent Talent Screening platform
(C-DAC problem statement 20). Lives in `frontend/dashboard/` and is isolated
from the root resume-parser page. **This module runs on the real team backend
only — it contains no mock data, no sample fixtures and no offline fallback.**
Jobs, candidates, match results, rankings, skill gaps, evidence and recruiter
statuses are read from (and written through) the shared FastAPI backend and its
database. If the backend is unreachable, screens show a connection error with a
retry action; missing scores render as N/A; empty databases render empty states.

## Screens

| Route | Purpose |
| --- | --- |
| `/` | Overview: database-backed totals, average match score, shortlisted/awaiting-review counts, score distribution chart, jobs summary, top-ranked candidates, recruiter decision activity |
| `/jobs` | Jobs stored by the backend (parsed requirements), job creation via `POST /api/jobs`, run matching per job, job details incl. stored raw description |
| `/candidates` | Ranked leaderboard from `GET /api/jobs/{id}/results`: search, score/status filters, sortable columns, pagination, shortlist/reject via the results PATCH API, comparison selection, rerun matching |
| `/candidate/:jobId/:candidateId` | Stored match result + parsed candidate profile: overall ring, component bars, radar chart, matched/missing skills, backend evidence records, skills with resume `found_as` evidence, experience, education, warnings |
| `/compare` | Side-by-side comparison of 2–3 stored results: metric rows with best-value highlighting, grouped bar chart, skills, experience and education |
| `/reports` | Rankings CSV, score breakdown CSV, printable job-wise ranking report and per-candidate report — all generated from stored records only |

## Run

Backend first (PostgreSQL configured via `backend/.env`, see `backend/README.md`):

```powershell
# from the repository root, with the project virtual environment active
python -m uvicorn backend.app.main:app --reload
```

Dashboard:

```bash
cd frontend/dashboard
npm install
npm run dev        # http://localhost:5173
```

Production build: `npm run build`, then `npm run preview`.

## Backend wiring

`src/services/api.js` is the single integration seam and consumes exactly the
routes the backend implements today (`backend/app/api/*.py`):

```
GET    /api/health
POST   /api/analyze                                  { resumeText }        -> Candidate v0.1
POST   /api/extract                                  multipart file        -> { resumeText }
POST   /api/candidates                               Candidate v0.1        -> Candidate (201)
GET    /api/candidates?limit=&offset=&search=
GET    /api/candidates/{candidate_id}
DELETE /api/candidates/{candidate_id}
POST   /api/jobs                                      { title, text }       -> ParsedJob (201)
GET    /api/jobs?limit=&offset=
GET    /api/jobs/{job_id}
POST   /api/jobs/{job_id}/match                                            -> list[MatchResult]
GET    /api/jobs/{job_id}/results                                          -> list[MatchResult]
PATCH  /api/jobs/{job_id}/results/{candidate_id}      { status }            -> MatchResult
```

Statuses accepted by the backend: `new`, `reviewed`, `shortlisted`,
`rejected`. In development the dashboard calls the same-origin `/api` prefix
and the Vite dev server proxies it to `http://127.0.0.1:8000`
(`vite.config.js`), which avoids the backend CORS allow-list (it currently
permits only GET/POST/OPTIONS for localhost:8000/5500 origins). For a
cross-origin deployment the backend needs the dashboard origin plus PATCH in
its CORS method list.

### Backend gaps surfaced honestly by the UI (not faked)

- **Job update/delete**: no PATCH/PUT/DELETE `/api/jobs/{id}` routes exist, so
  the Jobs screen reports editing/deletion as unsupported.
- **Matcher provenance**: results carry the backend's `is_mock` flag. While the
  backend's `MatchingService` still uses its placeholder matcher, the
  leaderboard and details screens label those rows "mock matcher" and note that
  semantic/experience/education components may be null.
- **Aggregates**: no stats endpoint exists, so overview figures are computed
  client-side from the returned real records (empty DB renders zeros).
- **Search**: the backend `search` query covers name/location/skill only; the
  leaderboard filters the loaded real records client-side so email search also
  works without inventing an endpoint.
- **Timestamps**: neither ParsedJob nor Candidate v0.1 exposes created/updated
  timestamps, so activity lists are ordered by stored status, not by date.

## Score handling

Scores and ranks are displayed exactly as the backend returns them. Null
component scores render as `N/A` everywhere (tables, charts, CSV exports,
printouts) and are excluded from the average-match-score computation. Ranking
is never recalculated, re-sorted into new ranks, or generated in the browser;
the leaderboard's sort controls only reorder the displayed stored records.
