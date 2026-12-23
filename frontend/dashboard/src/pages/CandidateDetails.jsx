import { useEffect, useMemo } from 'react';
import { useNavigate, useParams } from 'react-router-dom';
import { ThumbsUp, Ban, ArrowLeft, Briefcase, GraduationCap, AlertTriangle, Mail, CheckCircle2, XCircle } from 'lucide-react';
import { useStore } from '../hooks/useStore.jsx';
import LoadingState from '../components/LoadingState.jsx';
import EmptyState from '../components/EmptyState.jsx';
import StatusBadge from '../components/StatusBadge.jsx';
import EvidenceList from '../components/EvidenceList.jsx';
import { ScoreRing, ScoreBars, ScorePill } from '../components/ScoreIndicator.jsx';
import CandidateScoreRadar from '../components/CandidateScoreRadar.jsx';
import { deriveWarnings, displayScore } from '../utils/scoreUtils';

function initials(name) {
  return String(name || '?')
    .split(' ')
    .map((part) => part[0])
    .filter(Boolean)
    .slice(0, 2)
    .join('')
    .toUpperCase();
}

export default function CandidateDetails() {
  const { jobId, candidateId } = useParams();
  const navigate = useNavigate();
  const {
    jobs,
    jobsLoading,
    candidates,
    candidatesLoading,
    resultsCache,
    ensureResults,
    candidateById,
    setCandidateStatus
  } = useStore();

  useEffect(() => {
    if (jobId) ensureResults(jobId);
  }, [jobId, ensureResults]);

  const entry = resultsCache[jobId];
  const result = useMemo(
    () => (entry?.data || []).find((row) => row.candidate_id === candidateId) || null,
    [entry, candidateId]
  );
  const candidate = candidateById(candidateId);
  const job = jobs.find((row) => row.job_id === jobId) || null;
  const warnings = useMemo(() => (result ? deriveWarnings(result) : []), [result]);

  const loading = jobsLoading || candidatesLoading || entry?.loading || (!entry && Boolean(jobId));
  const invalid = !loading && (!result || !candidate);

  if (loading) {
    return (
      <main className="page">
        <LoadingState variant="details" />
      </main>
    );
  }

  if (invalid) {
    return (
      <main className="page">
        <div className="card">
          <EmptyState
            icon="candidate"
            title="Candidate record unavailable"
            description="No result record exists for this candidate and job combination in the loaded mock data."
            actions={[
              { label: 'Back to leaderboard', variant: 'primary', onClick: () => navigate('/candidates') }
            ]}
          />
        </div>
      </main>
    );
  }

  return (
    <main className="page">
      <div className="card" style={{ display: 'flex', gap: 22, alignItems: 'center', flexWrap: 'wrap' }}>
        <div className="avatar" style={{ width: 64, height: 64, fontSize: 20 }}>{initials(candidate.name)}</div>
        <div style={{ flex: 1, minWidth: 220 }}>
          <h1 style={{ margin: 0, fontSize: 20 }}>{candidate.name}</h1>
          <div className="card-subtitle" style={{ display: 'flex', gap: 10, alignItems: 'center', flexWrap: 'wrap', marginTop: 6 }}>
            <span style={{ display: 'inline-flex', gap: 5, alignItems: 'center' }}><Mail size={13} /> {candidate.email}</span>
            <span className="chip accent">Rank #{result.rank} of {entry.data.length}</span>
            <StatusBadge status={result.status} />
          </div>
          <div style={{ fontSize: 12.5, color: 'var(--text-muted)', marginTop: 8 }}>
            Applying for <strong>{job ? job.title : jobId}</strong> · component scores below are supplied mock fixtures.
          </div>
        </div>
        <ScoreRing value={result.overall_score} />
        <div className="toolbar">
          <button
            type="button"
            className="btn btn-success"
            onClick={() => setCandidateStatus(jobId, candidateId, 'shortlisted')}
            disabled={result.status === 'shortlisted'}
          >
            <ThumbsUp size={15} /> Shortlist
          </button>
          <button
            type="button"
            className="btn btn-danger"
            onClick={() => setCandidateStatus(jobId, candidateId, 'rejected')}
            disabled={result.status === 'rejected'}
          >
            <Ban size={15} /> Reject
          </button>
          <button type="button" className="btn btn-secondary" onClick={() => navigate('/candidates')}>
            <ArrowLeft size={15} /> Back to leaderboard
          </button>
        </div>
      </div>

      <div className="grid grid-2-1">
        <div className="card">
          <div className="card-header">
            <div>
              <div className="card-title">Component score breakdown</div>
              <div className="card-subtitle">Skill, semantic similarity, experience fit and education fit as supplied</div>
            </div>
            <span className="chip accent">Overall {displayScore(result.overall_score)}</span>
          </div>
          <ScoreBars scores={result.scores} />
        </div>

        <div className="card">
          <div className="card-header">
            <div>
              <div className="card-title">Score profile</div>
              <div className="card-subtitle">Radar view of supplied component scores</div>
            </div>
          </div>
          <CandidateScoreRadar scores={result.scores} />
        </div>
      </div>

      <div className="grid grid-half">
        <div className="card">
          <div className="card-header">
            <div>
              <div className="card-title">Skill match</div>
              <div className="card-subtitle">Matched vs missing requirements for this job</div>
            </div>
            <CheckCircle2 size={16} color="var(--success)" />
          </div>
          <div style={{ display: 'flex', flexDirection: 'column', gap: 14 }}>
            <div>
              <strong style={{ display: 'block', fontSize: 12.5, marginBottom: 8, color: 'var(--success)' }}>Matched skills</strong>
              <div className="skills-row">
                {(result.matched_skills || []).length === 0 ? (
                  <span className="chip">No matched skills recorded</span>
                ) : (
                  result.matched_skills.map((skill) => <span className="chip success" key={skill}>✓ {skill}</span>)
                )}
              </div>
            </div>
            <div>
              <strong style={{ display: 'block', fontSize: 12.5, marginBottom: 8, color: 'var(--danger)' }}>Missing skills</strong>
              <div className="skills-row">
                {(result.missing_skills || []).length === 0 ? (
                  <span className="chip">No missing skills recorded</span>
                ) : (
                  result.missing_skills.map((skill) => <span className="chip danger" key={skill}>✗ {skill}</span>)
                )}
              </div>
            </div>
          </div>
        </div>

        <div className="card">
          <div className="card-header">
            <div>
              <div className="card-title">Resume evidence</div>
              <div className="card-subtitle">Excerpts supplied with the result record only</div>
            </div>
          </div>
          <EvidenceList evidence={result.evidence} />
        </div>
      </div>

      <div className="grid grid-half">
        <div className="card">
          <div className="card-header">
            <div>
              <div className="card-title">Candidate profile</div>
              <div className="card-subtitle">Fictional mock profile parsed from the mock resume store</div>
            </div>
          </div>
          <div className="compare-metric-row"><span className="metric-name">Total experience</span><span>{candidate.experience_years} year(s)</span></div>
          <div className="compare-metric-row"><span className="metric-name">Education</span><span>{candidate.education}</span></div>
          <div className="compare-metric-row"><span className="metric-name">Listed skills</span><span>{(candidate.skills || []).join(', ')}</span></div>
          <div style={{ marginTop: 14 }}>
            <strong style={{ display: 'flex', gap: 7, alignItems: 'center', fontSize: 12.5, marginBottom: 8 }}><Briefcase size={14} /> Work experience</strong>
            {(candidate.work_experience || []).map((role, index) => (
              <div className="evidence-item" key={index} style={{ marginBottom: 8 }}>
                <span className="evidence-requirement">{role.title} · {role.company}</span>
                <span className="evidence-text">{role.duration} — {role.highlights}</span>
              </div>
            ))}
          </div>
          <div style={{ marginTop: 10, display: 'flex', gap: 7, alignItems: 'center', fontSize: 12.5, color: 'var(--text-secondary)' }}>
            <GraduationCap size={14} /> {candidate.education}
          </div>
        </div>

        <div className="card">
          <div className="card-header">
            <div>
              <div className="card-title">Evaluation warnings</div>
              <div className="card-subtitle">Data quality notes derived from the supplied record</div>
            </div>
            <AlertTriangle size={16} color="var(--warning)" />
          </div>
          {warnings.length === 0 ? (
            <div className="strength-note"><XCircle size={14} /> No evaluation warnings were recorded for this candidate.</div>
          ) : (
            <div className="warning-list">
              {warnings.map((warning, index) => (
                <div className="warning-item" key={index}>
                  <AlertTriangle size={14} style={{ flexShrink: 0, marginTop: 2 }} />
                  <span>{warning}</span>
                </div>
              ))}
            </div>
          )}
          <div style={{ marginTop: 14 }}>
            <div className="card-title" style={{ fontSize: 13 }}>Component summary</div>
            <div style={{ display: 'flex', gap: 8, flexWrap: 'wrap', marginTop: 8 }}>
              <ScorePill value={result.scores?.skill} />
              <ScorePill value={result.scores?.semantic} />
              <ScorePill value={result.scores?.experience} />
              <ScorePill value={result.scores?.education} />
            </div>
          </div>
        </div>
      </div>
    </main>
  );
}
