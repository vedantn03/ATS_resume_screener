import { CheckCircle2, CircleSlash } from 'lucide-react';

// Renders backend MatchResult.evidence entries. Real shape
// (backend/app/schemas/match.py MatchEvidence):
//   { category: 'skill'|'semantic'|'experience'|'education',
//     claim: string, snippet: string, section: string | null }
// Nothing is fabricated: when a result carries no evidence records, that is
// stated explicitly.
export default function EvidenceList({ evidence }) {
  const entries = Array.isArray(evidence) ? evidence : [];
  if (entries.length === 0) {
    return (
      <div className="evidence-item unavailable">
        <span className="evidence-text none">
          The backend returned no evidence records for this match — evidence is unavailable.
        </span>
      </div>
    );
  }
  return (
    <div className="skills-grid">
      {entries.map((entry, index) => {
        const available = Boolean(entry?.snippet);
        return (
          <div key={`${entry?.category}-${index}`} className={`evidence-item${available ? '' : ' unavailable'}`}>
            <span className="evidence-requirement">
              {available ? <CheckCircle2 size={14} color="var(--success)" /> : <CircleSlash size={14} color="var(--text-muted)" />}
              {entry?.category ? `${entry.category[0].toUpperCase()}${entry.category.slice(1)} evidence` : 'Evidence'}
            </span>
            {available ? (
              <>
                <span className="evidence-text">Claim: {entry.claim}</span>
                <span className="evidence-text">Resume snippet: “{entry.snippet}”{entry.section ? ` (section: ${entry.section})` : ''}</span>
              </>
            ) : (
              <span className="evidence-text none">Evidence unavailable — no snippet was supplied by the backend.</span>
            )}
          </div>
        );
      })}
    </div>
  );
}
