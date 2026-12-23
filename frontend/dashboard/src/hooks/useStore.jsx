// Application store. Loads jobs/candidates/results strictly from the backend
// API service, caches per-job results, and keeps recruiter selections (job +
// comparison basket) in sessionStorage. No mock data and no offline fallback:
// backend failures surface as retryable error states in the UI.

import { createContext, useCallback, useContext, useEffect, useMemo, useState } from 'react';
import api, { capabilities } from '../services/api';
import { useToast } from '../components/Toast';

const SELECTED_JOB_KEY = 'ats_selected_job_v1';
const COMPARE_KEY = 'ats_compare_basket_v1';
const MAX_COMPARE = 3;

const StoreContext = createContext(null);

function readJson(storage, key, fallback) {
  try {
    const raw = storage.getItem(key);
    return raw ? JSON.parse(raw) : fallback;
  } catch {
    return fallback;
  }
}

function writeJson(storage, key, value) {
  try {
    storage.setItem(key, JSON.stringify(value));
  } catch {
    /* ignore */
  }
}

export function StoreProvider({ children }) {
  const toast = useToast();

  const [jobs, setJobs] = useState([]);
  const [jobsLoading, setJobsLoading] = useState(true);
  const [jobsError, setJobsError] = useState(null);

  const [candidates, setCandidates] = useState([]);
  const [candidatesLoading, setCandidatesLoading] = useState(true);
  const [candidatesError, setCandidatesError] = useState(null);

  // resultsCache: { [jobId]: { loading, error, data } }
  const [resultsCache, setResultsCache] = useState({});

  const [selectedJobId, setSelectedJobId] = useState(() => readJson(window.sessionStorage, SELECTED_JOB_KEY, null));
  const [compareIds, setCompareIds] = useState(() => readJson(window.sessionStorage, COMPARE_KEY, []));
  const [matchingJobId, setMatchingJobId] = useState(null);

  useEffect(() => {
    writeJson(window.sessionStorage, SELECTED_JOB_KEY, selectedJobId);
  }, [selectedJobId]);

  useEffect(() => {
    writeJson(window.sessionStorage, COMPARE_KEY, compareIds);
  }, [compareIds]);

  const loadJobs = useCallback(async () => {
    setJobsLoading(true);
    setJobsError(null);
    try {
      const data = await api.getJobs();
      setJobs(data);
      setSelectedJobId((current) => {
        if (current && data.some((job) => job.job_id === current)) return current;
        return data.length > 0 ? data[0].job_id : null;
      });
    } catch (error) {
      setJobsError(error?.message || 'Failed to load jobs.');
      setJobs([]);
    } finally {
      setJobsLoading(false);
    }
  }, []);

  const loadCandidates = useCallback(async () => {
    setCandidatesLoading(true);
    setCandidatesError(null);
    try {
      const data = await api.getCandidates();
      setCandidates(data);
    } catch (error) {
      setCandidatesError(error?.message || 'Failed to load candidates.');
      setCandidates([]);
    } finally {
      setCandidatesLoading(false);
    }
  }, []);

  useEffect(() => {
    loadJobs();
    loadCandidates();
  }, [loadJobs, loadCandidates]);

  const createJob = useCallback(
    async (payload) => {
      const job = await api.createJob(payload);
      await loadJobs();
      toast.success(`Job "${job.title}" created and parsed by the backend.`);
      return job;
    },
    [loadJobs, toast]
  );

  // Job update/delete intentionally absent — no backend routes exist yet.
  // The Jobs screen communicates this instead of offering dead controls.

  const loadResults = useCallback(async (jobId, { force = false } = {}) => {
    if (!jobId) return;
    setResultsCache((cache) => {
      const existing = cache[jobId];
      if (existing?.loading) return cache;
      if (existing?.data?.length && !force) return cache;
      return { ...cache, [jobId]: { loading: true, error: null, data: existing?.data || [] } };
    });
    try {
      const data = await api.getResults(jobId);
      setResultsCache((cache) => ({ ...cache, [jobId]: { loading: false, error: null, data } }));
    } catch (error) {
      setResultsCache((cache) => ({
        ...cache,
        [jobId]: { loading: false, error: error?.message || 'Failed to load results.', data: [] }
      }));
    }
  }, []);

  const ensureResults = useCallback(
    (jobId) => {
      if (!jobId) return;
      loadResults(jobId);
    },
    [loadResults]
  );

  const runMatch = useCallback(
    async (jobId) => {
      setMatchingJobId(jobId);
      try {
        const results = await api.runMatch(jobId);
        setResultsCache((cache) => ({
          ...cache,
          [jobId]: { loading: false, error: null, data: results }
        }));
        setSelectedJobId(jobId);
        toast.success(`Matching complete — ${results.length} ranked candidate record(s) stored for this job.`);
        return results;
      } catch (error) {
        toast.error(error?.message || 'Matching run failed.');
        throw error;
      } finally {
        setMatchingJobId(null);
      }
    },
    [toast]
  );

  const setCandidateStatus = useCallback(
    async (jobId, candidateId, status) => {
      try {
        const updated = await api.patchResult(jobId, candidateId, { status });
        setResultsCache((cache) => {
          const entry = cache[jobId];
          if (!entry?.data) return cache;
          const data = entry.data.map((row) => (row.candidate_id === candidateId ? updated : row));
          return { ...cache, [jobId]: { ...entry, data } };
        });
        toast.success(`Candidate status updated to "${status}".`);
      } catch (error) {
        toast.error(error?.message || 'Could not update candidate status.');
        throw error;
      }
    },
    [toast]
  );

  const selectJob = useCallback((jobId) => {
    setSelectedJobId(jobId);
  }, []);

  const toggleCompare = useCallback(
    (candidateId) => {
      setCompareIds((ids) => {
        if (ids.includes(candidateId)) return ids.filter((id) => id !== candidateId);
        if (ids.length >= MAX_COMPARE) {
          toast.info(`Comparison supports up to ${MAX_COMPARE} candidates.`);
          return ids;
        }
        return [...ids, candidateId];
      });
    },
    [toast]
  );

  const removeFromCompare = useCallback((candidateId) => {
    setCompareIds((ids) => ids.filter((id) => id !== candidateId));
  }, []);

  const clearCompare = useCallback(() => setCompareIds([]), []);

  const retryAll = useCallback(async () => {
    await Promise.all([loadJobs(), loadCandidates()]);
    setResultsCache((cache) => {
      const refreshed = {};
      Object.keys(cache).forEach((jobId) => {
        refreshed[jobId] = { loading: false, error: null, data: [] };
      });
      return refreshed;
    });
  }, [loadJobs, loadCandidates]);

  const candidateById = useCallback(
    (candidateId) => candidates.find((candidate) => candidate.candidate_id === candidateId) || null,
    [candidates]
  );

  const jobById = useCallback((jobId) => jobs.find((job) => job.job_id === jobId) || null, [jobs]);

  const value = useMemo(
    () => ({
      jobs,
      jobsLoading,
      jobsError,
      reloadJobs: loadJobs,
      candidates,
      candidatesLoading,
      candidatesError,
      reloadCandidates: loadCandidates,
      candidateById,
      jobById,
      resultsCache,
      loadResults,
      ensureResults,
      createJob,
      runMatch,
      matchingJobId,
      setCandidateStatus,
      selectedJobId,
      selectJob,
      compareIds,
      toggleCompare,
      removeFromCompare,
      clearCompare,
      retryAll,
      capabilities
    }),
    [
      jobs, jobsLoading, jobsError, candidates, candidatesLoading, candidatesError,
      candidateById, jobById, resultsCache, loadResults, ensureResults, createJob,
      runMatch, matchingJobId, setCandidateStatus, selectedJobId, selectJob,
      compareIds, toggleCompare, removeFromCompare, clearCompare, retryAll
    ]
  );

  return <StoreContext.Provider value={value}>{children}</StoreContext.Provider>;
}

export function useStore() {
  const context = useContext(StoreContext);
  if (!context) throw new Error('useStore must be used within StoreProvider');
  return context;
}
