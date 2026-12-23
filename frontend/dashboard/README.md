# TalentLens — Recruiter Dashboard (Member 2 module)

Scoreboard and recruiter dashboard for the AI-powered talent screening platform
(C-DAC problem statement 20). This module lives in `frontend/dashboard/` and is
fully isolated from the root resume-parser demo — nothing at the repository root
is required or modified by it.

## Status

- **Mock mode by default.** All jobs, candidates, match results, statuses and
  evidence come from bundled fictional fixtures. The dashboard is fully usable
  with no backend running.
- Matching runs initiated from the UI are **simulated** (short loading delay,
  then the job's mock/simulated result set loads). The UI labels this everywhere.
- Supplied scores are displayed exactly as delivered by the (mock) matching
  layer. The dashboard never recalculates overall scores, re-ranks candidates or
  treats null scores as zero — unavailable scores render as `N/A`.

## Run

```bash
cd frontend/dashboard
npm install
npm run dev        # http://localhost:5173
```

Production build:

```bash
npm run build
npm run preview
```

## Screens

| Route | Purpose |
| --- | --- |
| `/` | Overview: totals, average match score, shortlisted/review counts, score distribution chart, recent jobs, recent activity, top-ranked candidates, quick actions |
| `/jobs` | Job CRUD (create/edit/delete with confirmation), job details, simulated "Run matching" |
| `/candidates` | Ranked leaderboard: search, score/status filters, sortable columns, pagination, shortlist/reject, compare selection, rerun matching |
| `/candidate/:jobId/:candidateId` | Candidate profile: overall ring, component bars, radar chart, matched/missing skills, supplied evidence, warnings, recruiter actions |
| `/compare` | Side-by-side comparison of 2–3 candidates: metric rows with best-value highlighting, grouped bar chart, skills/experience/education, strongest/weakest supplied areas |
| `/reports` | Rankings CSV export, score breakdown CSV export, printable job-wise and per-candidate reports, report preview |

## Persistence (mock mode)

Recruiter-created jobs, job edits/deletes, shortlist/reject status changes and
simulated matching outputs for custom jobs are persisted in `localStorage`.
Nothing sensitive is stored — only job metadata and result statuses. The
Reports screen has a **Reset mock workspace** action that restores the seeded
fixtures.

A dev toggle exists for exercising the API-failure UI states: set
`localStorage.ats_simulate_api_failure = '1'` and reload; remove the key to
restore normal behaviour.

## Backend integration (Member 4)

The single integration seam is `src/services/api.js`. To switch to the real
backend:

1. Copy `.env.example` values into `.env`.
2. Set `VITE_USE_MOCK_DATA=false`.
3. Set `VITE_API_BASE_URL` (for example `http://localhost:8000/api`).
4. If response envelopes differ from the agreed record shapes, adjust the
   mapping inside `src/services/api.js` only — pages and components stay as-is.

Endpoints consumed (agreed contract, no others):

```
GET    /api/jobs
POST   /api/jobs
GET    /api/candidates?search=
GET    /api/candidates/{id}
DELETE /api/candidates/{id}
POST   /api/jobs/{id}/match
GET    /api/jobs/{id}/results
PATCH  /api/jobs/{id}/results/{candidate_id}      body: { "status": "..." }
```

Job update/delete currently have **no** agreed endpoint, so those actions raise
an explicit "awaits agreed endpoint" error in real mode. They keep working in
mock mode. Once routes are agreed, wire them in `api.js` (single place).

## Result record contract

Each result record follows the agreed team shape:

```json
{
  "job_id": "j_001",
  "candidate_id": "c_001",
  "rank": 1,
  "overall_score": 66,
  "scores": { "skill": 50, "semantic": 70, "experience": null, "education": 100 },
  "matched_skills": ["Python"],
  "missing_skills": ["SQL"],
  "evidence": [{ "requirement": "Python", "resume_text": "Built an API in Python" }],
  "status": "new",
  "is_mock": true
}
```

Optional display-only extensions used by fixtures: `evaluated_at`, `warnings`,
`simulated` (marks results generated for recruiter-created jobs).

## Fairness rules honoured

- No scoring, ranking or evidence is invented by the dashboard.
- Candidate evaluation uses only supplied skill/semantic/experience/education
  signals — never name, gender, age, photo or address.
- The dashboard is decision support for recruiters, not an automated hiring
  decision-maker.
