// Centralised API service — single integration seam for Member 4's backend.
//
// Modes:
//   MOCK MODE (default, VITE_USE_MOCK_DATA=true):
//     Serves bundled fictional data with simulated latency and persists
//     recruiter actions + recruiter-created jobs in localStorage. The app is
//     fully usable with no backend running.
//   REAL API MODE (VITE_USE_MOCK_DATA=false):
//     Calls the agreed endpoints below through axios. Only this file needs to
//     change if response field mapping differs slightly.
//
// Agreed endpoints:
//   GET    /api/jobs
//   POST   /api/jobs
//   GET    /api/candidates?search=
//   GET    /api/candidates/{id}
//   DELETE /api/candidates/{id}
//   POST   /api/jobs/{id}/match
//   GET    /api/jobs/{id}/results
//   PATCH  /api/jobs/{id}/results/{candidate_id}   body: { "status": "shortlisted" | "rejected" | ... }
//
// Recruiter action payload contract: { status } only.

import axios from 'axios';
import { MOCK_JOBS } from '../data/mockJobs';
import { MOCK_CANDIDATES } from '../data/mockCandidates';
import { MOCK_RESULTS, SIMULATED_RESULT_POOL } from '../data/mockResults';

const USE_MOCK = import.meta.env.VITE_USE_MOCK_DATA !== 'false';
const API_BASE_URL = import.meta.env.VITE_API_BASE_URL || '/api';

export const isMockMode = () => USE_MOCK;

export const ALLOWED_STATUSES = ['new', 'review', 'shortlisted', 'rejected'];

// ---------------------------------------------------------------------------
// localStorage persistence (mock mode only)
// ---------------------------------------------------------------------------

const KEYS = {
  customJobs: 'ats_mock_custom_jobs_v1',
  jobOverrides: 'ats_mock_job_overrides_v1',
  deletedCandidates: 'ats_mock_deleted_candidates_v1',
  statusOverrides: 'ats_mock_status_overrides_v1',
  customResults: 'ats_mock_custom_results_v1',
  matchedJobs: 'ats_mock_matched_jobs_v1'
};

function readJson(key, fallback) {
  try {
    const raw = window.localStorage.getItem(key);
    return raw ? JSON.parse(raw) : fallback;
  } catch {
    return fallback;
  }
}

function writeJson(key, value) {
  try {
    window.localStorage.setItem(key, JSON.stringify(value));
  } catch {
    // Storage unavailable (private mode) — degrade to in-memory session only.
  }
}

export function clearMockPersistence() {
  try {
    Object.values(KEYS).forEach((key) => window.localStorage.removeItem(key));
  } catch {
    /* ignore */
  }
}

// Dev toggle for exercising the API-failure UI state:
// set localStorage 'ats_simulate_api_failure' = '1', then reload.
function simulateFailureIfRequested() {
  try {
    if (window.localStorage.getItem('ats_simulate_api_failure') === '1') {
      throw new Error('Simulated API failure — toggle is enabled for testing.');
    }
  } catch (error) {
    if (error instanceof Error && error.message.startsWith('Simulated API failure')) throw error;
    // Storage access failed — continue.
  }
}

// ---------------------------------------------------------------------------
// Mock helpers
// ---------------------------------------------------------------------------

const delay = (ms) => new Promise((resolve) => setTimeout(resolve, ms));

function statusOverrideMap() {
  return readJson(KEYS.statusOverrides, {});
}

function applyStatusOverride(result) {
  if (!result) return result;
  const key = `${result.job_id}:${result.candidate_id}`;
  const override = statusOverrideMap()[key];
  return override ? { ...result, status: override } : result;
}

function liveCandidates() {
  const deleted = new Set(readJson(KEYS.deletedCandidates, []));
  return MOCK_CANDIDATES.filter((candidate) => !deleted.has(candidate.candidate_id));
}

function allMockJobs() {
  const overrides = readJson(KEYS.jobOverrides, {});
  const customJobs = readJson(KEYS.customJobs, []);
  const seeded = MOCK_JOBS.map((job) => (overrides[job.job_id] ? { ...job, ...overrides[job.job_id] } : job));
  return [...seeded, ...customJobs];
}

function persistedResults(jobId) {
  const custom = readJson(KEYS.customResults, {});
  return custom[jobId] || null;
}

function storeResults(jobId, results) {
  const custom = readJson(KEYS.customResults, {});
  custom[jobId] = results;
  writeJson(KEYS.customResults, custom);
}

function markMatched(jobId) {
  const matched = readJson(KEYS.matchedJobs, []);
  if (!matched.includes(jobId)) matched.push(jobId);
  writeJson(KEYS.matchedJobs, matched);
}

// Builds clearly-labelled simulated results for recruiter-created jobs.
// Seeded mock jobs always keep their supplied fixture results.
function buildSimulatedResults(jobId) {
  const candidates = liveCandidates();
  const rows = candidates.map((candidate, index) => {
    const template = SIMULATED_RESULT_POOL[index % SIMULATED_RESULT_POOL.length];
    return {
      job_id: jobId,
      candidate_id: candidate.candidate_id,
      rank: 0,
      overall_score: template.overall_score,
      scores: { ...template.scores },
      matched_skills: [...template.matched_skills],
      missing_skills: [...template.missing_skills],
      evidence: template.evidence.map((entry) => ({ ...entry })),
      status: 'new',
      is_mock: true,
      simulated: true,
      evaluated_at: new Date().toISOString(),
      warnings: [...template.warnings]
    };
  });
  // Rank is assigned for display ordering of these simulated demo fixtures.
  rows
    .slice()
    .sort((a, b) => b.overall_score - a.overall_score)
    .forEach((row, index) => {
      row.rank = index + 1;
    });
  return rows;
}

function nextLocalJobId() {
  const customJobs = readJson(KEYS.customJobs, []);
  return `j_local_${(customJobs.length + 1).toString().padStart(3, '0')}_${Date.now().toString(36)}`;
}

function normaliseJobPayload(payload) {
  const splitSkills = (value) => {
    if (Array.isArray(value)) return value.map((s) => String(s).trim()).filter(Boolean);
    if (typeof value !== 'string') return [];
    return value.split(',').map((s) => s.trim()).filter(Boolean);
  };
  return {
    title: String(payload.title || '').trim(),
    description: String(payload.description || '').trim(),
    required_skills: splitSkills(payload.required_skills),
    preferred_skills: splitSkills(payload.preferred_skills),
    min_experience_years: Number(payload.min_experience_years) || 0,
    required_education: String(payload.required_education || '').trim(),
    department: String(payload.department || '').trim() || 'General',
    location: String(payload.location || '').trim() || 'Not specified'
  };
}

// ---------------------------------------------------------------------------
// HTTP client (real mode)
// ---------------------------------------------------------------------------

const http = axios.create({
  baseURL: API_BASE_URL,
  headers: { 'Content-Type': 'application/json' },
  timeout: 15000
});

// ---------------------------------------------------------------------------
// Public service — mock and real implementations share one surface
// ---------------------------------------------------------------------------

const api = {
  // ---- Jobs -------------------------------------------------------------
  async getJobs() {
    if (USE_MOCK) {
      simulateFailureIfRequested();
      await delay(420);
      return allMockJobs().slice().sort((a, b) => new Date(b.created_at) - new Date(a.created_at));
    }
    const response = await http.get('/jobs');
    return response.data;
  },

  async getJob(jobId) {
    if (USE_MOCK) {
      simulateFailureIfRequested();
      await delay(220);
      return allMockJobs().find((job) => job.job_id === jobId) || null;
    }
    const response = await http.get('/jobs', { params: { job_id: jobId } });
    return response.data;
  },

  async createJob(payload) {
    if (USE_MOCK) {
      simulateFailureIfRequested();
      await delay(520);
      const normalised = normaliseJobPayload(payload);
      if (!normalised.title) throw new Error('Job title is required.');
      const job = {
        job_id: nextLocalJobId(),
        status: 'active',
        created_at: new Date().toISOString(),
        ...normalised
      };
      const customJobs = readJson(KEYS.customJobs, []);
      customJobs.push(job);
      writeJson(KEYS.customJobs, customJobs);
      return job;
    }
    const response = await http.post('/jobs', normaliseJobPayload(payload));
    return response.data;
  },

  async updateJob(jobId, payload) {
    if (USE_MOCK) {
      simulateFailureIfRequested();
      await delay(420);
      const normalised = normaliseJobPayload(payload);
      if (!normalised.title) throw new Error('Job title is required.');
      const customJobs = readJson(KEYS.customJobs, []);
      const customIndex = customJobs.findIndex((job) => job.job_id === jobId);
      if (customIndex >= 0) {
        customJobs[customIndex] = { ...customJobs[customIndex], ...normalised };
        writeJson(KEYS.customJobs, customJobs);
        return customJobs[customIndex];
      }
      const overrides = readJson(KEYS.jobOverrides, {});
      overrides[jobId] = { ...(overrides[jobId] || {}), ...normalised };
      writeJson(KEYS.jobOverrides, overrides);
      const seeded = MOCK_JOBS.find((job) => job.job_id === jobId);
      return seeded ? { ...seeded, ...overrides[jobId] } : null;
    }
    // No job-update route exists in the agreed API surface yet. The UI keeps
    // working in mock mode; wire this call once the endpoint is agreed.
    throw new Error('Job editing awaits an agreed backend update endpoint.');
  },

  async deleteJob(jobId) {
    if (USE_MOCK) {
      simulateFailureIfRequested();
      await delay(380);
      writeJson(
        KEYS.customJobs,
        readJson(KEYS.customJobs, []).filter((job) => job.job_id !== jobId)
      );
      const overrides = readJson(KEYS.jobOverrides, {});
      delete overrides[jobId];
      writeJson(KEYS.jobOverrides, overrides);
      const customResults = readJson(KEYS.customResults, {});
      delete customResults[jobId];
      writeJson(KEYS.customResults, customResults);
      writeJson(KEYS.matchedJobs, readJson(KEYS.matchedJobs, []).filter((id) => id !== jobId));
      const statuses = statusOverrideMap();
      Object.keys(statuses)
        .filter((key) => key.startsWith(`${jobId}:`))
        .forEach((key) => delete statuses[key]);
      writeJson(KEYS.statusOverrides, statuses);
      return { deleted: true };
    }
    // No job-delete route exists in the agreed API surface yet.
    throw new Error('Job deletion awaits an agreed backend delete endpoint.');
  },

  // ---- Candidates ---------------------------------------------------------
  async getCandidates({ search = '' } = {}) {
    if (USE_MOCK) {
      simulateFailureIfRequested();
      await delay(340);
      const needle = String(search).trim().toLowerCase();
      const pool = liveCandidates();
      if (!needle) return pool;
      return pool.filter(
        (candidate) =>
          candidate.name.toLowerCase().includes(needle) ||
          candidate.email.toLowerCase().includes(needle)
      );
    }
    const response = await http.get('/candidates', { params: { search } });
    return response.data;
  },

  async getCandidate(candidateId) {
    if (USE_MOCK) {
      simulateFailureIfRequested();
      await delay(240);
      return liveCandidates().find((candidate) => candidate.candidate_id === candidateId) || null;
    }
    const response = await http.get(`/candidates/${candidateId}`);
    return response.data;
  },

  async deleteCandidate(candidateId) {
    if (USE_MOCK) {
      simulateFailureIfRequested();
      await delay(300);
      const deleted = readJson(KEYS.deletedCandidates, []);
      if (!deleted.includes(candidateId)) deleted.push(candidateId);
      writeJson(KEYS.deletedCandidates, deleted);
      return { deleted: true };
    }
    await http.delete(`/candidates/${candidateId}`);
    return { deleted: true };
  },

  // ---- Matching & results ---------------------------------------------------
  async runMatch(jobId) {
    if (USE_MOCK) {
      simulateFailureIfRequested();
      await delay(1500); // simulated processing time
      const job = allMockJobs().find((entry) => entry.job_id === jobId);
      if (!job) throw new Error('Job not found.');
      if (!MOCK_RESULTS[jobId]) {
        storeResults(jobId, buildSimulatedResults(jobId));
      }
      markMatched(jobId);
      const results = await this.getResults(jobId);
      return { job_id: jobId, result_count: results.length, simulated: true };
    }
    const response = await http.post(`/jobs/${jobId}/match`);
    return response.data;
  },

  async getResults(jobId) {
    if (USE_MOCK) {
      simulateFailureIfRequested();
      await delay(520);
      const base = MOCK_RESULTS[jobId] || persistedResults(jobId);
      if (!base) return [];
      return base.map(applyStatusOverride).slice().sort((a, b) => a.rank - b.rank);
    }
    const response = await http.get(`/jobs/${jobId}/results`);
    return response.data;
  },

  async patchResult(jobId, candidateId, { status }) {
    if (!ALLOWED_STATUSES.includes(status)) {
      throw new Error(`Unsupported status "${status}".`);
    }
    if (USE_MOCK) {
      simulateFailureIfRequested();
      await delay(280);
      const base = MOCK_RESULTS[jobId] || persistedResults(jobId) || [];
      const existing = base.find((row) => row.candidate_id === candidateId);
      if (!existing) throw new Error('Result record not found.');
      const statuses = statusOverrideMap();
      statuses[`${jobId}:${candidateId}`] = status;
      writeJson(KEYS.statusOverrides, statuses);
      return { ...existing, status };
    }
    const response = await http.patch(`/jobs/${jobId}/results/${candidateId}`, { status });
    return response.data;
  }
};

export default api;
