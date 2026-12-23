import { useEffect, useMemo, useState } from 'react';
import { useNavigate, useSearchParams } from 'react-router-dom';
import {
  Plus,
  Pencil,
  Trash2,
  Play,
  ChevronDown,
  ChevronUp,
  Loader2,
  Building2,
  GraduationCap,
  MapPin
} from 'lucide-react';
import { useStore } from '../hooks/useStore.jsx';
import JobForm from '../components/JobForm.jsx';
import ConfirmDialog from '../components/ConfirmDialog.jsx';
import LoadingState from '../components/LoadingState.jsx';
import EmptyState from '../components/EmptyState.jsx';

function formatDate(iso) {
  try {
    return new Date(iso).toLocaleDateString(undefined, { day: 'numeric', month: 'short', year: 'numeric' });
  } catch {
    return '—';
  }
}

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
    updateJob,
    deleteJob,
    runMatch,
    selectedJobId,
    selectJob
  } = useStore();

  const [formOpen, setFormOpen] = useState(false);
  const [editingJob, setEditingJob] = useState(null);
  const [saving, setSaving] = useState(false);
  const [deletingJobId, setDeletingJobId] = useState(null);
  const [deleteBusy, setDeleteBusy] = useState(false);
  const [expandedJobId, setExpandedJobId] = useState(null);

  useEffect(() => {
    if (searchParams.get('new') === '1') {
      setFormOpen(true);
      navigate('/jobs', { replace: true });
    }
  }, [searchParams, navigate]);

  const jobRows = useMemo(
    () =>
      jobs.map((job) => ({
        job,
        resultCount: (resultsCache[job.job_id]?.data || []).length,
        matched: Boolean(resultsCache[job.job_id])
      })),
    [jobs, resultsCache]
  );

  async function handleCreate(payload) {
    setSaving(true);
    try {
      await createJob(payload);
      setFormOpen(false);
    } finally {
      setSaving(false);
    }
  }

  async function handleUpdate(payload) {
    setSaving(true);
    try {
      await updateJob(editingJob.job_id, payload);
      setFormOpen(false);
      setEditingJob(null);
    } finally {
      setSaving(false);
    }
  }

  async function handleDelete() {
    setDeleteBusy(true);
    try {
      await deleteJob(deletingJobId);
      setDeletingJobId(null);
    } finally {
      setDeleteBusy(false);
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
          <h1>Jobs</h1>
          <p>Manage postings and trigger simulated matching runs against the mock candidate pool.</p>
        </div>
        <div className="page-actions">
          <button type="button" className="btn btn-primary" onClick={() => { setEditingJob(null); setFormOpen(true); }}>
            <Plus size={15} /> Add new job
          </button>
        </div>
      </div>

      {jobRows.length === 0 ? (
        <div className="card">
          <EmptyState
            title="No jobs yet"
            description="Create a job posting with required skills to begin screening the mock candidate pool."
            actions={[{ label: 'Create your first job', variant: 'primary', onClick: () => setFormOpen(true) }]}
          />
        </div>
      ) : (
        <div className="grid grid-3">
          {jobRows.map(({ job, resultCount, matched }) => {
            const isMatching = matchingJobId === job.job_id;
            const expanded = expandedJobId === job.job_id;
            return (
              <div className="card" key={job.job_id} style={{ display: 'flex', flexDirection: 'column', gap: 12 }}>
                <div>
                  <div className="card-title">{job.title}</div>
                  <div className="card-subtitle" style={{ display: 'flex', gap: 8, alignItems: 'center', flexWrap: 'wrap', marginTop: 6 }}>
                    <span className="chip"><Building2 size={12} /> {job.department}</span>
                    <span className="chip"><MapPin size={12} /> {job.location}</span>
                    <span className="chip">{job.min_experience_years}+ yrs</span>
                  </div>
                </div>

                <div className="skills-row">
                  {(job.required_skills || []).slice(0, 4).map((skill) => (
                    <span className="chip accent" key={skill}>{skill}</span>
                  ))}
                  {(job.required_skills || []).length > 4 && <span className="chip">+{(job.required_skills.length - 4)} more</span>}
                </div>

                <div style={{ fontSize: 12, color: 'var(--text-muted)' }}>
                  Created {formatDate(job.created_at)} ·{' '}
                  {matched ? `${resultCount} candidate records loaded` : 'No results loaded yet'}
                </div>

                <div className="toolbar">
                  <button
                    type="button"
                    className="btn btn-primary btn-sm"
                    onClick={() => handleRunMatch(job.job_id)}
                    disabled={isMatching}
                  >
                    {isMatching ? <Loader2 size={13} className="spin" /> : <Play size={13} />}
                    {isMatching ? 'Running…' : matched ? 'Run matching again' : 'Run matching'}
                  </button>
                  <button
                    type="button"
                    className="btn btn-secondary btn-sm"
                    onClick={() => { selectJob(job.job_id); navigate('/candidates'); }}
                    disabled={!matched}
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
                  <button type="button" className="btn btn-ghost btn-sm" onClick={() => { setEditingJob(job); setFormOpen(true); }}>
                    <Pencil size={13} /> Edit
                  </button>
                  <button type="button" className="btn btn-ghost-danger btn-sm" onClick={() => setDeletingJobId(job.job_id)}>
                    <Trash2 size={13} /> Delete
                  </button>
                </div>

                {expanded && (
                  <div style={{ borderTop: '1px solid var(--border)', paddingTop: 12, fontSize: 12.5, color: 'var(--text-secondary)', display: 'flex', flexDirection: 'column', gap: 10 }}>
                    <p style={{ margin: 0 }}>{job.description}</p>
                    <div>
                      <strong style={{ display: 'block', marginBottom: 4 }}>Preferred skills</strong>
                      <div className="skills-row">
                        {(job.preferred_skills || []).map((skill) => <span className="chip" key={skill}>{skill}</span>)}
                        {(job.preferred_skills || []).length === 0 && <span className="chip">None listed</span>}
                      </div>
                    </div>
                    <div style={{ display: 'flex', gap: 8, alignItems: 'center' }}>
                      <GraduationCap size={14} /> {job.required_education}
                    </div>
                    {selectedJobId === job.job_id && <span className="chip success">Currently selected for rankings</span>}
                    <span className="mock-pill">Matching output for this job is simulated mock data</span>
                  </div>
                )}
              </div>
            );
          })}
        </div>
      )}

      {formOpen && (
        <JobForm
          job={editingJob}
          busy={saving}
          onCancel={() => { setFormOpen(false); setEditingJob(null); }}
          onSubmit={editingJob ? handleUpdate : handleCreate}
        />
      )}

      {deletingJobId && (
        <ConfirmDialog
          title="Delete this job?"
          description="The job posting and its locally stored mock results will be removed. This cannot be undone."
          confirmLabel="Delete job"
          busy={deleteBusy}
          onConfirm={handleDelete}
          onCancel={() => setDeletingJobId(null)}
        />
      )}
    </main>
  );
}
