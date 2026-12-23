import { useEffect, useMemo } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import {
  BarChart,
  Bar,
  XAxis,
  YAxis,
  Tooltip,
  Legend,
  ResponsiveContainer,
  CartesianGrid
} from 'recharts';
import { X, TrendingUp, TrendingDown, Scale } from 'lucide-react';
import { useStore } from '../hooks/useStore.jsx';
import LoadingState from '../components/LoadingState.jsx';
import EmptyState from '../components/EmptyState.jsx';
import StatusBadge from '../components/StatusBadge.jsx';
import { ScorePill } from '../components/ScoreIndicator.jsx';
import {
  SCORE_COMPONENTS,
  COMPONENT_LABELS,
  hasScore,
  componentExtremes,
  displayScore,
  formatExperienceMonths
} from '../utils/scoreUtils';

const SERIES_COLORS = ['#4f46e5', '#2563eb', '#0ea5e9'];

function initials(name) {
  return String(name || '?')
    .split(' ')
    .map((part) => part[0])
    .filter(Boolean)
    .slice(0, 2)
    .join('')
    .toUpperCase();
}

function experienceRows(candidate) {
  return (candidate?.experience || []).map((role, index) => ({
    key: index,
    left: `${role.title || 'Role'} · ${role.company || 'Company not parsed'}`,
    right: [role.start_date, role.end_date].filter(Boolean).join(' – ') || 'Dates not parsed'
  }));
}

function educationRows(candidate) {
  return (candidate?.education || []).map((edu, index) => ({
    key: index,
    left: [edu.degree, edu.field_of_study].filter(Boolean).join(' in ') || 'Qualification',
    right: [edu.institution, edu.graduation_year].filter((v) => v !== null && v !== undefined).join(', ')
  }));
}

// Compares real stored records only: MatchResult scores/skills/status plus the
// Candidate v0.1 profile. Nothing is recomputed or re-ranked here.
export default function Comparison() {
  const navigate = useNavigate();
  const {
    jobs,
    jobsLoading,
    candidates,
    candidatesLoading,
    resultsCache,
    ensureResults,
    selectedJobId,
    compareIds,
    removeFromCompare,
    clearCompare
  } = useStore();

  const activeJobId = selectedJobId || jobs[0]?.job_id || null;

  useEffect(() => {
    if (activeJobId) ensureResults(activeJobId);
  }, [activeJobId, ensureResults]);

  const entry = resultsCache[activeJobId];
  const job = jobs.find((row) => row.job_id === activeJobId) || null;

  const comparisons = useMemo(
    () =>
      compareIds
        .map((candidateId) => {
          const result = (entry?.data || []).find((row) => row.candidate_id === candidateId);
          const candidate = candidates.find((row) => row.candidate_id === candidateId);
          return result && candidate ? { result, candidate } : null;
        })
        .filter(Boolean),
    [compareIds, entry, candidates]
  );

  const metricRows = useMemo(() => {
    const metrics = [
      { key: 'overall', label: 'Overall match', value: (item) => item.result.overall_score },
      ...SCORE_COMPONENTS.map((component) => ({
        key: component,
        label: COMPONENT_LABELS[component],
        value: (item) => item.result.scores?.[component]
      }))
    ];
    return metrics.map((metric) => {
      const values = comparisons.map((item) => ({ id: item.result.candidate_id, value: metric.value(item) }));
      const available = values.filter((v) => hasScore(v.value));
      const best = available.length
        ? available.reduce((max, current) => (Number(current.value) > Number(max.value) ? current : max))
        : null;
      return { ...metric, values, bestId: best?.id ?? null };
    });
  }, [comparisons]);

  const chartData = useMemo(
    () =>
      metricRows.map((metric) => {
        const point = { metric: metric.label };
        comparisons.forEach((item) => {
          const value = metric.value(item);
          point[item.candidate.contact?.name || item.result.candidate_id] = hasScore(value) ? Number(value) : null;
        });
        return point;
      }),
    [metricRows, comparisons]
  );

  const loading = jobsLoading || candidatesLoading || entry?.loading || (!entry && Boolean(activeJobId));

  if (loading) {
    return (
      <main className="page">
        <LoadingState variant="stats" count={3} />
        <LoadingState variant="table" rows={4} />
      </main>
    );
  }

  if (comparisons.length < 2) {
    return (
      <main className="page">
        <div className="card">
          <EmptyState
            icon="candidate"
            title="Select at least two candidates to compare"
            description="Choose up to three candidates on the Ranked Candidates screen, then return here for a side-by-side comparison of their stored match results."
            actions={[
              { label: 'Go to leaderboard', variant: 'primary', onClick: () => navigate('/candidates') },
              ...(comparisons.length === 1 ? [{ label: 'Clear selection', onClick: clearCompare }] : [])
            ]}
          />
        </div>
      </main>
    );
  }

  return (
    <main className="page">
      <div className="page-head">
        <div>
          <h1>Candidate comparison</h1>
          <p>
            Side-by-side comparison of stored match results for <strong>{job ? job.title : activeJobId}</strong>.
            Scores, ranks and statuses come from the backend; nothing is recomputed here.
          </p>
        </div>
        <div className="page-actions">
          <button type="button" className="btn btn-secondary" onClick={clearCompare}>
            Clear all
          </button>
          <Link className="btn btn-secondary" to="/candidates">Back to leaderboard</Link>
        </div>
      </div>

      <div className="card">
        <div className="card-header">
          <div>
            <div className="card-title">Score comparison</div>
            <div className="card-subtitle">Overall and stored component scores per candidate (N/A values are omitted)</div>
          </div>
          <Scale size={16} color="var(--accent)" />
        </div>
        <div className="chart-block" style={{ height: 280 }}>
          <ResponsiveContainer width="100%" height="100%">
            <BarChart data={chartData} margin={{ top: 8, right: 12, bottom: 4, left: -18 }}>
              <CartesianGrid strokeDasharray="3 3" stroke="#e9ecf4" vertical={false} />
              <XAxis dataKey="metric" tick={{ fill: '#7a8299', fontSize: 10 }} interval={0} />
              <YAxis domain={[0, 100]} tick={{ fill: '#7a8299', fontSize: 11 }} />
              <Tooltip cursor={{ fill: '#f2f4f9' }} />
              <Legend wrapperStyle={{ fontSize: 12 }} />
              {comparisons.map((item, index) => (
                <Bar
                  key={item.result.candidate_id}
                  dataKey={item.candidate.contact?.name || item.result.candidate_id}
                  fill={SERIES_COLORS[index % SERIES_COLORS.length]}
                  radius={[5, 5, 0, 0]}
                  maxBarSize={34}
                />
              ))}
            </BarChart>
          </ResponsiveContainer>
        </div>
      </div>

      <div className="compare-grid">
        {comparisons.map(({ result, candidate }) => {
          const name = candidate.contact?.name || `Candidate ${result.candidate_id}`;
          const entries = [
            { label: 'Overall match', value: result.overall_score },
            ...SCORE_COMPONENTS.map((component) => ({
              label: COMPONENT_LABELS[component],
              value: result.scores?.[component]
            }))
          ];
          const { strongest, weakest } = componentExtremes(entries);
          return (
            <div className="card" key={result.candidate_id}>
              <div className="compare-card-head">
                <div style={{ display: 'flex', gap: 12, alignItems: 'center' }}>
                  <div className="avatar" style={{ width: 42, height: 42 }}>{initials(name)}</div>
                  <div>
                    <strong style={{ display: 'block', fontSize: 14 }}>{name}</strong>
                    <span style={{ fontSize: 12, color: 'var(--text-muted)' }}>{candidate.contact?.email || 'Email not on record'}</span>
                  </div>
                </div>
                <button
                  type="button"
                  className="btn btn-ghost-danger btn-sm"
                  onClick={() => removeFromCompare(result.candidate_id)}
                  aria-label={`Remove ${name} from comparison`}
                >
                  <X size={13} /> Remove
                </button>
              </div>

              <div className="toolbar" style={{ marginBottom: 12 }}>
                <span className="chip accent">{result.rank ? `Rank #${result.rank}` : 'Unranked'}</span>
                <StatusBadge status={result.status} />
                <span className="chip">Overall {displayScore(result.overall_score)}</span>
                {result.is_mock && <span className="chip warning">mock matcher</span>}
              </div>

              {metricRows.map((metric) => {
                const value = metric.value({ result, candidate });
                const isBest = metric.bestId === result.candidate_id;
                return (
                  <div className="compare-metric-row" key={metric.key}>
                    <span className="metric-name">{metric.label}</span>
                    <span style={{ display: 'inline-flex', gap: 8, alignItems: 'center' }}>
                      <ScorePill value={value} />
                      {isBest && <span className="best-metric">Best</span>}
                    </span>
                  </div>
                );
              })}

              <div style={{ marginTop: 14 }}>
                <strong style={{ display: 'block', fontSize: 12.5, marginBottom: 6, color: 'var(--success)' }}>Matched skills</strong>
                <div className="skills-row">
                  {(result.matched_skills || []).length === 0
                    ? <span className="chip">None recorded</span>
                    : result.matched_skills.map((skill) => <span className="chip success" key={skill}>✓ {skill}</span>)}
                </div>
                <strong style={{ display: 'block', fontSize: 12.5, margin: '10px 0 6px', color: 'var(--danger)' }}>Missing skills</strong>
                <div className="skills-row">
                  {(result.missing_skills || []).length === 0
                    ? <span className="chip">None recorded</span>
                    : result.missing_skills.map((skill) => <span className="chip danger" key={skill}>✗ {skill}</span>)}
                </div>
              </div>

              <div style={{ marginTop: 14, display: 'flex', flexDirection: 'column', gap: 10 }}>
                <div className="strength-note">
                  <TrendingUp size={14} style={{ flexShrink: 0, marginTop: 2 }} />
                  <span>
                    Strongest stored area: <strong>{strongest ? `${strongest.label} (${displayScore(strongest.value)})` : 'unavailable — all component scores null'}</strong>.
                  </span>
                </div>
                <div className="weak-note">
                  <TrendingDown size={14} style={{ flexShrink: 0, marginTop: 2 }} />
                  <span>
                    Weakest stored area: <strong>{weakest ? `${weakest.label} (${displayScore(weakest.value)})` : 'unavailable — all component scores null'}</strong>.
                  </span>
                </div>
              </div>

              <div style={{ marginTop: 14 }}>
                <strong style={{ display: 'block', fontSize: 12.5, marginBottom: 6 }}>Experience & education</strong>
                <div className="compare-metric-row"><span className="metric-name">Total experience</span><span>{formatExperienceMonths(candidate.total_experience_months)}</span></div>
                <div className="compare-metric-row"><span className="metric-name">Location</span><span>{candidate.contact?.location || 'Not on record'}</span></div>
                {experienceRows(candidate).map((row) => (
                  <div className="compare-metric-row" key={`exp-${row.key}`}>
                    <span className="metric-name">{row.left}</span>
                    <span>{row.right}</span>
                  </div>
                ))}
                {educationRows(candidate).map((row) => (
                  <div className="compare-metric-row" key={`edu-${row.key}`}>
                    <span className="metric-name">{row.left}</span>
                    <span>{row.right}</span>
                  </div>
                ))}
                {(candidate.experience || []).length === 0 && (
                  <div className="compare-metric-row"><span className="metric-name">Experience entries</span><span>None parsed from the resume</span></div>
                )}
                {(candidate.education || []).length === 0 && (
                  <div className="compare-metric-row"><span className="metric-name">Education entries</span><span>None parsed from the resume</span></div>
                )}
              </div>

              <div style={{ marginTop: 12 }}>
                <Link className="btn btn-secondary btn-sm" to={`/candidate/${result.job_id}/${result.candidate_id}`}>
                  View full profile
                </Link>
              </div>
            </div>
          );
        })}
      </div>
    </main>
  );
}
