import { useEffect, useMemo } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import {
  BarChart,
  Bar,
  XAxis,
  YAxis,
  Tooltip,
  ResponsiveContainer,
  CartesianGrid
} from 'recharts';
import {
  Briefcase,
  Users,
  ClipboardCheck,
  Gauge,
  ThumbsUp,
  Eye,
  Plus,
  Trophy,
  History,
  ArrowRight
} from 'lucide-react';
import { useStore } from '../hooks/useStore.jsx';
import StatCard from '../components/StatCard.jsx';
import LoadingState from '../components/LoadingState.jsx';
import EmptyState from '../components/EmptyState.jsx';
import ScorePill from '../components/ScoreIndicator.jsx';
import StatusBadge from '../components/StatusBadge.jsx';
import { averageOf, bucketScores, displayScore } from '../utils/scoreUtils';

function formatDate(iso) {
  try {
    return new Date(iso).toLocaleDateString(undefined, { day: 'numeric', month: 'short', year: 'numeric' });
  } catch {
    return '—';
  }
}

export default function Dashboard() {
  const {
    jobs,
    jobsLoading,
    jobsError,
    reloadJobs,
    candidates,
    candidatesLoading,
    resultsCache,
    ensureResults,
    selectedJobId
  } = useStore();
  const navigate = useNavigate();

  useEffect(() => {
    jobs.forEach((job) => ensureResults(job.job_id));
  }, [jobs, ensureResults]);

  const allResults = useMemo(
    () => Object.values(resultsCache).flatMap((entry) => entry?.data || []),
    [resultsCache]
  );

  const stats = useMemo(() => {
    const screenedIds = new Set(allResults.map((result) => result.candidate_id));
    return {
      totalJobs: jobs.length,
      totalCandidates: candidates.length,
      screened: screenedIds.size,
      averageScore: averageOf(allResults.map((result) => result.overall_score)),
      shortlisted: allResults.filter((result) => result.status === 'shortlisted').length,
      review: allResults.filter((result) => result.status === 'review').length
    };
  }, [allResults, jobs, candidates]);

  const distribution = useMemo(() => bucketScores(allResults), [allResults]);

  const recentJobs = useMemo(
    () => jobs.slice(0, 3),
    [jobs]
  );

  const rankedJobId = selectedJobId || jobs[0]?.job_id || null;
  const topCandidates = useMemo(() => {
    const rows = (resultsCache[rankedJobId]?.data || [])
      .slice()
      .sort((a, b) => a.rank - b.rank)
      .slice(0, 4);
    return rows.map((result) => ({ result, candidate: candidates.find((c) => c.candidate_id === result.candidate_id) }));
  }, [resultsCache, rankedJobId, candidates]);

  const recentActivity = useMemo(
    () =>
      allResults
        .slice()
        .sort((a, b) => new Date(b.evaluated_at || 0) - new Date(a.evaluated_at || 0))
        .slice(0, 5)
        .map((result) => ({
          result,
          candidate: candidates.find((c) => c.candidate_id === result.candidate_id),
          job: jobs.find((job) => job.job_id === result.job_id)
        })),
    [allResults, candidates, jobs]
  );

  const shortlistActivity = useMemo(
    () =>
      recentActivity.filter((entry) => entry.result.status === 'shortlisted').slice(0, 3),
    [recentActivity]
  );

  const rankedJobTitle = jobs.find((job) => job.job_id === rankedJobId)?.title || 'the selected job';

  if (jobsLoading || candidatesLoading) {
    return (
      <main className="page">
        <LoadingState variant="stats" count={6} />
        <LoadingState variant="table" rows={4} />
      </main>
    );
  }

  if (jobsError) {
    return (
      <main className="page">
        <div className="card">
          <EmptyState
            icon="error"
            title="Jobs could not be loaded"
            description={jobsError}
            actions={[{ label: 'Retry', variant: 'primary', onClick: reloadJobs }]}
          />
        </div>
      </main>
    );
  }

  return (
    <main className="page">
      <div className="page-head">
        <div>
          <h1>Screening overview</h1>
          <p>Roll-up of mock jobs, candidates and supplied match results across the workspace.</p>
        </div>
        <div className="page-actions">
          <button type="button" className="btn btn-primary" onClick={() => navigate('/jobs?new=1')}>
            <Plus size={15} /> Create job
          </button>
          <Link className="btn btn-secondary" to="/candidates">
            <Trophy size={15} /> View rankings
          </Link>
        </div>
      </div>

      <div className="grid grid-stats">
        <StatCard icon={Briefcase} label="Total jobs" value={stats.totalJobs} hint="Active postings in this workspace" />
        <StatCard icon={Users} iconTone="blue" label="Total candidates" value={stats.totalCandidates} hint="Fictional mock profiles" />
        <StatCard icon={ClipboardCheck} iconTone="accent" label="Candidates screened" value={stats.screened} hint="Distinct evaluated records" />
        <StatCard icon={Gauge} iconTone="success" label="Average match score" value={displayScore(stats.averageScore)} hint="Null scores excluded" />
        <StatCard icon={ThumbsUp} iconTone="success" label="Shortlisted" value={stats.shortlisted} hint="Recruiter-marked" />
        <StatCard icon={Eye} iconTone="warning" label="Requiring review" value={stats.review} hint="Flagged for attention" />
      </div>

      <div className="grid grid-2-1">
        <div className="card">
          <div className="card-header">
            <div>
              <div className="card-title">Candidate score distribution</div>
              <div className="card-subtitle">Overall match scores across all loaded results (mock fixtures)</div>
            </div>
            <span className="chip accent">Simulated data</span>
          </div>
          <div className="chart-block">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={distribution} margin={{ top: 8, right: 12, bottom: 4, left: -18 }}>
                <CartesianGrid strokeDasharray="3 3" stroke="#e9ecf4" vertical={false} />
                <XAxis dataKey="bucket" tick={{ fill: '#7a8299', fontSize: 11 }} />
                <YAxis allowDecimals={false} tick={{ fill: '#7a8299', fontSize: 11 }} />
                <Tooltip cursor={{ fill: '#f2f4f9' }} />
                <Bar dataKey="candidates" fill="#4f46e5" radius={[6, 6, 0, 0]} maxBarSize={54} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>

        <div className="card">
          <div className="card-header">
            <div>
              <div className="card-title">Top-ranked candidates</div>
              <div className="card-subtitle">{rankedJobTitle}</div>
            </div>
          </div>
          {topCandidates.length === 0 ? (
            <EmptyState
              title="No ranked candidates yet"
              description="Run matching for a job to load its mock result set."
              actions={[{ label: 'Go to jobs', onClick: () => navigate('/jobs') }]}
            />
          ) : (
            topCandidates.map(({ result, candidate }) => (
              <div className="list-row" key={result.candidate_id}>
                <span className="rank-cell rank-top">#{result.rank}</span>
                <div className="list-main">
                  <strong>{candidate?.name || result.candidate_id}</strong>
                  <span>{candidate?.email}</span>
                </div>
                <ScorePill value={result.overall_score} />
              </div>
            ))
          )}
        </div>
      </div>

      <div className="grid grid-2-1">
        <div className="card">
          <div className="card-header">
            <div>
              <div className="card-title">Recent jobs</div>
              <div className="card-subtitle">Latest postings created in this workspace</div>
            </div>
            <Link className="btn btn-ghost btn-sm" to="/jobs">
              All jobs <ArrowRight size={13} />
            </Link>
          </div>
          {recentJobs.length === 0 ? (
            <EmptyState
              title="No jobs yet"
              description="Create your first job posting to start screening."
              actions={[{ label: 'Create job', variant: 'primary', onClick: () => navigate('/jobs?new=1') }]}
            />
          ) : (
            recentJobs.map((job) => (
              <div className="list-row" key={job.job_id}>
                <div className="list-main">
                  <strong>{job.title}</strong>
                  <span>
                    {job.department} · {job.location} · created {formatDate(job.created_at)}
                  </span>
                </div>
                <span className="chip">{(resultsCache[job.job_id]?.data || []).length} results</span>
              </div>
            ))
          )}
        </div>

        <div className="card">
          <div className="card-header">
            <div>
              <div className="card-title">Recent candidate activity</div>
              <div className="card-subtitle">Latest evaluations across jobs</div>
            </div>
            <History size={16} color="#7a8299" />
          </div>
          {recentActivity.length === 0 ? (
            <EmptyState title="No activity yet" description="Matching results will appear here once a job is screened." />
          ) : (
            recentActivity.map((entry) => (
              <div className="list-row" key={`${entry.result.job_id}-${entry.result.candidate_id}`}>
                <div className="list-main">
                  <strong>{entry.candidate?.name || entry.result.candidate_id}</strong>
                  <span>
                    {entry.job?.title || entry.result.job_id} · evaluated {formatDate(entry.result.evaluated_at)}
                  </span>
                </div>
                <StatusBadge status={entry.result.status} />
              </div>
            ))
          )}
        </div>
      </div>

      <div className="card">
        <div className="card-header">
          <div>
            <div className="card-title">Recent shortlist activity</div>
            <div className="card-subtitle">Candidates marked as shortlisted by the recruiter</div>
          </div>
          <ThumbsUp size={16} color="var(--success)" />
        </div>
        {shortlistActivity.length === 0 ? (
          <EmptyState title="Nothing shortlisted yet" description="Shortlist candidates from the leaderboard to track them here." />
        ) : (
          shortlistActivity.map((entry) => (
            <div className="list-row" key={`sl-${entry.result.job_id}-${entry.result.candidate_id}`}>
              <div className="list-main">
                <strong>{entry.candidate?.name || entry.result.candidate_id}</strong>
                <span>{entry.job?.title || entry.result.job_id}</span>
              </div>
              <ScorePill value={entry.result.overall_score} />
              <StatusBadge status={entry.result.status} />
            </div>
          ))
        )}
      </div>
    </main>
  );
}
