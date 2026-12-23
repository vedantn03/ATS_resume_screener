import { useEffect, useState } from 'react';
import { Modal } from './ConfirmDialog';

// Job creation matches the real backend contract exactly:
// POST /api/jobs accepts only { title, text }. Required skills, preferred
// skills, minimum experience and education are parsed server-side from the
// description text (backend/app/parsing/jobs.py) — the UI never invents them.
const EMPTY = { title: '', text: '' };

const PLACEHOLDER_TEXT = `About the role
…

Required Skills:
Python, SQL, Docker

Preferred Skills:
Kubernetes, AWS

Experience:
4+ years

Education:
B.Tech or equivalent`;

export default function JobForm({ onSubmit, onCancel, busy }) {
  const [form, setForm] = useState(EMPTY);
  const [error, setError] = useState(null);

  useEffect(() => {
    setForm(EMPTY);
    setError(null);
  }, []);

  async function handleSubmit(event) {
    event.preventDefault();
    if (!form.title.trim()) {
      setError('A job title is required.');
      return;
    }
    if (!form.text.trim()) {
      setError('A job description is required — the backend parses requirements from it.');
      return;
    }
    try {
      await onSubmit({ title: form.title, text: form.text });
      setForm(EMPTY);
    } catch (submissionError) {
      setError(submissionError?.message || 'Could not save the job.');
    }
  }

  return (
    <Modal
      title="Add new job"
      description="The backend parses required/preferred skills, minimum experience and education from the description text you paste below."
      onClose={onCancel}
    >
      <form className="modal-form" onSubmit={handleSubmit}>
        <div className="field">
          <label htmlFor="job-title">Job title *</label>
          <input
            id="job-title"
            className="input"
            value={form.title}
            onChange={(event) => setForm((current) => ({ ...current, title: event.target.value }))}
            placeholder="e.g. Senior Backend Engineer — Python"
          />
        </div>
        <div className="field">
          <label htmlFor="job-text">Job description *</label>
          <textarea
            id="job-text"
            className="textarea"
            style={{ minHeight: 200 }}
            value={form.text}
            onChange={(event) => setForm((current) => ({ ...current, text: event.target.value }))}
            placeholder={PLACEHOLDER_TEXT}
          />
          <span className="hint">
            Use headings like “Required Skills:”, “Preferred Skills:”, “Experience:” and “Education:” so the parser detects each section.
          </span>
        </div>
        {error && <span className="chip danger">{error}</span>}
        <div className="modal-actions">
          <button type="button" className="btn btn-secondary" onClick={onCancel} disabled={busy}>
            Cancel
          </button>
          <button type="submit" className="btn btn-primary" disabled={busy}>
            {busy ? 'Saving…' : 'Create job'}
          </button>
        </div>
      </form>
    </Modal>
  );
}
