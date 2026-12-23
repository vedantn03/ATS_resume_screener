"""Configurable score weighting, null exclusion/rescaling, and deterministic ranking."""

from __future__ import annotations

import math
from typing import Any, Mapping

SCORE_COMPONENTS: tuple[str, ...] = ("skill", "semantic", "experience", "education")

DEFAULT_WEIGHTS: dict[str, float] = {
    "skill": 0.40,
    "semantic": 0.30,
    "experience": 0.20,
    "education": 0.10,
}


def validate_weights(weights: Mapping[str, float] | None) -> dict[str, float]:
    """Validate and normalize component weights (missing keys default to 0.0)."""
    if weights is None:
        return dict(DEFAULT_WEIGHTS)
    if not isinstance(weights, Mapping):
        raise TypeError(f"weights must be a mapping, got {type(weights).__name__}")

    unknown = set(weights.keys()) - set(SCORE_COMPONENTS)
    if unknown:
        raise ValueError(f"Unknown weight component(s): {sorted(unknown)}")

    validated: dict[str, float] = {}
    for comp in SCORE_COMPONENTS:
        raw = weights.get(comp, 0.0)
        if isinstance(raw, bool) or not isinstance(raw, (int, float)):
            raise ValueError(f"Weight for '{comp}' must be numeric, got {raw!r}")
        val = float(raw)
        if not math.isfinite(val) or val < 0.0:
            raise ValueError(f"Weight for '{comp}' must be finite and >= 0, got {val!r}")
        validated[comp] = val

    if sum(validated.values()) <= 0.0:
        raise ValueError("Sum of configured weights must be positive.")
    return validated


def combine_scores(
    component_scores: Mapping[str, float | None],
    weights: Mapping[str, float] | None = None,
) -> tuple[float | None, dict[str, float]]:
    """Combine non-null component scores by rescaling active weights to sum to 1.0.

    Returns `(overall_raw_score_or_none, weights_used_dict)`.
    """
    validated_weights = validate_weights(weights)

    active: dict[str, float] = {}
    for comp in SCORE_COMPONENTS:
        val = component_scores.get(comp)
        if val is None:
            continue
        if isinstance(val, bool) or not isinstance(val, (int, float)):
            raise ValueError(f"Score for '{comp}' must be numeric or None, got {val!r}")
        fval = float(val)
        if not math.isfinite(fval):
            raise ValueError(f"Score for '{comp}' must be finite, got {fval!r}")
        if validated_weights[comp] > 0.0:
            active[comp] = validated_weights[comp]

    if not active:
        return None, {}

    active_sum = sum(active.values())
    rescaled = {comp: w / active_sum for comp, w in active.items()}
    overall = sum(
        rescaled[comp] * max(0.0, min(100.0, float(component_scores[comp])))  # type: ignore[arg-type]
        for comp in rescaled
    )
    overall = max(0.0, min(100.0, overall))
    weights_used = {comp: round(w, 6) for comp, w in rescaled.items()}
    return overall, weights_used


def round_score(value: float | None) -> float | None:
    """Round non-null score consistently to 2 decimals clamped within [0, 100]."""
    if value is None:
        return None
    clamped = max(0.0, min(100.0, float(value)))
    return round(clamped, 2)


def rank_results(entries: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Deterministically sort match results best-first and assign 1-based ranks.

    Uses unrounded `_raw_scores` when present so ties break precisely before
    rounding, with final deterministic tie-breaker on `candidate_id` ascending.
    """

    def _sort_key(item: dict[str, Any]) -> tuple[int, float, float, float, str]:
        raw = item.get("_raw_scores", {})
        overall = raw.get("overall", item.get("overall_score"))
        skill = raw.get("skill", item.get("scores", {}).get("skill"))
        semantic = raw.get("semantic", item.get("scores", {}).get("semantic"))
        has_overall = 1 if overall is not None else 0
        overall_val = float(overall) if overall is not None else -1.0
        skill_val = float(skill) if skill is not None else -1.0
        semantic_val = float(semantic) if semantic is not None else -1.0
        return (
            -has_overall,
            -overall_val,
            -skill_val,
            -semantic_val,
            str(item.get("candidate_id") or ""),
        )

    ordered = sorted(entries, key=_sort_key)
    results: list[dict[str, Any]] = []
    for rank, item in enumerate(ordered, start=1):
        clean = {k: v for k, v in item.items() if k != "_raw_scores"}
        clean["rank"] = rank
        results.append(clean)
    return results
