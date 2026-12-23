"""Ranking evaluation metrics and method comparison helpers.

No human-rater scores or benchmark metrics are hardcoded or fabricated here;
callers must supply genuine relevance judgments to compute metrics.
"""

from __future__ import annotations

import math
from typing import Any, Callable, Mapping, Sequence


def _validate_k(k: int) -> None:
    if isinstance(k, bool) or not isinstance(k, int) or k <= 0:
        raise ValueError(f"k must be a positive integer, got {k!r}")


def _normalize_ranked_ids(ranked_ids: Sequence[str]) -> list[str]:
    norm = [str(cid) for cid in ranked_ids]
    if len(set(norm)) != len(norm):
        raise ValueError("ranked_ids must not contain duplicate candidate IDs.")
    return norm


def precision_at_k(
    ranked_ids: Sequence[str],
    relevant_ids: Sequence[str] | set[str] | frozenset[str],
    k: int,
) -> float:
    """Compute Precision@k for a ranked list of unique candidate IDs."""
    _validate_k(k)
    norm_ranked = _normalize_ranked_ids(ranked_ids)
    if not norm_ranked:
        return 0.0
    relevant = {str(cid) for cid in relevant_ids}
    top_k = norm_ranked[:k]
    hits = sum(1 for cid in top_k if cid in relevant)
    return hits / float(k)


def ndcg_at_k(
    ranked_ids: Sequence[str],
    relevance_scores: Mapping[str, float],
    k: int,
) -> float:
    """Compute Normalized Discounted Cumulative Gain (NDCG@k)."""
    _validate_k(k)
    norm_ranked = _normalize_ranked_ids(ranked_ids)
    norm_rels: dict[str, float] = {}
    for cid, rel in relevance_scores.items():
        if isinstance(rel, bool) or not isinstance(rel, (int, float)):
            raise ValueError(f"Relevance score for {cid!r} must be numeric, got {rel!r}")
        frel = float(rel)
        if not math.isfinite(frel) or frel < 0.0:
            raise ValueError(
                f"Relevance score for {cid!r} must be finite and >= 0, got {rel!r}"
            )
        norm_rels[str(cid)] = frel
    if not norm_ranked or not norm_rels:
        return 0.0

    dcg = 0.0
    for idx, cid in enumerate(norm_ranked[:k]):
        rel = norm_rels.get(cid, 0.0)
        if rel > 0.0:
            dcg += (2.0**rel - 1.0) / math.log2(idx + 2.0)

    ideal_rels = sorted((v for v in norm_rels.values() if v > 0.0), reverse=True)[:k]
    idcg = sum((2.0**rel - 1.0) / math.log2(idx + 2.0) for idx, rel in enumerate(ideal_rels))
    if idcg == 0.0:
        return 0.0
    return dcg / idcg


def average_ranks(values: Sequence[float]) -> list[float]:
    """Assign 1-based average ranks with proper tie handling."""
    n = len(values)
    indexed = sorted(enumerate(values), key=lambda pair: pair[1])
    ranks = [0.0] * n
    i = 0
    while i < n:
        j = i
        while j + 1 < n and indexed[j + 1][1] == indexed[i][1]:
            j += 1
        avg_rank = (i + j) / 2.0 + 1.0
        for pos in range(i, j + 1):
            ranks[indexed[pos][0]] = avg_rank
        i = j + 1
    return ranks


def spearman_correlation(x: Sequence[float], y: Sequence[float]) -> float | None:
    """Compute Spearman rank correlation with average-rank tie handling.

    Returns `None` when fewer than 2 items are provided or either input is constant.
    """
    if len(x) != len(y):
        raise ValueError(f"Inputs must have equal length, got {len(x)} and {len(y)}.")
    if len(x) < 2:
        return None

    rx = average_ranks(x)
    ry = average_ranks(y)
    mean_x = sum(rx) / len(rx)
    mean_y = sum(ry) / len(ry)

    num = sum((a - mean_x) * (b - mean_y) for a, b in zip(rx, ry))
    den_x = sum((a - mean_x) ** 2 for a in rx)
    den_y = sum((b - mean_y) ** 2 for b in ry)
    if den_x == 0.0 or den_y == 0.0:
        return None
    return num / math.sqrt(den_x * den_y)


def dual_rater_agreement(
    rater_a: Mapping[str, float],
    rater_b: Mapping[str, float],
) -> dict[str, Any]:
    """Compute agreement metrics between two human raters over shared candidates."""
    shared_ids = sorted(set(rater_a.keys()) & set(rater_b.keys()))
    if not shared_ids:
        return {
            "n_shared": 0,
            "spearman": None,
            "exact_agreement": None,
            "mae": None,
        }
    vals_a = [float(rater_a[cid]) for cid in shared_ids]
    vals_b = [float(rater_b[cid]) for cid in shared_ids]
    exact = sum(1 for a, b in zip(vals_a, vals_b) if a == b) / len(shared_ids)
    mae = sum(abs(a - b) for a, b in zip(vals_a, vals_b)) / len(shared_ids)
    return {
        "n_shared": len(shared_ids),
        "spearman": spearman_correlation(vals_a, vals_b),
        "exact_agreement": round(exact, 4),
        "mae": round(mae, 4),
    }


def _mean_or_none(values: Sequence[float | None]) -> float | None:
    present = [v for v in values if v is not None]
    if not present:
        return None
    return sum(present) / len(present)


def evaluate_dataset(
    method_fn: Callable[[Mapping[str, Any], Sequence[Mapping[str, Any]]], list[dict[str, Any]]],
    dataset: Sequence[Mapping[str, Any]],
    *,
    k: int = 3,
    relevance_threshold: float = 1.0,
) -> dict[str, Any]:
    """Evaluate a matching function over a labeled dataset of job-candidate groups.

    Each item in `dataset` expects:
    - `job`: job dict
    - `candidates`: list of candidate dicts
    - `relevance_scores`: mapping candidate_id -> non-negative numeric relevance
      (or derived as mean of `rater_a` and `rater_b` if supplied)
    - optional `relevant_ids`: explicit set/list of relevant candidate IDs
    - optional `rater_a`, `rater_b`: per-rater mappings for inter-rater agreement
    """
    _validate_k(k)
    per_job: list[dict[str, Any]] = []
    for item in dataset:
        job = item["job"]
        candidates = item["candidates"]
        rater_a = item.get("rater_a")
        rater_b = item.get("rater_b")

        rel_scores = item.get("relevance_scores")
        if rel_scores is None and rater_a is not None and rater_b is not None:
            shared = sorted(set(rater_a.keys()) | set(rater_b.keys()))
            rel_scores = {}
            for cid in shared:
                vals = []
                if cid in rater_a:
                    vals.append(float(rater_a[cid]))
                if cid in rater_b:
                    vals.append(float(rater_b[cid]))
                rel_scores[cid] = sum(vals) / len(vals)
        elif rel_scores is None:
            raise ValueError(
                "Each dataset item must supply 'relevance_scores' or both 'rater_a' and 'rater_b'."
            )

        relevant_ids = item.get("relevant_ids")
        if relevant_ids is None:
            relevant_ids = {
                cid for cid, score in rel_scores.items() if float(score) >= relevance_threshold
            }

        results = method_fn(job, candidates)
        ranked_ids = [str(r["candidate_id"]) for r in results]
        model_scores_by_id = {
            str(r["candidate_id"]): float(r["overall_score"])
            for r in results
            if r.get("overall_score") is not None
        }

        common_ids = [cid for cid in rel_scores if cid in model_scores_by_id]
        model_vec = [model_scores_by_id[cid] for cid in common_ids]
        human_vec = [float(rel_scores[cid]) for cid in common_ids]

        row: dict[str, Any] = {
            "job_id": job.get("job_id"),
            "precision_at_k": precision_at_k(ranked_ids, relevant_ids, k),
            "ndcg_at_k": ndcg_at_k(ranked_ids, rel_scores, k),
            "spearman": spearman_correlation(model_vec, human_vec),
        }
        if rater_a is not None and rater_b is not None:
            row["inter_rater"] = dual_rater_agreement(rater_a, rater_b)
        per_job.append(row)

    return {
        "k": k,
        "num_jobs": len(per_job),
        "macro_precision_at_k": _mean_or_none([r["precision_at_k"] for r in per_job]),
        "macro_ndcg_at_k": _mean_or_none([r["ndcg_at_k"] for r in per_job]),
        "macro_spearman": _mean_or_none([r["spearman"] for r in per_job]),
        "macro_inter_rater_spearman": _mean_or_none(
            [r["inter_rater"]["spearman"] for r in per_job if "inter_rater" in r]
        ),
        "per_job": per_job,
    }


def compare_methods(
    methods: Mapping[str, Callable[[Mapping[str, Any], Sequence[Mapping[str, Any]]], list[dict[str, Any]]]],
    dataset: Sequence[Mapping[str, Any]],
    *,
    k: int = 3,
    relevance_threshold: float = 1.0,
) -> dict[str, dict[str, Any]]:
    """Run multiple named matching methods on the same dataset for comparison."""
    return {
        name: evaluate_dataset(fn, dataset, k=k, relevance_threshold=relevance_threshold)
        for name, fn in methods.items()
    }
