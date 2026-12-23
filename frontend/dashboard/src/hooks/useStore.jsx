// Application store: loads jobs/candidates/results through the api service,
// caches per-job results, and persists recruiter selections (job selection and
// comparison basket) across reloads. In mock mode the api service itself
// persists recruiter actions and created jobs in localStorage.

import { createContext, useCallback, useContext, useEffect, useMemo, useState } from 'react';
import api, { clearMockPersistence, isMockMode } from '../services/api';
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
      toast.success(`Job "${job.title}" created.`);
      return job;
    },
    [loadJobs, toast]
  );

  const updateJob = useCallback(
    async (jobId, payload) => {
      const job = await api.updateJob(jobId, payload);
      await loadJobs();
      toast.success(`Job "${job?.title || jobId}" updated.`);
      return job;
    },
    [loadJobs, toast]
  );

  const deleteJob = useCallback(
    async (jobId) => {
      await api.deleteJob(jobId);
      setResultsCache((cache) => {
        const next = { ...cache };
        delete next[jobId];
        return next;
      });
      setCompareIds((ids) => ids.filter((id) => id !== jobId));
      await loadJobs();
      setSelectedJobId((current) => (current === jobId ? null : current));
      toast.info('Job deleted.');
    },
    [loadJobs, toast]
  );

  const loadResults = useCallback(
    async (jobId, { force = false } = {}) => {
      if (!jobId) return;
      setResultsCache((cache) => {
        const existing = cache[jobId];
        if (existing?.loading) return cache;
        if (existing?.data && !force) return cache;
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
    },
    []
  );

  const ensureResults = useCallback(
    (jobId) => {
      if (!jobId) return;
      setResultsCache((cache) => {
        if (cache[jobId]) return cache;
        return cache;
      });
      loadResults(jobId);
    },
    [loadResults]
  );

  const runMatch = useCallback(
    async (jobId) => {
      setMatchingJobId(jobId);
      try {
        const summary = await api.runMatch(jobId);
        await loadResults(jobId, { force: true });
        toast.success(`Simulated matching complete — ${summary?.result_count ?? 0} candidate records loaded (mock data).`);
        return summary;
      } catch (error) {
        toast.error(error?.message || 'Simulated matching failed.');
        throw error;
      } finally {
        setMatchingJobId(null);
      }
    },
    [loadResults, toast]
  );

  const setCandidateStatus = useCallback(
    async (jobId, candidateId, status) => {
      try {
        await api.patchResult(jobId, candidateId, { status });
        setResultsCache((cache) => {
          const entry = cache[jobId];
          if (!entry?.data) return cache;
          const data = entry.data.map((row) =>
            row.candidate_id === candidateId ? { ...row, status } : row
          );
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

  const resetMockData = useCallback(async () => {
    clearMockPersistence();
    setResultsCache({});
    setCompareIds([]);
    await Promise.all([loadJobs(), loadCandidates()]);
    toast.info('Mock workspace reset — seeded fixtures restored.');
  }, [loadJobs, loadCandidates, toast]);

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
      updateJob,
      deleteJob,
      runMatch,
      matchingJobId,
      setCandidateStatus,
      selectedJobId,
      selectJob,
      compareIds,
      toggleCompare,
      removeFromCompare,
      clearCompare,
      resetMockData,
      isMock: isMockMode()
    }),
    [
      jobs, jobsLoading, jobsError, candidates, candidatesLoading, candidatesError,
      candidateById, jobById, resultsCache, loadResults, ensureResults, createJob,
      updateJob, deleteJob, runMatch, matchingJobId, setCandidateStatus, selectedJobId,
      selectJob, compareIds, toggleCompare, removeFromCompare, clearCompare, resetMockData
    ]
  );

  return <StoreContext.Provider value={value}>{children}</StoreContext.Provider>;
}

export function useStore() {
  const context = useContext(StoreContext);
  if (!context) throw new Error('useStore must be used within StoreProvider');
  return context;
}
