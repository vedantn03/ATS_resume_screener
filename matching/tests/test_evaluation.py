"""Hand-verified tests for ranking evaluation metrics and comparison helpers."""

from __future__ import annotations

import math

import pytest

from matching import (
    compare_methods,
    dual_rater_agreement,
    evaluate_dataset,
    match,
    match_tfidf_baseline,
    ndcg_at_k,
    precision_at_k,
    spearman_correlation,
)
from matching.evaluation import average_ranks


def test_precision_at_k() -> None:
    ranked = ["a", "b", "c", "d"]
    relevant = {"a", "c"}
    assert precision_at_k(ranked, relevant, 1) == pytest.approx(1.0)
    assert precision_at_k(ranked, relevant, 2) == pytest.approx(0.5)
    assert precision_at_k(ranked, relevant, 4) == pytest.approx(0.5)
    assert precision_at_k([], relevant, 3) == 0.0
    with pytest.raises(ValueError):
        precision_at_k(ranked, relevant, 0)


def test_ndcg_at_k_hand_verified() -> None:
    # Ideal: [3, 2, 1] -> (7/log2(2)) + (3/log2(3)) + (1/log2(4))
    rels = {"c1": 3, "c2": 2, "c3": 1, "c4": 0}
    ideal_dcg = 7.0 / math.log2(2) + 3.0 / math.log2(3) + 1.0 / math.log2(4)
    assert ndcg_at_k(["c1", "c2", "c3"], rels, 3) == pytest.approx(1.0)

    actual_dcg = 3.0 / math.log2(2) + 0.0 + 7.0 / math.log2(4)
    assert ndcg_at_k(["c2", "c4", "c1"], rels, 3) == pytest.approx(actual_dcg / ideal_dcg)

    assert ndcg_at_k(["c1", "c2"], {"c1": 0, "c2": 0}, 2) == 0.0
    with pytest.raises(ValueError):
        ndcg_at_k(["c1"], {"c1": -1}, 1)


def test_spearman_correlation_and_ties() -> None:
    assert average_ranks([10, 20, 20, 30]) == [1.0, 2.5, 2.5, 4.0]
    assert spearman_correlation([1, 2, 3, 4], [10, 20, 30, 40]) == pytest.approx(1.0)
    assert spearman_correlation([1, 2, 3, 4], [40, 30, 20, 10]) == pytest.approx(-1.0)
    assert spearman_correlation([1], [1]) is None
    assert spearman_correlation([5, 5, 5], [1, 2, 3]) is None
    # Tied pair check: rx=[1.5, 1.5, 3.0], ry=[1.0, 2.0, 3.0]
    # mean=2.0; num=(-0.5)(-1)+(-0.5)(0)+(1)(1)=1.5; den=sqrt(1.5*2.0)=sqrt(3)
    assert spearman_correlation([10, 10, 30], [1, 2, 3]) == pytest.approx(1.5 / math.sqrt(3.0))
    with pytest.raises(ValueError):
        spearman_correlation([1, 2], [1])


def test_dual_rater_agreement_and_compare_methods() -> None:
    agr = dual_rater_agreement({"a": 3, "b": 2, "c": 1}, {"a": 3, "b": 1, "c": 1})
    assert agr["n_shared"] == 3
    assert agr["exact_agreement"] == pytest.approx(2.0 / 3.0, abs=1e-4)
    assert agr["mae"] == pytest.approx(1.0 / 3.0, abs=1e-4)
    assert agr["spearman"] == pytest.approx(0.8660254, abs=1e-4)

    dataset = [
        {
            "job": {
                "job_id": "j1",
                "title": "Python Developer",
                "required_skills": ["Python", "SQL"],
                "min_experience_months": 0,
            },
            "candidates": [
                {"candidate_id": "c1", "skills": ["Python", "SQL"], "sections": {"projects": "Python SQL backend"}},
                {"candidate_id": "c2", "skills": ["Python"], "sections": {"projects": "Python scripts"}},
                {"candidate_id": "c3", "skills": ["CSS"], "sections": {"projects": "CSS design"}},
            ],
            "rater_a": {"c1": 3, "c2": 2, "c3": 0},
            "rater_b": {"c1": 3, "c2": 1, "c3": 0},
        }
    ]
    ev = evaluate_dataset(lambda j, cs: match(j, cs, semantic_mode="tfidf"), dataset, k=2)
    assert ev["num_jobs"] == 1
    assert ev["macro_precision_at_k"] == pytest.approx(1.0)
    assert ev["macro_inter_rater_spearman"] == pytest.approx(1.0)

    comp = compare_methods(
        {
            "hybrid_tfidf": lambda j, cs: match(j, cs, semantic_mode="tfidf"),
            "tfidf_baseline": match_tfidf_baseline,
        },
        dataset,
        k=2,
    )
    assert set(comp.keys()) == {"hybrid_tfidf", "tfidf_baseline"}
    assert comp["hybrid_tfidf"]["macro_ndcg_at_k"] == pytest.approx(1.0)


def test_evaluation_rejects_duplicate_ids_and_non_finite_relevance() -> None:
    with pytest.raises(ValueError):
        precision_at_k(["c1", "c1", "c2"], {"c1"}, 3)
    with pytest.raises(ValueError):
        ndcg_at_k(["c1", "c1", "c2"], {"c1": 3, "c2": 0}, 3)
    with pytest.raises(ValueError):
        ndcg_at_k(["c1"], {"c1": float("nan")}, 1)
    with pytest.raises(ValueError):
        ndcg_at_k(["c1"], {"c1": float("inf")}, 1)
    with pytest.raises(ValueError):
        precision_at_k([], {"c1"}, 0)
    with pytest.raises(ValueError):
        ndcg_at_k([], {}, 0)
    for bad_k in (0, -1, True):
        with pytest.raises(ValueError):
            evaluate_dataset(lambda j, cs: [], [], k=bad_k)
        with pytest.raises(ValueError):
            compare_methods({"m": lambda j, cs: []}, [], k=bad_k)
