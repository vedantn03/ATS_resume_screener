import { displayScore, scoreTone, hasScore, SCORE_COMPONENTS, COMPONENT_LABELS } from '../utils/scoreUtils';

// Compact pill used inside tables and comparison rows.
export function ScorePill({ value }) {
  return <span className={`score-pill tone-${scoreTone(value)}`}>{displayScore(value)}</span>;
}

// Large overall-score ring used on the candidate details page.
export function ScoreRing({ value, caption = 'Overall match' }) {
  const radius = 48;
  const circumference = 2 * Math.PI * radius;
  const available = hasScore(value);
  const pct = available ? Math.max(0, Math.min(100, Number(value))) : 0;
  const tone = scoreTone(value);
  const colors = {
    excellent: 'var(--success)',
    good: 'var(--blue)',
    fair: '#e3a008',
    weak: 'var(--danger)',
    muted: 'var(--border-strong)'
  };
  return (
    <div className="score-ring">
      <svg width="120" height="120" viewBox="0 0 120 120">
        <circle cx="60" cy="60" r={radius} fill="none" stroke="var(--surface-muted)" strokeWidth="10" />
        <circle
          cx="60"
          cy="60"
          r={radius}
          fill="none"
          stroke={colors[tone]}
          strokeWidth="10"
          strokeLinecap="round"
          strokeDasharray={available ? `${(pct / 100) * circumference} ${circumference}` : `6 ${circumference}`}
        />
      </svg>
      <div className="score-ring-value">
        <strong>{available ? `${Math.round(Number(value))}%` : 'N/A'}</strong>
        <span>{caption}</span>
      </div>
    </div>
  );
}

// Progress bars for each supplied component score. Unavailable scores render
// an explicit "Unavailable" row — they are never drawn as zero.
export function ScoreBars({ scores }) {
  return (
    <div className="score-bar-row">
      {SCORE_COMPONENTS.map((component) => {
        const value = scores?.[component];
        const tone = scoreTone(value);
        return (
          <div key={component} className="score-bar-item">
            <label>
              <span>{COMPONENT_LABELS[component]}</span>
              <span className={`score-pill tone-${tone}`}>{displayScore(value)}</span>
            </label>
            <div className="score-track">
              <div
                className={`score-fill tone-${tone}`}
                style={{ width: hasScore(value) ? `${Math.max(2, Math.min(100, Number(value)))}%` : undefined }}
              />
            </div>
          </div>
        );
      })}
    </div>
  );
}

// Default export kept for table-style imports: the compact score pill.
export default ScorePill;
