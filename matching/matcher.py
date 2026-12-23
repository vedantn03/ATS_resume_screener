"""Orchestration entry points for Member 3 ATS matching and ranking.

Public API:
- match(job: dict, candidates: list[dict], ...) -> list[dict]
- match_tfidf_baseline(job: dict, candidates: list[dict]) -> list[dict]
"""

from __future__ import annotations

from datetime import date
from typing import Any, Callable, Mapping, Sequence

from .fit import compute_education_fit, compute_experience_fit
from .privacy import sanitize_candidate
from .scoring import DEFAULT_WEIGHTS, combine_scores, rank_results, round_score, validate_weights
from .semantic import (
    DEFAULT_MIN_EVIDENCE_SIMILARITY_TFIDF,
    DEFAULT_MODEL_NAME,
    _validate_evidence_threshold,
    extract_candidate_chunks,
    extract_job_requirements,
    score_candidate_semantic,
)
from .skills import compute_skill_score
from .tfidf import chunk_similarity_matrix, score_documents


def _validate_job(job: Mapping[str, Any]) -> None:
    if not isinstance(job, Mapping):
        raise TypeError(f"job must be a mapping, got {type(job).__name__}")


def _build_job_document(job: Mapping[str, Any]) -> str:
    parts: list[str] = []
    title = job.get("title")
    if isinstance(title, str) and title.strip():
        parts.append(title.strip())
    for key in ("required_skills", "preferred_skills"):
        vals = job.get(key)
        if isinstance(vals, list):
            clean = [v.strip() for v in vals if isinstance(v, str) and v.strip()]
            if clean:
                parts.append(" ".join(clean))
    raw_text = job.get("raw_text")
    if isinstance(raw_text, str) and raw_text.strip():
        parts.append(raw_text.strip())
    return "\n".join(parts)


def _build_candidate_document(sanitized_candidate: Mapping[str, Any]) -> str:
    chunks = extract_candidate_chunks(sanitized_candidate)
    return "\n".join(c["text"] for c in chunks)


def match(
    job: Mapping[str, Any],
    candidates: Sequence[Mapping[str, Any]],
    *,
    weights: Mapping[str, float] | None = None,
    preferred_weight: float = 0.20,
    semantic_mode: str = "auto",
    model_name: str = DEFAULT_MODEL_NAME,
    local_files_only: bool = True,
    scan_sections: bool = False,
    reference_date: date | None = None,
    encoder: Callable[[Sequence[str]], Any] | None = None,
    min_evidence_similarity: float | None = None,
) -> list[dict[str, Any]]:
    """Return one Section 11 match result per candidate, sorted best-first."""
    _validate_job(job)
    validated_weights = validate_weights(weights)
    if not candidates:
        return []

    job_id = job.get("job_id")
    entries: list[dict[str, Any]] = []

    for candidate in candidates:
        sanitized = sanitize_candidate(candidate)
        candidate_id = sanitized.get("candidate_id")

        skill_res = compute_skill_score(
            job,
            sanitized,
            preferred_weight=preferred_weight,
            scan_sections=scan_sections,
        )
        semantic_res = score_candidate_semantic(
            job,
            sanitized,
            semantic_mode=semantic_mode,
            model_name=model_name,
            local_files_only=local_files_only,
            encoder=encoder,
            min_evidence_similarity=min_evidence_similarity,
        )
        exp_res = compute_experience_fit(
            job, sanitized, reference_date=reference_date
        )
        edu_res = compute_education_fit(job, sanitized)

        raw_components: dict[str, float | None] = {
            "skill": skill_res["score"],
            "semantic": semantic_res["score"],
            "experience": exp_res["score"],
            "education": edu_res["score"],
        }
        overall_raw, weights_used = combine_scores(raw_components, validated_weights)

        warnings: list[str] = []
        warnings.extend(semantic_res["warnings"])
        warnings.extend(exp_res["warnings"])

        entries.append(
            {
                "job_id": job_id,
                "candidate_id": candidate_id,
                "rank": 0,  # overwritten by rank_results
                "overall_score": round_score(overall_raw),
                "scores": {
                    "skill": round_score(raw_components["skill"]),
                    "semantic": round_score(raw_components["semantic"]),
                    "experience": round_score(raw_components["experience"]),
                    "education": round_score(raw_components["education"]),
                },
                "matched_skills": skill_res["matched_skills"],
                "missing_skills": skill_res["missing_skills"],
                "evidence": semantic_res["evidence"],
                "status": "new",
                "is_mock": False,
                "details": {
                    "method": "weighted_hybrid",
                    "semantic_backend": semantic_res["backend"],
                    "semantic_model": semantic_res["model_name"],
                    "min_evidence_similarity_used": semantic_res.get("min_evidence_similarity_used"),
                    "weights_configured": dict(validated_weights),
                    "weights_used": weights_used,
                    "preferred_matched_skills": skill_res["preferred_matched_skills"],
                    "preferred_missing_skills": skill_res["preferred_missing_skills"],
                    "skill_breakdown": {
                        "required_score": round_score(skill_res["required_score"]),
                        "preferred_score": round_score(skill_res["preferred_score"]),
                        "required_weight_used": skill_res["required_weight_used"],
                        "preferred_weight_used": skill_res["preferred_weight_used"],
                        "scan_sections": skill_res["scan_sections"],
                    },
                    "experience_months_used": exp_res["months_used"],
                    "experience_source": exp_res["source"],
                    "education_detail": {
                        "best_requirement": edu_res.get("best_requirement"),
                        "best_candidate_degree": edu_res.get("best_candidate_degree"),
                        "reason": edu_res.get("reason"),
                    },
                    "evidence_details": semantic_res["evidence_details"],
                    "warnings": warnings,
                },
                "_raw_scores": {
                    "overall": overall_raw,
                    "skill": raw_components["skill"],
                    "semantic": raw_components["semantic"],
                },
            }
        )

    return rank_results(entries)


def match_tfidf_baseline(
    job: Mapping[str, Any],
    candidates: Sequence[Mapping[str, Any]],
    *,
    min_evidence_similarity: float | None = None,
) -> list[dict[str, Any]]:
    """TF-IDF + cosine similarity baseline for comparison against hybrid `match()`."""
    _validate_job(job)
    thresh = _validate_evidence_threshold(
        min_evidence_similarity, DEFAULT_MIN_EVIDENCE_SIMILARITY_TFIDF
    )
    if not candidates:
        return []

    job_id = job.get("job_id")
    job_doc = _build_job_document(job)
    requirements = extract_job_requirements(job)

    sanitized_list = [sanitize_candidate(c) for c in candidates]
    candidate_docs = [_build_candidate_document(s) for s in sanitized_list]
    sims = score_documents(job_doc, candidate_docs)

    entries: list[dict[str, Any]] = []
    for sanitized, sim in zip(sanitized_list, sims):
        candidate_id = sanitized.get("candidate_id")
        chunks = extract_candidate_chunks(sanitized)
        tfidf_score = max(0.0, min(100.0, sim * 100.0))

        evidence: list[dict[str, str]] = []
        evidence_details: list[dict[str, Any]] = []
        if requirements and chunks:
            sim_matrix = chunk_similarity_matrix(requirements, [c["text"] for c in chunks])
            for r_idx, req in enumerate(requirements):
                row = sim_matrix[r_idx]
                best_idx = max(range(len(row)), key=lambda i: row[i])
                best_sim = row[best_idx]
                if best_sim > 0.0 and best_sim >= thresh:
                    evidence_details.append(
                        {
                            "requirement": req,
                            "resume_text": chunks[best_idx]["text"],
                            "similarity": round(best_sim, 4),
                            "source": chunks[best_idx]["source"],
                        }
                    )
            evidence_details.sort(key=lambda item: (-item["similarity"], item["requirement"]))
            evidence = [
                {"requirement": item["requirement"], "resume_text": item["resume_text"]}
                for item in evidence_details[:10]
            ]

        entries.append(
            {
                "job_id": job_id,
                "candidate_id": candidate_id,
                "rank": 0,
                "overall_score": round_score(tfidf_score),
                "scores": {
                    "skill": None,
                    "semantic": round_score(tfidf_score),
                    "experience": None,
                    "education": None,
                },
                "matched_skills": [],
                "missing_skills": [],
                "evidence": evidence,
                "status": "new",
                "is_mock": False,
                "details": {
                    "method": "tfidf_baseline",
                    "semantic_backend": "tfidf_baseline",
                    "semantic_model": None,
                    "min_evidence_similarity_used": thresh,
                    "weights_used": {"semantic": 1.0},
                    "evidence_details": evidence_details,
                    "warnings": [],
                },
                "_raw_scores": {
                    "overall": tfidf_score,
                    "skill": None,
                    "semantic": tfidf_score,
                },
            }
        )

    return rank_results(entries)


__all__ = ["match", "match_tfidf_baseline", "DEFAULT_WEIGHTS", "DEFAULT_MODEL_NAME"]
