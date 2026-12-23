import { CheckCircle2, CircleSlash } from 'lucide-react';

// Renders only the evidence supplied with the result record.
// Entries without resume_text are shown explicitly as unavailable.
export default function EvidenceList({ evidence }) {
  const entries = Array.isArray(evidence) ? evidence : [];
  if (entries.length === 0) {
    return (
      <div className="evidence-item unavailable">
        <span className="evidence-text none">No evidence records were supplied for this candidate.</span>
      </div>
    );
  }
  return (
    <div className="skills-grid">
      {entries.map((entry, index) => {
        const available = Boolean(entry.resume_text);
        return (
          <div key={`${entry.requirement}-${index}`} className={`evidence-item${available ? '' : ' unavailable'}`}>
            <span className="evidence-requirement">
              {available ? <CheckCircle2 size={14} color="var(--success)" /> : <CircleSlash size={14} color="var(--text-muted)" />}
              Requirement: {entry.requirement}
            </span>
            {available ? (
              <span className="evidence-text">Resume evidence: “{entry.resume_text}”</span>
            ) : (
              <span className="evidence-text none">Evidence unavailable — no matching resume excerpt was supplied.</span>
            )}
          </div>
        );
      })}
    </div>
  );
}
