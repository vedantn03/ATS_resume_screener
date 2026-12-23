import { useEffect, useMemo } from 'react';
import { useNavigate, useParams } from 'react-router-dom';
import {
  ThumbsUp,
  Ban,
  ArrowLeft,
  Briefcase,
  GraduationCap,
  AlertTriangle,
  Mail,
  CheckCircle2,
  XCircle,
  Info
} from 'lucide-react';
import { useStore } from '../hooks/useStore.jsx';
import LoadingState from '../components/LoadingState.jsx';
import EmptyState from '../components/EmptyState.jsx';
import StatusBadge from '../components/StatusBadge.jsx';
import EvidenceList from '../components/EvidenceList.jsx';
import { ScoreRing, ScoreBars, ScorePill } from '../components/ScoreIndicator.jsx';
import CandidateScoreRadar from '../components/CandidateScoreRadar.jsx';
import { deriveWarnings, displayScore, formatExperienceMonths } from '../utils/scoreUtils';

function initials(name) {
  return String(name || '?')
    .split(' ')
    .map((part) => part[0])
    .filter(Boolean)
    .slice(0, 2)
    .join('')
    .toUpperCase();
}

function experienceLabel(entry) {
  const parts = [entry.start_date, entry.end_date].filter(Boolean).join(' – ') || 'Dates not parsed';
  const duration = entry.duration_months != null ? ` (${formatExperienceMonths(entry.duration_months)})` : '';
  return `${parts}${duration}`;
}

function educationLabel(entry) {
  const bits = [entry.degree, entry.field_of_study].filter(Boolean).join(' in ');
  const tail = [entry.institution, entry.graduation_year].filter((v) => v !== null && v !== undefined).join(', ');
  return [bits || 'Qualification', tail].filter(Boolean).join(' — ');
}

// Real record sources only:
// - result: MatchResult v0.1 from GET /api/jobs/{job_id}/results
// - candidate: Candidate v0.1 from the candidates API (contact, skills with
//   found_as resume evidence, experience, education, warnings)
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
  const warnings = useMemo(
    () => (result ? deriveWarnings(result, candidate?.warnings || []) : []),
    [result, candidate]
  );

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
            description="No stored match result exists for this candidate and job combination."
            actions={[
              { label: 'Back to leaderboard', variant: 'primary', onClick: () => navigate('/candidates') }
            ]}
          />
        </div>
      </main>
    );
  }

  const contact = candidate.contact || {};
  const totalRanked = entry.data.length;

  return (
    <main className="page">
      <div className="card" style={{ display: 'flex', gap: 22, alignItems: 'center', flexWrap: 'wrap' }}>
        <div className="avatar" style={{ width: 64, height: 64, fontSize: 20 }}>{initials(contact.name)}</div>
        <div style={{ flex: 1, minWidth: 220 }}>
          <h1 style={{ margin: 0, fontSize: 20 }}>{contact.name || 'Name not on record'}</h1>
          <div className="card-subtitle" style={{ display: 'flex', gap: 10, alignItems: 'center', flexWrap: 'wrap', marginTop: 6 }}>
            <span style={{ display: 'inline-flex', gap: 5, alignItems: 'center' }}>
              <Mail size={13} /> {contact.email || 'Email not on record'}
            </span>
            <span className="chip accent">{result.rank ? `Rank #${result.rank}` : 'Unranked'}{totalRanked ? ` of ${totalRanked}` : ''}</span>
            <StatusBadge status={result.status} />
            {result.is_mock && <span className="chip warning">mock matcher output</span>}
          </div>
          <div style={{ fontSize: 12.5, color: 'var(--text-muted)', marginTop: 8 }}>
            Matched against <strong>{job ? job.title : jobId}</strong> · all figures below are stored backend records.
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
              <div className="card-subtitle">Skill, semantic similarity, experience fit and education fit as stored by the backend</div>
            </div>
            <span className="chip accent">Overall {displayScore(result.overall_score)}</span>
          </div>
          <ScoreBars scores={result.scores} />
        </div>

        <div className="card">
          <div className="card-header">
            <div>
              <div className="card-title">Score profile</div>
              <div className="card-subtitle">Radar view of stored component scores</div>
            </div>
          </div>
          <CandidateScoreRadar scores={result.scores} />
        </div>
      </div>

      <div className="grid grid-half">
        <div className="card">
          <div className="card-header">
            <div>
              <div className="card-title">Skill gap</div>
              <div className="card-subtitle">Matched vs missing requirements computed by the matching pipeline</div>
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
              <div className="card-title">Match evidence</div>
              <div className="card-subtitle">Evidence records returned with the stored match result</div>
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
              <div className="card-subtitle">Structured record parsed from the uploaded resume</div>
            </div>
          </div>
          <div className="compare-metric-row"><span className="metric-name">Total experience</span><span>{formatExperienceMonths(candidate.total_experience_months)}</span></div>
          <div className="compare-metric-row"><span className="metric-name">Location</span><span>{contact.location || 'Not on record'}</span></div>
          <div className="compare-metric-row"><span className="metric-name">Skills on record</span><span>{(candidate.skills || []).length}</span></div>

          <div style={{ marginTop: 14 }}>
            <strong style={{ display: 'flex', gap: 7, alignItems: 'center', fontSize: 12.5, marginBottom: 8 }}><Briefcase size={14} /> Work experience</strong>
            {(candidate.experience || []).length === 0 ? (
              <div className="evidence-item unavailable">
                <span className="evidence-text none">No experience entries were parsed from this resume.</span>
              </div>
            ) : (
              (candidate.experience || []).map((role, index) => (
                <div className="evidence-item" key={index} style={{ marginBottom: 8 }}>
                  <span className="evidence-requirement">{role.title || 'Role'} · {role.company || 'Company not parsed'}</span>
                  <span className="evidence-text">{experienceLabel(role)}</span>
                  {role.description && <span className="evidence-text">{role.description}</span>}
                </div>
              ))
            )}
          </div>

          <div style={{ marginTop: 12 }}>
            <strong style={{ display: 'flex', gap: 7, alignItems: 'center', fontSize: 12.5, marginBottom: 8 }}><GraduationCap size={14} /> Education</strong>
            {(candidate.education || []).length === 0 ? (
              <div className="evidence-item unavailable">
                <span className="evidence-text none">No education entries were parsed from this resume.</span>
              </div>
            ) : (
              (candidate.education || []).map((edu, index) => (
                <div className="evidence-item" key={index} style={{ marginBottom: 8 }}>
                  <span className="evidence-requirement">{educationLabel(edu)}</span>
                  {edu.grade && <span className="evidence-text">Grade: {edu.grade}</span>}
                </div>
              ))
            )}
          </div>
        </div>

        <div className="card">
          <div className="card-header">
            <div>
              <div className="card-title">Skills with resume evidence</div>
              <div className="card-subtitle">Each parsed skill carries the resume text it was found in (found_as)</div>
            </div>
          </div>
          {(candidate.skills || []).length === 0 ? (
            <div className="evidence-item unavailable">
              <span className="evidence-text none">No dictionary skills were detected in this resume.</span>
            </div>
          ) : (
            <div className="skills-grid">
              {(candidate.skills || []).map((skill, index) => (
                <div className="evidence-item" key={`${skill.name}-${index}`}>
                  <span className="evidence-requirement"><CheckCircle2 size={13} color="var(--success)" /> {skill.name}</span>
                  <span className="evidence-text">Resume evidence: “{skill.found_as}”{skill.section ? ` (section: ${skill.section})` : ''}</span>
                </div>
              ))}
            </div>
          )}

          <div className="card-title" style={{ fontSize: 13, margin: '16px 0 8px' }}>Evaluation warnings</div>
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
            <div className="card-title" style={{ fontSize: 13, marginBottom: 8 }}>Component summary</div>
            <div style={{ display: 'flex', gap: 8, flexWrap: 'wrap' }}>
              <ScorePill value={result.scores?.skill} />
              <ScorePill value={result.scores?.semantic} />
              <ScorePill value={result.scores?.experience} />
              <ScorePill value={result.scores?.education} />
            </div>
          </div>
          {result.is_mock && (
            <div className="warning-item" style={{ marginTop: 12 }}>
              <Info size={14} style={{ flexShrink: 0, marginTop: 2 }} />
              <span>This result was produced by the backend&apos;s placeholder matcher (is_mock = true); component scores beyond skills may be null.</span>
            </div>
          )}
        </div>
      </div>
    </main>
  );
}
