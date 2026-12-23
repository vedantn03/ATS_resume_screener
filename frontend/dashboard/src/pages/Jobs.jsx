import { useEffect, useState } from 'react';
import { useNavigate, useSearchParams } from 'react-router-dom';
import {
  Plus,
  Play,
  ChevronDown,
  ChevronUp,
  Loader2,
  Building2,
  GraduationCap,
  Briefcase,
  Info
} from 'lucide-react';
import { useStore } from '../hooks/useStore.jsx';
import JobForm from '../components/JobForm.jsx';
import LoadingState from '../components/LoadingState.jsx';
import EmptyState from '../components/EmptyState.jsx';
import { formatJobExperience } from '../utils/scoreUtils';

// Real backend fields (ParsedJob v0.1): job_id, title, required_skills,
// preferred_skills, min_experience_months, education (list), raw_text.
// There is no job edit/delete endpoint, so those actions are reported as
// unsupported instead of being faked client-side.
export default function Jobs() {
  const navigate = useNavigate();
  const [searchParams] = useSearchParams();
  const {
    jobs,
    jobsLoading,
    jobsError,
    reloadJobs,
    resultsCache,
    matchingJobId,
    createJob,
    runMatch,
    selectedJobId,
    selectJob,
    capabilities
  } = useStore();

  const [formOpen, setFormOpen] = useState(false);
  const [saving, setSaving] = useState(false);
  const [expandedJobId, setExpandedJobId] = useState(null);

  useEffect(() => {
    if (searchParams.get('new') === '1') {
      setFormOpen(true);
      navigate('/jobs', { replace: true });
    }
  }, [searchParams, navigate]);

  async function handleCreate(payload) {
    setSaving(true);
    try {
      await createJob(payload);
      setFormOpen(false);
    } finally {
      setSaving(false);
    }
  }

  async function handleRunMatch(jobId) {
    try {
      await runMatch(jobId);
    } catch {
      /* toast already surfaced */
    }
  }

  if (jobsLoading) {
    return (
      <main className="page">
        <LoadingState variant="stats" count={3} />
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
            description={`${jobsError} Jobs are read live from the backend — nothing is cached or substituted.`}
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
          <h1>Jobs</h1>
          <p>Job postings stored in the shared database, with requirements parsed by the backend job parser.</p>
        </div>
        <div className="page-actions">
          <button type="button" className="btn btn-primary" onClick={() => setFormOpen(true)}>
            <Plus size={15} /> Add new job
          </button>
        </div>
      </div>

      {(!capabilities.jobUpdate || !capabilities.jobDelete) && (
        <div className="card" style={{ display: 'flex', gap: 10, alignItems: 'flex-start', padding: '12px 16px' }}>
          <Info size={16} color="var(--accent-strong)" style={{ flexShrink: 0, marginTop: 2 }} />
          <span style={{ fontSize: 12.5, color: 'var(--text-secondary)' }}>
            Editing and deleting jobs is not available yet — the backend exposes job create/list/get only.
            Once a job update or delete route is added, the dashboard will use it.
          </span>
        </div>
      )}

      {jobs.length === 0 ? (
        <div className="card">
          <EmptyState
            title="No jobs are stored in the database"
            description="Create a job posting below. The backend parses required skills, preferred skills, minimum experience and education from the description text."
            actions={[{ label: 'Create your first job', variant: 'primary', onClick: () => setFormOpen(true) }]}
          />
        </div>
      ) : (
        <div className="grid grid-3">
          {jobs.map((job) => {
            const isMatching = matchingJobId === job.job_id;
            const expanded = expandedJobId === job.job_id;
            const resultCount = (resultsCache[job.job_id]?.data || []).length;
            const hasResults = Boolean(resultsCache[job.job_id]);
            return (
              <div className="card" key={job.job_id} style={{ display: 'flex', flexDirection: 'column', gap: 12 }}>
                <div>
                  <div className="card-title">{job.title}</div>
                  <div className="card-subtitle" style={{ display: 'flex', gap: 8, alignItems: 'center', flexWrap: 'wrap', marginTop: 6 }}>
                    <span className="chip"><Briefcase size={12} /> {formatJobExperience(job.min_experience_months)} minimum</span>
                    {(job.education || []).length > 0 && (
                      <span className="chip"><GraduationCap size={12} /> {(job.education || []).join(', ')}</span>
                    )}
                    <span className="chip"><Building2 size={12} /> {job.job_id}</span>
                  </div>
                </div>

                <div className="skills-row">
                  {(job.required_skills || []).slice(0, 4).map((skill) => (
                    <span className="chip accent" key={skill}>{skill}</span>
                  ))}
                  {(job.required_skills || []).length > 4 && <span className="chip">+{(job.required_skills.length - 4)} more</span>}
                  {(job.required_skills || []).length === 0 && <span className="chip">No required skills parsed</span>}
                </div>

                <div style={{ fontSize: 12, color: 'var(--text-muted)' }}>
                  {hasResults ? `${resultCount} ranked result record(s) stored` : 'No matching results stored yet'}
                </div>

                <div className="toolbar">
                  <button
                    type="button"
                    className="btn btn-primary btn-sm"
                    onClick={() => handleRunMatch(job.job_id)}
                    disabled={isMatching}
                  >
                    {isMatching ? <Loader2 size={13} className="spin" /> : <Play size={13} />}
                    {isMatching ? 'Running…' : hasResults ? 'Run matching again' : 'Run matching'}
                  </button>
                  <button
                    type="button"
                    className="btn btn-secondary btn-sm"
                    onClick={() => { selectJob(job.job_id); navigate('/candidates'); }}
                    disabled={!hasResults}
                  >
                    View rankings
                  </button>
                  <button
                    type="button"
                    className="btn btn-secondary btn-sm"
                    onClick={() => setExpandedJobId(expanded ? null : job.job_id)}
                    aria-expanded={expanded}
                  >
                    {expanded ? <ChevronUp size={13} /> : <ChevronDown size={13} />} Details
                  </button>
                </div>

                {expanded && (
                  <div style={{ borderTop: '1px solid var(--border)', paddingTop: 12, fontSize: 12.5, color: 'var(--text-secondary)', display: 'flex', flexDirection: 'column', gap: 10 }}>
                    <div>
                      <strong style={{ display: 'block', marginBottom: 4 }}>Preferred skills</strong>
                      <div className="skills-row">
                        {(job.preferred_skills || []).map((skill) => <span className="chip" key={skill}>{skill}</span>)}
                        {(job.preferred_skills || []).length === 0 && <span className="chip">None parsed</span>}
                      </div>
                    </div>
                    <div>
                      <strong style={{ display: 'block', marginBottom: 4 }}>Required skills (all)</strong>
                      <div className="skills-row">
                        {(job.required_skills || []).map((skill) => <span className="chip accent" key={skill}>{skill}</span>)}
                      </div>
                    </div>
                    <div>
                      <strong style={{ display: 'block', marginBottom: 4 }}>Job description stored by the backend</strong>
                      <p style={{ margin: 0, whiteSpace: 'pre-wrap', maxHeight: 220, overflowY: 'auto' }}>{job.raw_text}</p>
                    </div>
                    {selectedJobId === job.job_id && <span className="chip success">Currently selected for rankings</span>}
                  </div>
                )}
              </div>
            );
          })}
        </div>
      )}

      {formOpen && (
        <JobForm busy={saving} onCancel={() => setFormOpen(false)} onSubmit={handleCreate} />
      )}
    </main>
  );
}
