import { useEffect, useMemo, useState } from 'react';
import { Link, useNavigate, useSearchParams } from 'react-router-dom';
import { RefreshCw, Scale, Trophy, Loader2 } from 'lucide-react';
import { useStore } from '../hooks/useStore.jsx';
import CandidateTable from '../components/CandidateTable.jsx';
import Pagination from '../components/Pagination.jsx';
import LoadingState from '../components/LoadingState.jsx';
import EmptyState from '../components/EmptyState.jsx';
import { hasScore } from '../utils/scoreUtils';

const PAGE_SIZE = 6;

const SCORE_FILTERS = [
  { value: 'all', label: 'All overall scores' },
  { value: '40', label: 'Score ≥ 40' },
  { value: '60', label: 'Score ≥ 60' },
  { value: '75', label: 'Score ≥ 75' }
];

const STATUS_FILTERS = [
  { value: 'all', label: 'All statuses' },
  { value: 'new', label: 'New' },
  { value: 'shortlisted', label: 'Shortlisted' },
  { value: 'rejected', label: 'Rejected' },
  { value: 'review', label: 'Needs review' }
];

const SORT_OPTIONS = [
  { value: 'overall_score', label: 'Overall match score' },
  { value: 'scores.skill', label: 'Skill score' },
  { value: 'scores.experience', label: 'Experience score' },
  { value: 'rank', label: 'Supplied rank' }
];

function resolve(row, path) {
  return path.split('.').reduce((acc, part) => (acc ? acc[part] : undefined), row);
}

// Null-aware comparator: unavailable scores always sort last.
function compareBy(path, direction) {
  return (a, b) => {
    const av = resolve(a, path);
    const bv = resolve(b, path);
    const aAvailable = hasScore(av);
    const bAvailable = hasScore(bv);
    if (!aAvailable && !bAvailable) return 0;
    if (!aAvailable) return 1;
    if (!bAvailable) return -1;
    const delta = Number(av) - Number(bv);
    return direction === 'desc' ? -delta : delta;
  };
}

export default function Leaderboard() {
  const navigate = useNavigate();
  const [searchParams] = useSearchParams();
  const {
    jobs,
    jobsLoading,
    jobsError,
    reloadJobs,
    candidates,
    candidatesLoading,
    resultsCache,
    loadResults,
    ensureResults,
    selectedJobId,
    selectJob,
    setCandidateStatus,
    compareIds,
    toggleCompare,
    clearCompare,
    runMatch,
    matchingJobId
  } = useStore();

  const urlJobId = searchParams.get('job_id');
  const urlQuery = searchParams.get('q') || '';

  const activeJobId = urlJobId || selectedJobId || jobs[0]?.job_id || null;

  const [search, setSearch] = useState(urlQuery);
  const [scoreFilter, setScoreFilter] = useState('all');
  const [statusFilter, setStatusFilter] = useState('all');
  const [sortKey, setSortKey] = useState('overall_score');
  const [sortDir, setSortDir] = useState('desc');
  const [page, setPage] = useState(1);

  useEffect(() => {
    setSearch(urlQuery);
    setPage(1);
  }, [urlQuery]);

  useEffect(() => {
    if (urlJobId && urlJobId !== selectedJobId) selectJob(urlJobId);
  }, [urlJobId, selectedJobId, selectJob]);

  useEffect(() => {
    if (activeJobId) ensureResults(activeJobId);
  }, [activeJobId, ensureResults]);

  const resultsEntry = resultsCache[activeJobId] || { loading: false, error: null, data: [] };
  const activeJob = jobs.find((job) => job.job_id === activeJobId) || null;

  const rows = useMemo(() => {
    const joined = resultsEntry.data.map((result) => {
      const candidate = candidates.find((c) => c.candidate_id === result.candidate_id);
      return {
        ...result,
        name: candidate?.name || 'Unknown candidate',
        email: candidate?.email || 'Email unavailable'
      };
    });
    const needle = search.trim().toLowerCase();
    return joined
      .filter((row) => {
        if (needle && !(row.name.toLowerCase().includes(needle) || row.email.toLowerCase().includes(needle))) return false;
        if (statusFilter !== 'all' && row.status !== statusFilter) return false;
        if (scoreFilter !== 'all') {
          if (!hasScore(row.overall_score)) return false;
          if (Number(row.overall_score) < Number(scoreFilter)) return false;
        }
        return true;
      })
      .slice()
      .sort(compareBy(sortKey, sortDir));
  }, [resultsEntry.data, candidates, search, statusFilter, scoreFilter, sortKey, sortDir]);

  useEffect(() => {
    setPage(1);
  }, [search, scoreFilter, statusFilter, activeJobId]);

  const totalPages = Math.max(1, Math.ceil(rows.length / PAGE_SIZE));
  const safePage = Math.min(page, totalPages);
  const pageRows = rows.slice((safePage - 1) * PAGE_SIZE, safePage * PAGE_SIZE);

  function handleSort(key) {
    if (sortKey === key) {
      setSortDir((dir) => (dir === 'desc' ? 'asc' : 'desc'));
    } else {
      setSortKey(key);
      setSortDir('desc');
    }
  }

  const loading = jobsLoading || candidatesLoading || resultsEntry.loading;
  const error = jobsError || resultsEntry.error;

  return (
    <main className="page">
      <div className="page-head">
        <div>
          <h1>Ranked candidates</h1>
          <p>
            Leaderboard of supplied match results for <strong>{activeJob ? activeJob.title : 'no selected job'}</strong>.
            Scores are shown exactly as supplied; unavailable scores display as N/A.
          </p>
        </div>
        <div className="page-actions">
          <button
            type="button"
            className="btn btn-secondary"
            onClick={() => activeJobId && runMatch(activeJobId)}
            disabled={!activeJobId || matchingJobId === activeJobId}
          >
            {matchingJobId === activeJobId ? <Loader2 size={15} className="spin" /> : <RefreshCw size={15} />}
            {matchingJobId === activeJobId ? 'Running matching…' : 'Run matching again'}
          </button>
          {compareIds.length >= 2 && (
            <>
              <Link className="btn btn-primary" to="/compare">
                <Scale size={15} /> Compare selected ({compareIds.length})
              </Link>
              <button type="button" className="btn btn-ghost" onClick={clearCompare}>
                Clear selection
              </button>
            </>
          )}
        </div>
      </div>

      <div className="card">
        <div className="toolbar">
          <select
            className="select"
            value={activeJobId || ''}
            onChange={(event) => selectJob(event.target.value)}
            aria-label="Select job"
          >
            {jobs.length === 0 && <option value="">No jobs available</option>}
            {jobs.map((job) => (
              <option key={job.job_id} value={job.job_id}>
                {job.title}
              </option>
            ))}
          </select>
          <input
            className="input"
            style={{ minWidth: 220 }}
            placeholder="Search by candidate name or email…"
            value={search}
            onChange={(event) => setSearch(event.target.value)}
            aria-label="Search candidates"
          />
          <select className="select" value={scoreFilter} onChange={(event) => setScoreFilter(event.target.value)} aria-label="Filter by overall score">
            {SCORE_FILTERS.map((option) => (
              <option key={option.value} value={option.value}>{option.label}</option>
            ))}
          </select>
          <select className="select" value={statusFilter} onChange={(event) => setStatusFilter(event.target.value)} aria-label="Filter by status">
            {STATUS_FILTERS.map((option) => (
              <option key={option.value} value={option.value}>{option.label}</option>
            ))}
          </select>
          <span className="toolbar-label">Sort by</span>
          <select className="select" value={sortKey} onChange={(event) => { setSortKey(event.target.value); setSortDir('desc'); }} aria-label="Sort results">
            {SORT_OPTIONS.map((option) => (
              <option key={option.value} value={option.value}>{option.label}</option>
            ))}
          </select>
          <button type="button" className="btn btn-secondary btn-sm" onClick={() => setSortDir((dir) => (dir === 'desc' ? 'asc' : 'desc'))}>
            {sortDir === 'desc' ? 'High → Low' : 'Low → High'}
          </button>
          {compareIds.length > 0 && (
            <span className="chip accent">
              <Scale size={12} /> {compareIds.length} selected for comparison
            </span>
          )}
        </div>
      </div>

      {error ? (
        <div className="card">
          <EmptyState
            icon="error"
            title="Results could not be loaded"
            description={error}
            actions={[
              { label: 'Retry', variant: 'primary', onClick: () => (jobsError ? reloadJobs() : activeJobId && loadResults(activeJobId, { force: true })) }
            ]}
          />
        </div>
      ) : loading ? (
        <LoadingState variant="table" rows={6} />
      ) : !activeJob ? (
        <div className="card">
          <EmptyState
            title="No job selected"
            description="Create a job first, then run matching to generate its leaderboard."
            actions={[{ label: 'Go to jobs', variant: 'primary', onClick: () => navigate('/jobs') }]}
          />
        </div>
      ) : resultsEntry.data.length === 0 ? (
        <div className="card">
          <EmptyState
            icon="candidate"
            title="No candidate results for this job yet"
            description="Run matching to load the simulated result set for this posting."
            actions={[{ label: 'Run matching', variant: 'primary', onClick: () => runMatch(activeJobId) }]}
          />
        </div>
      ) : rows.length === 0 ? (
        <div className="card">
          <EmptyState
            icon="search"
            title="No candidates match your filters"
            description="Adjust the search term, score threshold or status filter to see more results."
            actions={[
              {
                label: 'Clear filters',
                onClick: () => {
                  setSearch('');
                  setScoreFilter('all');
                  setStatusFilter('all');
                }
              }
            ]}
          />
        </div>
      ) : (
        <>
          <CandidateTable
            rows={pageRows}
            sortKey={sortKey}
            sortDir={sortDir}
            onSort={handleSort}
            selectedIds={compareIds}
            onToggleCompare={toggleCompare}
            onStatus={setCandidateStatus}
          />
          <Pagination page={safePage} pageSize={PAGE_SIZE} total={rows.length} onPageChange={setPage} />
        </>
      )}

      <span className="mock-pill">
        <Trophy size={12} /> Rankings and scores are supplied mock fixtures — simulated, not AI predictions
      </span>
    </main>
  );
}
