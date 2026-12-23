import { useEffect, useState } from 'react';
import { Modal } from './ConfirmDialog';

const EMPTY = {
  title: '',
  description: '',
  required_skills: '',
  preferred_skills: '',
  min_experience_years: '',
  required_education: '',
  department: '',
  location: ''
};

function toFormState(job) {
  if (!job) return { ...EMPTY };
  return {
    title: job.title || '',
    description: job.description || '',
    required_skills: (job.required_skills || []).join(', '),
    preferred_skills: (job.preferred_skills || []).join(', '),
    min_experience_years: job.min_experience_years ?? '',
    required_education: job.required_education || '',
    department: job.department || '',
    location: job.location || ''
  };
}

export default function JobForm({ job, onSubmit, onCancel, busy }) {
  const [form, setForm] = useState(() => toFormState(job));
  const [error, setError] = useState(null);

  useEffect(() => {
    setForm(toFormState(job));
    setError(null);
  }, [job]);

  function update(field) {
    return (event) => setForm((current) => ({ ...current, [field]: event.target.value }));
  }

  async function handleSubmit(event) {
    event.preventDefault();
    if (!form.title.trim()) {
      setError('A job title is required.');
      return;
    }
    if (!form.required_skills.trim()) {
      setError('List at least one required skill.');
      return;
    }
    try {
      await onSubmit(form);
    } catch (submissionError) {
      setError(submissionError?.message || 'Could not save the job.');
    }
  }

  return (
    <Modal
      title={job ? 'Edit job' : 'Add new job'}
      description="Jobs created here are stored locally in this browser during mock-mode development."
      onClose={onCancel}
    >
      <form className="modal-form" onSubmit={handleSubmit}>
        <div className="field">
          <label htmlFor="job-title">Job title *</label>
          <input id="job-title" className="input" value={form.title} onChange={update('title')} placeholder="e.g. Backend Engineer — Python" />
        </div>
        <div className="field">
          <label htmlFor="job-description">Job description</label>
          <textarea id="job-description" className="textarea" value={form.description} onChange={update('description')} placeholder="Describe the role, the team and the day-to-day work." />
        </div>
        <div className="grid grid-half">
          <div className="field">
            <label htmlFor="job-required">Required skills *</label>
            <input id="job-required" className="input" value={form.required_skills} onChange={update('required_skills')} placeholder="Python, SQL, REST APIs" />
            <span className="hint">Comma-separated.</span>
          </div>
          <div className="field">
            <label htmlFor="job-preferred">Preferred skills</label>
            <input id="job-preferred" className="input" value={form.preferred_skills} onChange={update('preferred_skills')} placeholder="Kubernetes, AWS" />
            <span className="hint">Comma-separated.</span>
          </div>
        </div>
        <div className="grid grid-half">
          <div className="field">
            <label htmlFor="job-exp">Minimum experience (years)</label>
            <input id="job-exp" className="input" type="number" min="0" value={form.min_experience_years} onChange={update('min_experience_years')} placeholder="3" />
          </div>
          <div className="field">
            <label htmlFor="job-edu">Required education</label>
            <input id="job-edu" className="input" value={form.required_education} onChange={update('required_education')} placeholder="B.Tech / B.E. or equivalent" />
          </div>
        </div>
        <div className="grid grid-half">
          <div className="field">
            <label htmlFor="job-dept">Department</label>
            <input id="job-dept" className="input" value={form.department} onChange={update('department')} placeholder="Engineering" />
          </div>
          <div className="field">
            <label htmlFor="job-loc">Location</label>
            <input id="job-loc" className="input" value={form.location} onChange={update('location')} placeholder="Pune (Hybrid)" />
          </div>
        </div>
        {error && <span className="chip danger">{error}</span>}
        <div className="modal-actions">
          <button type="button" className="btn btn-secondary" onClick={onCancel} disabled={busy}>
            Cancel
          </button>
          <button type="submit" className="btn btn-primary" disabled={busy}>
            {busy ? 'Saving…' : job ? 'Save changes' : 'Save job'}
          </button>
        </div>
      </form>
    </Modal>
  );
}
