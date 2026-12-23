// Score display helpers.
// Rules: supplied scores are never changed; null/undefined scores are shown
// as "N/A" and excluded from averages — they are never treated as zero.

export const SCORE_COMPONENTS = ['skill', 'semantic', 'experience', 'education'];

export const COMPONENT_LABELS = {
  skill: 'Skill match',
  semantic: 'Semantic similarity',
  experience: 'Experience fit',
  education: 'Education fit'
};

export function hasScore(value) {
  return value !== null && value !== undefined && Number.isFinite(Number(value));
}

export function displayScore(value) {
  return hasScore(value) ? String(Math.round(Number(value))) : 'N/A';
}

export function displayPercent(value) {
  return hasScore(value) ? `${Math.round(Number(value))}%` : 'N/A';
}

// Visual tone for score indicators. null gets its own muted tone.
export function scoreTone(value) {
  if (!hasScore(value)) return 'muted';
  const v = Number(value);
  if (v >= 75) return 'excellent';
  if (v >= 60) return 'good';
  if (v >= 40) return 'fair';
  return 'weak';
}

// Null-safe average: ignores unavailable scores; returns null when none exist.
export function averageOf(values) {
  const usable = values.filter(hasScore).map(Number);
  if (usable.length === 0) return null;
  return Math.round(usable.reduce((sum, v) => sum + v, 0) / usable.length);
}

export function countWithValue(values) {
  return values.filter(hasScore).length;
}

// Buckets used by the score distribution chart.
export const SCORE_BUCKETS = [
  { key: '0-39', label: '0 – 39 (Low)', min: 0, max: 39 },
  { key: '40-59', label: '40 – 59 (Below bar)', min: 40, max: 59 },
  { key: '60-79', label: '60 – 79 (Promising)', min: 60, max: 79 },
  { key: '80-100', label: '80 – 100 (Strong)', min: 80, max: 100 }
];

export function bucketScores(results) {
  return SCORE_BUCKETS.map((bucket) => ({
    bucket: bucket.label,
    candidates: results.filter((result) => {
      const score = result.overall_score;
      return hasScore(score) && Number(score) >= bucket.min && Number(score) <= bucket.max;
    }).length
  }));
}

// Evaluation warnings shown on the candidate details page.
// Warnings come from the supplied record; null component scores and evidence
// gaps are surfaced as explicit notes, never silently ignored.
export function deriveWarnings(result) {
  const warnings = Array.isArray(result?.warnings) ? [...result.warnings] : [];
  if (result?.scores) {
    for (const component of SCORE_COMPONENTS) {
      if (!hasScore(result.scores[component])) {
        warnings.push(`${COMPONENT_LABELS[component]} score is unavailable for this candidate.`);
      }
    }
  }
  const missingEvidence = (result?.evidence || []).filter((entry) => !entry.resume_text);
  if (missingEvidence.length > 0) {
    warnings.push(
      `Evidence unavailable for ${missingEvidence.length} requirement${missingEvidence.length > 1 ? 's' : ''}: ${missingEvidence
        .map((entry) => entry.requirement)
        .join(', ')}.`
    );
  }
  return Array.from(new Set(warnings));
}

// Comparison helpers: identify strongest/weakest areas from supplied data only.
export function componentExtremes(entries) {
  // entries: [{ label, value }] with unavailable values excluded.
  const usable = entries.filter((entry) => hasScore(entry.value));
  if (usable.length === 0) return { strongest: null, weakest: null };
  const sorted = [...usable].sort((a, b) => Number(b.value) - Number(a.value));
  return { strongest: sorted[0], weakest: sorted[sorted.length - 1] };
}
