"""Member 3: AI semantic matching, scoring, and ranking package."""

from .evaluation import (
    compare_methods,
    dual_rater_agreement,
    evaluate_dataset,
    ndcg_at_k,
    precision_at_k,
    spearman_correlation,
)
from .fit import compute_education_fit, compute_experience_fit, merge_month_intervals
from .matcher import match, match_tfidf_baseline
from .privacy import sanitize_candidate, sanitize_text
from .scoring import DEFAULT_WEIGHTS, combine_scores, validate_weights
from .semantic import DEFAULT_MODEL_NAME
from .skills import compute_skill_score, normalize_skill, skill_in_text

__all__ = [
    "match",
    "match_tfidf_baseline",
    "DEFAULT_WEIGHTS",
    "DEFAULT_MODEL_NAME",
    "sanitize_candidate",
    "sanitize_text",
    "normalize_skill",
    "skill_in_text",
    "compute_skill_score",
    "compute_experience_fit",
    "compute_education_fit",
    "merge_month_intervals",
    "combine_scores",
    "validate_weights",
    "precision_at_k",
    "ndcg_at_k",
    "spearman_correlation",
    "dual_rater_agreement",
    "evaluate_dataset",
    "compare_methods",
]
