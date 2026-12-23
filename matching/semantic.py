"""Semantic matching via Sentence-BERT (all-MiniLM-L6-v2) with honest fallback.

- Lazily loads `all-MiniLM-L6-v2` from local cache (`local_files_only=True` by
  default) so offline runs never hang downloading weights.
- Sets `USE_TF=0` / `TRANSFORMERS_NO_TF=1` via `setdefault` before importing
  `sentence_transformers` to avoid initializing unused TensorFlow/Keras backends.
- Never disguises TF-IDF fallback as Sentence-BERT: `semantic_backend` explicitly
  reports `sentence_transformers`, `tfidf`, `tfidf_fallback`, `unavailable`, or
  `not_applicable`, with explanatory warnings.
- Every evidence item is a real, grounded substring from the sanitized candidate.
"""

from __future__ import annotations

import os
import re
import threading
from typing import Any, Callable, Mapping, Sequence

from .skills import normalize_skill
from .tfidf import chunk_similarity_matrix

DEFAULT_MODEL_NAME = "all-MiniLM-L6-v2"
DEFAULT_MIN_EVIDENCE_SIMILARITY_SBERT = 0.30
DEFAULT_MIN_EVIDENCE_SIMILARITY_TFIDF = 0.10
MAX_RAW_TEXT_CLAUSES = 20
MAX_EVIDENCE_ITEMS = 10

_UNSET = object()
_MODEL_LOCK = threading.Lock()
_MODEL_CACHE: dict[tuple[str, bool], tuple[Any | None, str | None]] = {}

_BULLET_PREFIX_RE = re.compile(r"^\s*(?:[-*•●▪◦]+|\d+[.)])\s+")
_SENTENCE_SPLIT_RE = re.compile(r"(?<=[.!?])\s+|\s*;\s*")


def _load_sbert_model(
    model_name: str = DEFAULT_MODEL_NAME,
    *,
    local_files_only: bool = True,
) -> tuple[Any | None, str | None]:
    """Lazily load and cache a SentenceTransformer model without stalling offline."""
    cache_key = (model_name, bool(local_files_only))
    with _MODEL_LOCK:
        if cache_key in _MODEL_CACHE:
            return _MODEL_CACHE[cache_key]

        # Sentence-Transformers runs on PyTorch; avoid importing unused TF/Keras.
        os.environ.setdefault("USE_TF", "0")
        os.environ.setdefault("TRANSFORMERS_NO_TF", "1")

        saved_env: dict[str, Any] = {}
        if local_files_only:
            for env_key in ("HF_HUB_OFFLINE", "TRANSFORMERS_OFFLINE"):
                saved_env[env_key] = os.environ.get(env_key, _UNSET)
                os.environ[env_key] = "1"

        try:
            try:
                from sentence_transformers import SentenceTransformer  # type: ignore[import-not-found]
            except Exception as exc:
                err = f"sentence-transformers unavailable: {type(exc).__name__}: {exc}"
                _MODEL_CACHE[cache_key] = (None, err)
                return None, err

            try:
                model = SentenceTransformer(
                    model_name,
                    local_files_only=local_files_only,
                )
            except Exception as exc:
                err = f"Failed to load model '{model_name}' (local_files_only={local_files_only}): {type(exc).__name__}: {exc}"
                _MODEL_CACHE[cache_key] = (None, err)
                return None, err
        finally:
            for env_key, prev in saved_env.items():
                if prev is _UNSET:
                    os.environ.pop(env_key, None)
                else:
                    os.environ[env_key] = prev

        _MODEL_CACHE[cache_key] = (model, None)
        return model, None


def clear_model_cache() -> None:
    """Clear the cached Sentence-BERT model entries (useful in tests)."""
    with _MODEL_LOCK:
        _MODEL_CACHE.clear()


def _split_into_chunks(text: str) -> list[str]:
    if not isinstance(text, str) or not text.strip():
        return []
    chunks: list[str] = []
    for raw_line in text.replace("\r\n", "\n").replace("\r", "\n").split("\n"):
        line = _BULLET_PREFIX_RE.sub("", raw_line).strip()
        if not line:
            continue
        for piece in _SENTENCE_SPLIT_RE.split(line):
            cleaned = piece.strip()
            if len(cleaned) >= 3:
                chunks.append(cleaned)
    return chunks


def extract_candidate_chunks(sanitized_candidate: Mapping[str, Any]) -> list[dict[str, str]]:
    """Extract deduplicated, non-PII text chunks from a sanitized candidate."""
    chunks: list[dict[str, str]] = []
    seen: set[str] = set()

    def _add(text: str, source: str) -> None:
        cleaned = text.strip()
        if len(cleaned) < 3:
            return
        key = cleaned.casefold()
        if key not in seen:
            seen.add(key)
            chunks.append({"text": cleaned, "source": source})

    # 1. Experience entries (role headline + description bullets/sentences).
    experience = sanitized_candidate.get("experience")
    if isinstance(experience, list):
        for idx, role in enumerate(experience):
            if not isinstance(role, Mapping):
                continue
            title = str(role.get("title") or "").strip()
            org = str(role.get("organisation") or role.get("organization") or "").strip()
            if title and org:
                _add(f"{title} at {org}", f"experience[{idx}].header")
            elif title:
                _add(title, f"experience[{idx}].title")
            desc = role.get("description")
            if isinstance(desc, str):
                for piece in _split_into_chunks(desc):
                    _add(piece, f"experience[{idx}].description")
            elif isinstance(desc, list):
                for item in desc:
                    if isinstance(item, str):
                        for piece in _split_into_chunks(item):
                            _add(piece, f"experience[{idx}].description")

    # 2. Parsed sections (projects, summary, achievements, etc.).
    sections = sanitized_candidate.get("sections")
    if isinstance(sections, Mapping):
        for sec_name, sec_val in sections.items():
            if not isinstance(sec_val, str):
                continue
            for piece in _split_into_chunks(sec_val):
                _add(piece, f"sections.{sec_name}")

    # 3. Education degree & field only (excludes end_year and institution).
    education = sanitized_candidate.get("education")
    if isinstance(education, list):
        for idx, edu in enumerate(education):
            if not isinstance(edu, Mapping):
                continue
            degree = str(edu.get("degree") or "").strip()
            field = str(edu.get("field") or "").strip()
            if degree and field:
                _add(f"{degree} in {field}", f"education[{idx}]")
            elif degree:
                _add(degree, f"education[{idx}]")
            elif field:
                _add(field, f"education[{idx}]")

    # 4. Structured skill names as concise fallback chunks if candidate listed skills.
    skills = sanitized_candidate.get("skills")
    if isinstance(skills, list):
        skill_labels: list[str] = []
        for entry in skills:
            if isinstance(entry, Mapping):
                val = entry.get("name") or entry.get("found_as")
                if isinstance(val, str) and val.strip():
                    skill_labels.append(val.strip())
            elif isinstance(entry, str) and entry.strip():
                skill_labels.append(entry.strip())
        if skill_labels:
            _add("Skills: " + ", ".join(skill_labels), "skills")

    return chunks


def extract_job_requirements(job: Mapping[str, Any]) -> list[str]:
    """Extract concise, deduplicated job requirement strings for semantic matching."""
    reqs: list[str] = []
    seen: set[str] = set()

    def _add(text: str) -> None:
        cleaned = text.strip()
        if len(cleaned) < 2:
            return
        key = cleaned.casefold()
        if key not in seen:
            seen.add(key)
            reqs.append(cleaned)

    title = job.get("title")
    if isinstance(title, str) and title.strip():
        _add(title.strip())

    for field in ("required_skills", "preferred_skills"):
        items = job.get(field)
        if isinstance(items, list):
            for item in items:
                if isinstance(item, str) and item.strip():
                    _add(normalize_skill(item))

    raw_text = job.get("raw_text")
    if isinstance(raw_text, str) and raw_text.strip():
        raw_clauses = _split_into_chunks(raw_text)
        for clause in raw_clauses[:MAX_RAW_TEXT_CLAUSES]:
            _add(clause)

    return reqs


def _encode_cosine_matrix(
    encoder: Callable[[Sequence[str]], Any],
    queries: Sequence[str],
    chunks: Sequence[str],
) -> list[list[float]]:
    """Encode queries & chunks and compute clamped [0, 1] cosine similarity matrix."""
    all_texts = [*queries, *chunks]
    embeddings = encoder(all_texts)

    # Support both numpy arrays / tensors and plain Python sequences.
    if hasattr(embeddings, "tolist"):
        vectors = embeddings.tolist()
    else:
        vectors = [list(v) for v in embeddings]

    q_vecs = vectors[: len(queries)]
    c_vecs = vectors[len(queries) :]

    def _cos(a: Sequence[float], b: Sequence[float]) -> float:
        dot = sum(x * y for x, y in zip(a, b))
        na = sum(x * x for x in a) ** 0.5
        nb = sum(y * y for y in b) ** 0.5
        if na == 0.0 or nb == 0.0:
            return 0.0
        sim = dot / (na * nb)
        return max(0.0, min(1.0, float(sim)))

    return [[_cos(qv, cv) for cv in c_vecs] for qv in q_vecs]


def _validate_evidence_threshold(value: float | None, default: float) -> float:
    if value is None:
        return default
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError(f"min_evidence_similarity must be numeric or None, got {value!r}")
    fval = float(value)
    if not (0.0 <= fval <= 1.0):
        raise ValueError(
            f"min_evidence_similarity must satisfy 0.0 <= threshold <= 1.0, got {fval!r}"
        )
    return fval


def _make_evidence_from_matrix(
    requirements: Sequence[str],
    chunks: Sequence[Mapping[str, str]],
    sim_matrix: Sequence[Sequence[float]],
    *,
    min_similarity: float = 0.0,
) -> tuple[float, list[dict[str, str]], list[dict[str, Any]]]:
    best_sims: list[float] = []
    evidence_details: list[dict[str, Any]] = []

    for r_idx, req in enumerate(requirements):
        row = sim_matrix[r_idx]
        if not row:
            best_sims.append(0.0)
            continue
        best_c_idx = max(range(len(row)), key=lambda i: row[i])
        best_sim = max(0.0, min(1.0, float(row[best_c_idx])))
        best_sims.append(best_sim)
        if best_sim > 0.0 and best_sim >= min_similarity:
            chunk = chunks[best_c_idx]
            evidence_details.append(
                {
                    "requirement": req,
                    "resume_text": chunk["text"],
                    "similarity": round(best_sim, 4),
                    "source": chunk["source"],
                }
            )

    mean_sim = sum(best_sims) / len(best_sims) if best_sims else 0.0
    score = max(0.0, min(100.0, mean_sim * 100.0))

    # Show strongest grounded evidence items first.
    evidence_details.sort(key=lambda item: (-item["similarity"], item["requirement"]))
    evidence_public = [
        {"requirement": item["requirement"], "resume_text": item["resume_text"]}
        for item in evidence_details[:MAX_EVIDENCE_ITEMS]
    ]
    return score, evidence_public, evidence_details


def score_candidate_semantic(
    job: Mapping[str, Any],
    sanitized_candidate: Mapping[str, Any],
    *,
    semantic_mode: str = "auto",
    model_name: str = DEFAULT_MODEL_NAME,
    local_files_only: bool = True,
    encoder: Callable[[Sequence[str]], Any] | None = None,
    min_evidence_similarity: float | None = None,
) -> dict[str, Any]:
    """Score semantic fit in [0, 100] (or None) and extract grounded evidence."""
    if semantic_mode not in {"auto", "sbert", "tfidf"}:
        raise ValueError(
            f"semantic_mode must be one of 'auto', 'sbert', 'tfidf'; got {semantic_mode!r}"
        )
    if min_evidence_similarity is not None:
        _validate_evidence_threshold(min_evidence_similarity, 0.0)

    requirements = extract_job_requirements(job)
    chunks = extract_candidate_chunks(sanitized_candidate)
    warnings: list[str] = []

    if not requirements:
        return {
            "score": None,
            "backend": "not_applicable",
            "model_name": None,
            "evidence": [],
            "evidence_details": [],
            "warnings": warnings,
        }

    if not chunks:
        if encoder is not None:
            backend = "custom_encoder"
            used_model = "custom_encoder"
        elif semantic_mode == "tfidf":
            backend = "tfidf"
            used_model = None
        else:
            model, err = _load_sbert_model(model_name, local_files_only=local_files_only)
            if model is not None:
                backend = "sentence_transformers"
                used_model = model_name
            elif semantic_mode == "sbert":
                warnings.append(
                    f"Sentence-BERT unavailable in 'sbert' mode; semantic score set to null. ({err})"
                )
                return {
                    "score": None,
                    "backend": "unavailable",
                    "model_name": model_name,
                    "evidence": [],
                    "evidence_details": [],
                    "warnings": warnings,
                }
            else:
                backend = "tfidf_fallback"
                used_model = None
                warnings.append(
                    f"Sentence-BERT unavailable; used TF-IDF fallback. ({err})"
                )
        warnings.append("No non-PII resume text chunks available for semantic matching.")
        return {
            "score": 0.0,
            "backend": backend,
            "model_name": used_model,
            "evidence": [],
            "evidence_details": [],
            "warnings": warnings,
        }

    chunk_texts = [c["text"] for c in chunks]

    if encoder is not None:
        thresh = _validate_evidence_threshold(
            min_evidence_similarity, DEFAULT_MIN_EVIDENCE_SIMILARITY_SBERT
        )
        sim_matrix = _encode_cosine_matrix(encoder, requirements, chunk_texts)
        score, evidence, ev_details = _make_evidence_from_matrix(
            requirements, chunks, sim_matrix, min_similarity=thresh
        )
        return {
            "score": score,
            "backend": "custom_encoder",
            "model_name": "custom_encoder",
            "min_evidence_similarity_used": thresh,
            "evidence": evidence,
            "evidence_details": ev_details,
            "warnings": warnings,
        }

    if semantic_mode == "tfidf":
        thresh = _validate_evidence_threshold(
            min_evidence_similarity, DEFAULT_MIN_EVIDENCE_SIMILARITY_TFIDF
        )
        sim_matrix = chunk_similarity_matrix(requirements, chunk_texts)
        score, evidence, ev_details = _make_evidence_from_matrix(
            requirements, chunks, sim_matrix, min_similarity=thresh
        )
        return {
            "score": score,
            "backend": "tfidf",
            "model_name": None,
            "min_evidence_similarity_used": thresh,
            "evidence": evidence,
            "evidence_details": ev_details,
            "warnings": warnings,
        }

    # auto or sbert mode: attempt Sentence-BERT lazy load.
    model, err = _load_sbert_model(model_name, local_files_only=local_files_only)
    if model is not None:
        thresh = _validate_evidence_threshold(
            min_evidence_similarity, DEFAULT_MIN_EVIDENCE_SIMILARITY_SBERT
        )

        def _sbert_encode(texts: Sequence[str]) -> Any:
            return model.encode(list(texts), normalize_embeddings=True, show_progress_bar=False)

        sim_matrix = _encode_cosine_matrix(_sbert_encode, requirements, chunk_texts)
        score, evidence, ev_details = _make_evidence_from_matrix(
            requirements, chunks, sim_matrix, min_similarity=thresh
        )
        return {
            "score": score,
            "backend": "sentence_transformers",
            "model_name": model_name,
            "min_evidence_similarity_used": thresh,
            "evidence": evidence,
            "evidence_details": ev_details,
            "warnings": warnings,
        }

    if semantic_mode == "sbert":
        warnings.append(
            f"Sentence-BERT unavailable in 'sbert' mode; semantic score set to null. ({err})"
        )
        return {
            "score": None,
            "backend": "unavailable",
            "model_name": model_name,
            "min_evidence_similarity_used": None,
            "evidence": [],
            "evidence_details": [],
            "warnings": warnings,
        }

    # Honest explicit TF-IDF fallback in auto mode.
    thresh = _validate_evidence_threshold(
        min_evidence_similarity, DEFAULT_MIN_EVIDENCE_SIMILARITY_TFIDF
    )
    warnings.append(f"Sentence-BERT unavailable; used TF-IDF fallback. ({err})")
    sim_matrix = chunk_similarity_matrix(requirements, chunk_texts)
    score, evidence, ev_details = _make_evidence_from_matrix(
        requirements, chunks, sim_matrix, min_similarity=thresh
    )
    return {
        "score": score,
        "backend": "tfidf_fallback",
        "model_name": None,
        "min_evidence_similarity_used": thresh,
        "evidence": evidence,
        "evidence_details": ev_details,
        "warnings": warnings,
    }
