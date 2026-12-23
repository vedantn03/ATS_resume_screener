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
  Hourglass,
  Plus,
  Trophy,
  ArrowRight
} from 'lucide-react';
import { useStore } from '../hooks/useStore.jsx';
import StatCard from '../components/StatCard.jsx';
import LoadingState from '../components/LoadingState.jsx';
import EmptyState from '../components/EmptyState.jsx';
import ScorePill from '../components/ScoreIndicator.jsx';
import StatusBadge from '../components/StatusBadge.jsx';
import { averageOf, bucketScores, displayScore } from '../utils/scoreUtils';

// Backend note: there is no aggregate stats endpoint, so these figures are
// computed client-side from the real records the backend returned (jobs list,
// candidate list and each job's persisted match results). No value here is
// hardcoded — an empty database renders zeros and empty lists.
export default function Dashboard() {
  const {
    jobs,
    jobsLoading,
    jobsError,
    reloadJobs,
    candidates,
    candidatesLoading,
    candidatesError,
    resultsCache,
    ensureResults,
    retryAll,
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
      awaitingReview: allResults.filter((result) => result.status === 'new').length
    };
  }, [allResults, jobs, candidates]);

  const distribution = useMemo(() => bucketScores(allResults), [allResults]);

  const rankedJobId = selectedJobId || jobs[0]?.job_id || null;
  const rankedJob = jobs.find((job) => job.job_id === rankedJobId) || null;

  const topCandidates = useMemo(() => {
    const rows = (resultsCache[rankedJobId]?.data || [])
      .slice()
      .sort((a, b) => (a.rank ?? Infinity) - (b.rank ?? Infinity))
      .slice(0, 4);
    return rows.map((result) => ({
      result,
      candidate: candidates.find((c) => c.candidate_id === result.candidate_id)
    }));
  }, [resultsCache, rankedJobId, candidates]);

  const decisionActivity = useMemo(
    () =>
      allResults
        .filter((result) => result.status === 'shortlisted' || result.status === 'rejected')
        .slice(0, 5)
        .map((result) => ({
          result,
          candidate: candidates.find((c) => c.candidate_id === result.candidate_id),
          job: jobs.find((job) => job.job_id === result.job_id)
        })),
    [allResults, candidates, jobs]
  );

  const awaitingReview = useMemo(
    () =>
      allResults
        .filter((result) => result.status === 'new')
        .slice(0, 5)
        .map((result) => ({
          result,
          candidate: candidates.find((c) => c.candidate_id === result.candidate_id),
          job: jobs.find((job) => job.job_id === result.job_id)
        })),
    [allResults, candidates, jobs]
  );

  const connectionError = jobsError || candidatesError;

  if (jobsLoading || candidatesLoading) {
    return (
      <main className="page">
        <LoadingState variant="stats" count={6} />
        <LoadingState variant="table" rows={4} />
      </main>
    );
  }

  if (connectionError) {
    return (
      <main className="page">
        <div className="card">
          <EmptyState
            icon="error"
            title="Backend connection failed"
            description={`${connectionError} The dashboard shows live database records only — no cached or sample data is substituted.`}
            actions={[{ label: 'Retry connection', variant: 'primary', onClick: retryAll }]}
          />
        </div>
      </main>
    );
  }

  const hasNoData = jobs.length === 0 && candidates.length === 0;

  return (
    <main className="page">
      <div className="page-head">
        <div>
          <h1>Screening overview</h1>
          <p>Live roll-up of jobs, parsed candidates and persisted match results from the backend database.</p>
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
        <StatCard icon={Briefcase} label="Total jobs" value={stats.totalJobs} hint="Jobs stored in the database" />
        <StatCard icon={Users} iconTone="blue" label="Total candidates" value={stats.totalCandidates} hint="Parsed candidate records loaded" />
        <StatCard icon={ClipboardCheck} iconTone="accent" label="Candidates screened" value={stats.screened} hint="Distinct candidates with stored results" />
        <StatCard icon={Gauge} iconTone="success" label="Average match score" value={displayScore(stats.averageScore)} hint="Null scores excluded from the mean" />
        <StatCard icon={ThumbsUp} iconTone="success" label="Shortlisted" value={stats.shortlisted} hint="Status set via the results API" />
        <StatCard icon={Hourglass} iconTone="warning" label="Awaiting review" value={stats.awaitingReview} hint="Results still in status “new”" />
      </div>

      {hasNoData && (
        <div className="card">
          <EmptyState
            title="The database has no records yet"
            description="Upload resumes through the resume parser to store candidates, create a job here, then run matching to generate rankings."
            actions={[
              { label: 'Create a job', variant: 'primary', onClick: () => navigate('/jobs?new=1') },
              { label: 'Reload', onClick: retryAll }
            ]}
          />
        </div>
      )}

      {!hasNoData && (
        <>
          <div className="grid grid-2-1">
            <div className="card">
              <div className="card-header">
                <div>
                  <div className="card-title">Candidate score distribution</div>
                  <div className="card-subtitle">Overall match scores across stored results for loaded jobs</div>
                </div>
                <span className="chip accent">{allResults.length} stored results</span>
              </div>
              {allResults.length === 0 ? (
                <EmptyState
                  title="No stored match results yet"
                  description="Run matching for a job to populate rankings — the distribution chart renders only real stored scores."
                />
              ) : (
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
              )}
            </div>

            <div className="card">
              <div className="card-header">
                <div>
                  <div className="card-title">Top-ranked candidates</div>
                  <div className="card-subtitle">{rankedJob ? rankedJob.title : 'No job selected'}</div>
                </div>
              </div>
              {topCandidates.length === 0 ? (
                <EmptyState
                  title="No ranked candidates yet"
                  description="Run matching for this job to generate and persist its leaderboard."
                  actions={[{ label: 'Go to jobs', onClick: () => navigate('/jobs') }]}
                />
              ) : (
                topCandidates.map(({ result, candidate }) => (
                  <div className="list-row" key={result.candidate_id}>
                    <span className="rank-cell rank-top">{result.rank ? `#${result.rank}` : '—'}</span>
                    <div className="list-main">
                      <strong>{candidate?.contact?.name || result.candidate_id}</strong>
                      <span>{candidate?.contact?.email || 'Email not on record'}</span>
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
                  <div className="card-title">Jobs in the database</div>
                  <div className="card-subtitle">Parsed requirements stored by the backend job parser</div>
                </div>
                <Link className="btn btn-ghost btn-sm" to="/jobs">
                  All jobs <ArrowRight size={13} />
                </Link>
              </div>
              {jobs.length === 0 ? (
                <EmptyState
                  title="No jobs stored yet"
                  description="Create a job posting to start screening stored candidates."
                  actions={[{ label: 'Create job', variant: 'primary', onClick: () => navigate('/jobs?new=1') }]}
                />
              ) : (
                jobs.slice(0, 5).map((job) => (
                  <div className="list-row" key={job.job_id}>
                    <div className="list-main">
                      <strong>{job.title}</strong>
                      <span>
                        {(job.required_skills || []).length} required skill(s) parsed ·{' '}
                        {(job.preferred_skills || []).length} preferred ·{' '}
                        {job.min_experience_months != null ? `${Math.round(job.min_experience_months / 12)} yr minimum` : 'experience not parsed'}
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
                  <div className="card-title">Recent recruiter decisions</div>
                  <div className="card-subtitle">Shortlist and reject statuses stored via the results API</div>
                </div>
              </div>
              {decisionActivity.length === 0 ? (
                <EmptyState
                  title="No decisions recorded yet"
                  description="Shortlist or reject candidates from the leaderboard to track decisions here."
                />
              ) : (
                decisionActivity.map((entry) => (
                  <div className="list-row" key={`${entry.result.job_id}-${entry.result.candidate_id}`}>
                    <div className="list-main">
                      <strong>{entry.candidate?.contact?.name || entry.result.candidate_id}</strong>
                      <span>{entry.job?.title || entry.result.job_id}</span>
                    </div>
                    <StatusBadge status={entry.result.status} />
                  </div>
                ))
              )}

              <div className="card-title" style={{ fontSize: 13, margin: '14px 0 4px' }}>Awaiting recruiter review</div>
              {awaitingReview.length === 0 ? (
                <div className="page-note" style={{ padding: '6px 2px' }}>No results are pending review.</div>
              ) : (
                awaitingReview.map((entry) => (
                  <div className="list-row" key={`new-${entry.result.job_id}-${entry.result.candidate_id}`}>
                    <div className="list-main">
                      <strong>{entry.candidate?.contact?.name || entry.result.candidate_id}</strong>
                      <span>{entry.job?.title || entry.result.job_id}</span>
                    </div>
                    <ScorePill value={entry.result.overall_score} />
                  </div>
                ))
              )}
            </div>
          </div>
        </>
      )}
    </main>
  );
}
