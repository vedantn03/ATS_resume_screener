"""Tests for TF-IDF baseline, semantic matching, grounded evidence, and fallback honesty."""

from __future__ import annotations

import pytest

from matching import match, match_tfidf_baseline
from matching.semantic import _load_sbert_model, score_candidate_semantic
from matching.tfidf import build_tfidf_vectors, cosine_similarity, score_documents, tokenize


def test_tfidf_preserves_tech_tokens_and_avoids_zero_division() -> None:
    toks = tokenize("Built C++, C#, .NET, node.js, and CI/CD pipelines in Go and R.")
    for expected in ("c++", "c#", ".net", "node.js", "ci/cd", "go", "r"):
        assert expected in toks

    assert score_documents("", ["", "python"]) == [0.0, 0.0]
    assert score_documents("the and or", ["is are was"]) == [0.0]
    assert score_documents("python sql docker", ["python sql docker"])[0] == pytest.approx(1.0)
    assert cosine_similarity({}, {"python": 1.0}) == 0.0
    assert build_tfidf_vectors([]) == []


def test_semantic_auto_fallback_is_honest(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(
        "matching.semantic._load_sbert_model",
        lambda model_name, local_files_only=True: (None, "Simulated offline cache miss"),
    )
    job = {
        "job_id": "j1",
        "title": "Backend Engineer",
        "required_skills": ["Python", "SQL"],
        "min_experience_months": 0,
        "raw_text": "Build REST APIs in Python and SQL.",
    }
    cand = {
        "candidate_id": "c1",
        "skills": ["Python"],
        "sections": {"projects": "Built REST APIs in Python for analytics."},
    }

    res = match(job, [cand], semantic_mode="auto")[0]
    assert res["details"]["semantic_backend"] == "tfidf_fallback"
    assert res["scores"]["semantic"] is not None
    assert any("TF-IDF fallback" in w for w in res["details"]["warnings"])
    # Evidence must be real grounded substring from candidate text
    for item in res["evidence"]:
        assert item["resume_text"] in (
            "Built REST APIs in Python for analytics.",
            "Skills: Python",
        )


def test_semantic_sbert_mode_unavailable_sets_null_and_rescales(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(
        "matching.semantic._load_sbert_model",
        lambda model_name, local_files_only=True: (None, "Simulated missing package"),
    )
    job = {
        "job_id": "j1",
        "required_skills": ["Python", "SQL"],
        "min_experience_months": 0,
    }
    cand = {"candidate_id": "c1", "skills": ["Python"], "sections": {"summary": "Python dev"}}

    res = match(job, [cand], semantic_mode="sbert")[0]
    assert res["scores"]["semantic"] is None
    assert res["scores"]["skill"] == 50.0
    assert res["overall_score"] == 50.0
    assert res["details"]["semantic_backend"] == "unavailable"
    assert res["details"]["weights_used"] == {"skill": 1.0}
    assert len(res["details"]["warnings"]) >= 1


def test_semantic_not_applicable_when_job_has_no_text() -> None:
    res = score_candidate_semantic({}, {"sections": {"summary": "Python developer"}})
    assert res["score"] is None
    assert res["backend"] == "not_applicable"


def test_semantic_custom_encoder_and_invalid_mode() -> None:
    def _dummy_encoder(texts: list[str]) -> list[list[float]]:
        return [[1.0, 0.0] for _ in texts]

    job = {"job_id": "j1", "title": "Engineer", "required_skills": ["Python"]}
    cand = {"candidate_id": "c1", "sections": {"projects": "Built backend tools."}}
    res = match(job, [cand], encoder=_dummy_encoder)[0]
    assert res["scores"]["semantic"] == 100.0
    assert res["details"]["semantic_backend"] == "custom_encoder"

    with pytest.raises(ValueError):
        match(job, [cand], semantic_mode="invalid_mode")


def test_local_sbert_smoke_if_cached() -> None:
    model, err = _load_sbert_model("all-MiniLM-L6-v2", local_files_only=True)
    if model is None:
        pytest.skip(f"Local all-MiniLM-L6-v2 unavailable: {err}")

    job = {
        "job_id": "j_sbert",
        "title": "Backend Python Developer",
        "required_skills": ["Python", "REST API"],
        "min_experience_months": 0,
        "raw_text": "Develop HTTP web services and APIs using Python.",
    }
    strong = {
        "candidate_id": "c_strong",
        "skills": ["Python", "REST API"],
        "sections": {"projects": "Engineered FastAPI HTTP microservices and RESTful endpoints in Python."},
    }
    weak = {
        "candidate_id": "c_weak",
        "skills": ["Photoshop"],
        "sections": {"projects": "Designed wedding invitations and printed restaurant menus."},
    }
    results = match(job, [weak, strong], semantic_mode="sbert")
    assert results[0]["candidate_id"] == "c_strong"
    assert results[0]["details"]["semantic_backend"] == "sentence_transformers"
    assert results[0]["scores"]["semantic"] > results[1]["scores"]["semantic"]


def test_tfidf_baseline_ranks_relevant_candidate_first() -> None:
    job = {
        "job_id": "j_base",
        "title": "Python Backend Developer",
        "required_skills": ["Python", "PostgreSQL", "Docker"],
        "raw_text": "Build REST APIs with Python, PostgreSQL, and Docker containers.",
    }
    c_rel = {
        "candidate_id": "c_rel",
        "sections": {"projects": "Python REST APIs with PostgreSQL database inside Docker containers."},
    }
    c_irrel = {
        "candidate_id": "c_irrel",
        "sections": {"projects": "Managed floral store inventory and customer billing ledger."},
    }
    res = match_tfidf_baseline(job, [c_irrel, c_rel])
    assert [r["candidate_id"] for r in res] == ["c_rel", "c_irrel"]
    assert res[0]["overall_score"] > res[1]["overall_score"]
    assert res[0]["scores"]["skill"] is None
    assert res[0]["scores"]["experience"] is None
    assert res[0]["scores"]["education"] is None
    assert res[0]["is_mock"] is False
    assert res[0]["status"] == "new"


def test_evidence_similarity_threshold_filters_noise() -> None:
    job = {
        "job_id": "j_ev",
        "title": "Backend Developer",
        "required_skills": ["Python", "SQL", "Docker"],
        "raw_text": "Build backend REST APIs in Python and Docker.",
    }
    unrelated = {
        "candidate_id": "c_unrel",
        "skills": ["C", "Java"],
        "education": [{"degree": "B.Sc", "field": "Mathematics"}],
        "sections": {"summary": "Focused on discrete mathematics and desktop applications in Java."},
    }
    res_tfidf = match(job, [unrelated], semantic_mode="tfidf")[0]
    assert res_tfidf["details"]["min_evidence_similarity_used"] == pytest.approx(0.10)
    assert all(e["similarity"] >= 0.10 for e in res_tfidf["details"]["evidence_details"])

    # Custom high threshold drops all low-similarity evidence cleanly
    res_strict = match(job, [unrelated], semantic_mode="tfidf", min_evidence_similarity=0.95)[0]
    assert res_strict["evidence"] == []
    assert res_strict["details"]["evidence_details"] == []

    # Invalid threshold rejected
    with pytest.raises(ValueError):
        match(job, [unrelated], semantic_mode="tfidf", min_evidence_similarity=1.5)


def test_load_sbert_does_not_permanently_mutate_offline_env(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    import os
    from matching.semantic import clear_model_cache

    monkeypatch.delenv("HF_HUB_OFFLINE", raising=False)
    monkeypatch.delenv("TRANSFORMERS_OFFLINE", raising=False)
    clear_model_cache()
    _load_sbert_model("nonexistent-model-xyz", local_files_only=True)
    assert "HF_HUB_OFFLINE" not in os.environ
    assert "TRANSFORMERS_OFFLINE" not in os.environ
    clear_model_cache()
