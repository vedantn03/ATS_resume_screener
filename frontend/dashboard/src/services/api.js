// Centralised API service — the single seam between the Member 2 dashboard
// and Member 4's FastAPI backend. No mock data, no fallbacks: the backend is
// the only source of truth. Discovered endpoints (backend/app/api/*.py):
//
//   GET    /api/health
//   POST   /api/analyze                      { resumeText }            -> Candidate v0.1
//   POST   /api/extract                      multipart file            -> { resumeText }
//   POST   /api/candidates                   Candidate v0.1           -> Candidate (201)
//   GET    /api/candidates?limit=&offset=&search=
//   GET    /api/candidates/{candidate_id}
//   DELETE /api/candidates/{candidate_id}
//   POST   /api/jobs                         { title, text }          -> ParsedJob (201)
//   GET    /api/jobs?limit=&offset=
//   GET    /api/jobs/{job_id}
//   POST   /api/jobs/{job_id}/match                                   -> list[MatchResult]
//   GET    /api/jobs/{job_id}/results                                 -> list[MatchResult]
//   PATCH  /api/jobs/{job_id}/results/{candidate_id} { status }        -> MatchResult
//
// Backend statuses (backend/app/schemas/match.py): new | reviewed | shortlisted | rejected.
// There is deliberately NO job update/delete route and no stats endpoint; the
// UI reflects those gaps instead of faking them (see `capabilities`).

import axios from 'axios';

const RAW_BASE = import.meta.env.VITE_API_BASE_URL || '/api';
const LIST_LIMIT = 100;

export const ALLOWED_STATUSES = ['new', 'reviewed', 'shortlisted', 'rejected'];

// Feature support actually present in the backend today.
export const capabilities = {
  jobCreate: true,
  jobUpdate: false, // PATCH/PUT /jobs/{id} does not exist yet
  jobDelete: false, // DELETE /jobs/{id} does not exist yet
  candidateDelete: true,
  candidateSearch: true, // server-side search covers name/location/skill (not email)
  matchRun: true,
  statusPatch: true
};

const http = axios.create({
  baseURL: RAW_BASE,
  headers: { 'Content-Type': 'application/json' },
  timeout: 30000
});

function messageFrom(error, fallback) {
  if (!error) return fallback;
  if (error.code === 'ERR_NETWORK' || error.code === 'ECONNABORTED' || !error.response) {
    return `Cannot reach the backend at "${RAW_BASE}". Start the FastAPI backend and retry.`;
  }
  const status = error.response.status;
  if (status >= 500 || status === 502 || status === 504) {
    return `The backend request failed (HTTP ${status}). Confirm the FastAPI service is running, then retry.`;
  }
  const body = error.response?.data;
  const detail = typeof body === 'string' ? undefined : body?.error || body?.detail;
  return detail ? `${detail} (HTTP ${status})` : `${fallback} (HTTP ${status})`;
}

function unwrap(error, fallback) {
  throw new Error(messageFrom(error, fallback));
}

const api = {
  baseUrl: RAW_BASE,

  async health() {
    try {
      const response = await http.get('/health', { timeout: 6000 });
      return response.data;
    } catch (error) {
      throw new Error(messageFrom(error, 'Health check failed.'));
    }
  },

  // ---- Jobs ---------------------------------------------------------------
  async getJobs() {
    try {
      const response = await http.get('/jobs', { params: { limit: LIST_LIMIT, offset: 0 } });
      return response.data;
    } catch (error) {
      return unwrap(error, 'Failed to load jobs.');
    }
  },

  async getJob(jobId) {
    try {
      const response = await http.get(`/jobs/${encodeURIComponent(jobId)}`);
      return response.data;
    } catch (error) {
      if (error.response?.status === 404) return null;
      return unwrap(error, 'Failed to load the job.');
    }
  },

  async createJob({ title, text }) {
    try {
      const response = await http.post('/jobs', { title: String(title).trim(), text: String(text) });
      return response.data;
    } catch (error) {
      return unwrap(error, 'Failed to create the job.');
    }
  },

  // ---- Candidates -----------------------------------------------------------
  async getCandidates({ search = '' } = {}) {
    try {
      const params = { limit: LIST_LIMIT, offset: 0 };
      if (String(search).trim()) params.search = String(search).trim();
      const response = await http.get('/candidates', { params });
      return response.data;
    } catch (error) {
      return unwrap(error, 'Failed to load candidates.');
    }
  },

  async getCandidate(candidateId) {
    try {
      const response = await http.get(`/candidates/${encodeURIComponent(candidateId)}`);
      return response.data;
    } catch (error) {
      if (error.response?.status === 404) return null;
      return unwrap(error, 'Failed to load the candidate.');
    }
  },

  // ---- Matching & results ---------------------------------------------------
  // POST match returns the freshly computed and persisted ranked results.
  async runMatch(jobId) {
    try {
      const response = await http.post(`/jobs/${encodeURIComponent(jobId)}/match`);
      return response.data || [];
    } catch (error) {
      return unwrap(error, 'Matching run failed.');
    }
  },

  async getResults(jobId) {
    try {
      const response = await http.get(`/jobs/${encodeURIComponent(jobId)}/results`);
      return response.data || [];
    } catch (error) {
      if (error.response?.status === 404) {
        throw new Error('No results are stored for this job yet. Run matching first.');
      }
      return unwrap(error, 'Failed to load match results.');
    }
  },

  async patchResult(jobId, candidateId, { status }) {
    if (!ALLOWED_STATUSES.includes(status)) {
      throw new Error(`Unsupported status "${status}".`);
    }
    try {
      const response = await http.patch(
        `/jobs/${encodeURIComponent(jobId)}/results/${encodeURIComponent(candidateId)}`,
        { status }
      );
      return response.data;
    } catch (error) {
      return unwrap(error, 'Failed to update candidate status.');
    }
  }
};

export default api;
