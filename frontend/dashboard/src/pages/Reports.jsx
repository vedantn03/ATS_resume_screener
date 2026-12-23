import { useEffect, useMemo, useState } from 'react';
import { Download, Printer, RotateCcw, FileSpreadsheet, FileText } from 'lucide-react';
import { useStore } from '../hooks/useStore.jsx';
import { useToast } from '../components/Toast.jsx';
import LoadingState from '../components/LoadingState.jsx';
import EmptyState from '../components/EmptyState.jsx';
import StatusBadge from '../components/StatusBadge.jsx';
import { ScorePill } from '../components/ScoreIndicator.jsx';
import { downloadCsv, timestampSlug } from '../utils/csv.js';
import { COMPONENT_LABELS, SCORE_COMPONENTS } from '../utils/scoreUtils';

function formatWhen(iso) {
  try {
    return new Date(iso).toLocaleString(undefined, { dateStyle: 'medium', timeStyle: 'short' });
  } catch {
    return '';
  }
}

export default function Reports() {
  const {
    jobs,
    jobsLoading,
    jobsError,
    reloadJobs,
    candidates,
    candidatesLoading,
    resultsCache,
    ensureResults,
    selectedJobId,
    selectJob,
    resetMockData,
    isMock
  } = useStore();
  const toast = useToast();

  const [printPayload, setPrintPayload] = useState(null);
  const [printCandidateId, setPrintCandidateId] = useState('');

  const activeJobId = selectedJobId || jobs[0]?.job_id || null;

  useEffect(() => {
    if (activeJobId) ensureResults(activeJobId);
  }, [activeJobId, ensureResults]);

  // Trigger the browser print dialog only after the printable markup exists.
  useEffect(() => {
    if (!printPayload) return undefined;
    const timer = setTimeout(() => window.print(), 80);
    return () => clearTimeout(timer);
  }, [printPayload]);

  const entry = resultsCache[activeJobId];
  const job = jobs.find((row) => row.job_id === activeJobId) || null;

  const rows = useMemo(
    () =>
      (entry?.data || []).map((result) => {
        const candidate = candidates.find((c) => c.candidate_id === result.candidate_id);
        return {
          ...result,
          name: candidate?.name || 'Unknown candidate',
          email: candidate?.email || '',
          experience_years: candidate?.experience_years ?? '',
          education: candidate?.education || ''
        };
      }),
    [entry, candidates]
  );

  function guardExport(count, label) {
    if (count === 0) {
      toast.info(`Nothing to export — no ${label} records are loaded for this job.`);
      return false;
    }
    return true;
  }

  function exportRankings() {
    const headers = {
      rank: 'Rank',
      name: 'Candidate',
      email: 'Email',
      overall_score: 'Overall score',
      status: 'Status',
      candidate_id: 'Candidate ID',
      job_id: 'Job ID'
    };
    const payload = rows.map((row) => ({
      rank: row.rank,
      name: row.name,
      email: row.email,
      overall_score: row.overall_score ?? 'N/A',
      status: row.status,
      candidate_id: row.candidate_id,
      job_id: row.job_id
    }));
    try {
      const count = downloadCsv(`rankings_${activeJobId}_${timestampSlug()}`, headers, payload);
      if (guardExport(count, 'ranking')) toast.success(`Rankings CSV downloaded (${count} rows).`);
    } catch {
      toast.error('Rankings export failed — please retry.');
    }
  }

  function exportBreakdown() {
    const headers = {
      rank: 'Rank',
      name: 'Candidate',
      overall_score: 'Overall score',
      skill_score: 'Skill score',
      semantic_score: 'Semantic score',
      experience_score: 'Experience score',
      education_score: 'Education score',
      matched_skills: 'Matched skills',
      missing_skills: 'Missing skills',
      status: 'Recruiter status'
    };
    const payload = rows.map((row) => ({
      rank: row.rank,
      name: row.name,
      overall_score: row.overall_score ?? 'N/A',
      skill_score: row.scores?.skill ?? 'N/A',
      semantic_score: row.scores?.semantic ?? 'N/A',
      experience_score: row.scores?.experience ?? 'N/A',
      education_score: row.scores?.education ?? 'N/A',
      matched_skills: (row.matched_skills || []).join('; '),
      missing_skills: (row.missing_skills || []).join('; '),
      status: row.status
    }));
    try {
      const count = downloadCsv(`score_breakdown_${activeJobId}_${timestampSlug()}`, headers, payload);
      if (guardExport(count, 'score breakdown')) toast.success(`Score breakdown CSV downloaded (${count} rows).`);
    } catch {
      toast.error('Score breakdown export failed — please retry.');
    }
  }

  function printJobReport() {
    if (rows.length === 0) {
      toast.info('Nothing to print — no results are loaded for this job.');
      return;
    }
    setPrintPayload({ type: 'job', job, rows });
  }

  function printCandidateReport() {
    const row = rows.find((item) => item.candidate_id === printCandidateId);
    if (!row) {
      toast.info('Select a candidate first.');
      return;
    }
    setPrintPayload({ type: 'candidate', job, row });
  }

  if (jobsLoading || candidatesLoading) {
    return (
      <main className="page">
        <LoadingState variant="stats" count={3} />
        <LoadingState variant="table" rows={5} />
      </main>
    );
  }

  if (jobsError) {
    return (
      <main className="page">
        <div className="card">
          <EmptyState
            icon="error"
            title="Report data could not be loaded"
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
          <h1>Reports</h1>
          <p>Export supplied match results as real CSV files or printable recruiter reports.</p>
        </div>
        {isMock && (
          <button type="button" className="btn btn-secondary" onClick={resetMockData}>
            <RotateCcw size={15} /> Reset mock workspace
          </button>
        )}
      </div>

      <div className="card">
        <div className="toolbar" style={{ marginBottom: 14 }}>
          <select className="select" value={activeJobId || ''} onChange={(event) => selectJob(event.target.value)} aria-label="Select job for reports">
            {jobs.length === 0 && <option value="">No jobs available</option>}
            {jobs.map((item) => (
              <option key={item.job_id} value={item.job_id}>{item.title}</option>
            ))}
          </select>
          <span className="chip accent">{rows.length} result records</span>
          {entry?.error && <span className="chip danger">Results error: {entry.error}</span>}
        </div>

        <div className="toolbar">
          <button type="button" className="btn btn-primary" onClick={exportRankings} disabled={rows.length === 0}>
            <Download size={15} /> Export rankings CSV
          </button>
          <button type="button" className="btn btn-primary" onClick={exportBreakdown} disabled={rows.length === 0}>
            <FileSpreadsheet size={15} /> Export score breakdown CSV
          </button>
          <button type="button" className="btn btn-secondary" onClick={printJobReport} disabled={rows.length === 0}>
            <Printer size={15} /> Print job-wise candidate report
          </button>
          <select
            className="select"
            value={printCandidateId}
            onChange={(event) => setPrintCandidateId(event.target.value)}
            aria-label="Select candidate for printable report"
            disabled={rows.length === 0}
          >
            <option value="">Select candidate to print…</option>
            {rows.map((row) => (
              <option key={row.candidate_id} value={row.candidate_id}>
                #{row.rank} — {row.name}
              </option>
            ))}
          </select>
          <button type="button" className="btn btn-secondary" onClick={printCandidateReport} disabled={!printCandidateId}>
            <FileText size={15} /> Print candidate report
          </button>
        </div>
      </div>

      {rows.length === 0 ? (
        <div className="card">
          <EmptyState
            icon="candidate"
            title="No results to report yet"
            description="Run matching for the selected job to generate reportable candidate records."
          />
        </div>
      ) : (
        <div className="card">
          <div className="card-header">
            <div>
              <div className="card-title">Report preview — {job ? job.title : activeJobId}</div>
              <div className="card-subtitle">Same records the exports and printouts contain; unavailable scores show as N/A</div>
            </div>
          </div>
          <div className="table-wrap">
            <table className="data-table">
              <thead>
                <tr>
                  <th>Rank</th>
                  <th>Candidate</th>
                  <th>Overall</th>
                  <th>Skill</th>
                  <th>Semantic</th>
                  <th>Experience</th>
                  <th>Education</th>
                  <th>Status</th>
                  <th>Matched / missing</th>
                </tr>
              </thead>
              <tbody>
                {rows.map((row) => (
                  <tr key={row.candidate_id}>
                    <td className="rank-cell">#{row.rank}</td>
                    <td className="candidate-cell">
                      <strong>{row.name}</strong>
                      <span>{row.email}</span>
                    </td>
                    <td><ScorePill value={row.overall_score} /></td>
                    <td><ScorePill value={row.scores?.skill} /></td>
                    <td><ScorePill value={row.scores?.semantic} /></td>
                    <td><ScorePill value={row.scores?.experience} /></td>
                    <td><ScorePill value={row.scores?.education} /></td>
                    <td><StatusBadge status={row.status} /></td>
                    <td style={{ fontSize: 12 }}>
                      {(row.matched_skills || []).length} matched / {(row.missing_skills || []).length} missing
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}

      {printPayload?.type === 'job' && (
        <div className="print-area">
          <h1>Candidate ranking report — {printPayload.job?.title || printPayload.rows[0]?.job_id}</h1>
          <div className="print-meta">
            Generated {formatWhen(new Date().toISOString())} · TalentLens recruiter dashboard · MOCK DATA — scores are simulated fixtures, not AI predictions.
          </div>
          <div className="print-section">
            <h2>Job requirements</h2>
            <p>Required skills: {(printPayload.job?.required_skills || []).join(', ')}</p>
            <p>Preferred skills: {(printPayload.job?.preferred_skills || []).join(', ')}</p>
            <p>Minimum experience: {printPayload.job?.min_experience_years} year(s) · Education: {printPayload.job?.required_education}</p>
          </div>
          <div className="print-section">
            <h2>Candidate rankings</h2>
            <table>
              <thead>
                <tr>
                  <th>Rank</th><th>Candidate</th><th>Email</th><th>Overall</th><th>Status</th><th>Matched skills</th><th>Missing skills</th>
                </tr>
              </thead>
              <tbody>
                {printPayload.rows.map((row) => (
                  <tr key={row.candidate_id}>
                    <td>{row.rank}</td>
                    <td>{row.name}</td>
                    <td>{row.email}</td>
                    <td>{row.overall_score ?? 'N/A'}</td>
                    <td>{row.status}</td>
                    <td>{(row.matched_skills || []).join(', ')}</td>
                    <td>{(row.missing_skills || []).join(', ')}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          <div className="print-section">
            <h2>Component score breakdown</h2>
            <table>
              <thead>
                <tr>
                  <th>Candidate</th><th>Skill</th><th>Semantic</th><th>Experience</th><th>Education</th>
                </tr>
              </thead>
              <tbody>
                {printPayload.rows.map((row) => (
                  <tr key={row.candidate_id}>
                    <td>{row.name}</td>
                    <td>{row.scores?.skill ?? 'N/A'}</td>
                    <td>{row.scores?.semantic ?? 'N/A'}</td>
                    <td>{row.scores?.experience ?? 'N/A'}</td>
                    <td>{row.scores?.education ?? 'N/A'}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}

      {printPayload?.type === 'candidate' && (
        <div className="print-area">
          <h1>Candidate screening report — {printPayload.row.name}</h1>
          <div className="print-meta">
            Generated {formatWhen(new Date().toISOString())} · Job: {printPayload.job?.title} · MOCK DATA — simulated results, not AI predictions.
          </div>
          <div className="print-section">
            <h2>Summary</h2>
            <p>Email: {printPayload.row.email}</p>
            <p>Rank: #{printPayload.row.rank} · Overall match: {printPayload.row.overall_score ?? 'N/A'} · Recruiter status: {printPayload.row.status}</p>
            <p>Total experience: {printPayload.row.experience_years || 'N/A'} year(s) · Education: {printPayload.row.education || 'N/A'}</p>
          </div>
          <div className="print-section">
            <h2>Component scores</h2>
            <table>
              <thead>
                <tr><th>Component</th><th>Score</th></tr>
              </thead>
              <tbody>
                <tr><td>Overall match</td><td>{printPayload.row.overall_score ?? 'N/A'}</td></tr>
                {SCORE_COMPONENTS.map((component) => (
                  <tr key={component}>
                    <td>{COMPONENT_LABELS[component]}</td>
                    <td>{printPayload.row.scores?.[component] ?? 'N/A'}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          <div className="print-section">
            <h2>Skills</h2>
            <p>Matched: {(printPayload.row.matched_skills || []).join(', ') || 'None'}</p>
            <p>Missing: {(printPayload.row.missing_skills || []).join(', ') || 'None'}</p>
          </div>
          <div className="print-section">
            <h2>Resume evidence</h2>
            {(printPayload.row.evidence || []).map((item, index) => (
              <p key={index}>
                {item.requirement}: {item.resume_text || 'Evidence unavailable'}
              </p>
            ))}
          </div>
        </div>
      )}
    </main>
  );
}
