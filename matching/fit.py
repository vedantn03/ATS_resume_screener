"""Experience and education fit scoring (bias-safe, no age/year penalty)."""

from __future__ import annotations

import math
import re
from datetime import date
from typing import Any, Mapping

_PRESENT_KEYWORDS: frozenset[str] = frozenset(
    {"present", "current", "now", "ongoing", "till date", "to date"}
)

_YEAR_RE = re.compile(r"^(?P<y>\d{4})$")
_YEAR_MONTH_RE = re.compile(r"^(?P<y>\d{4})[-/](?P<m>\d{1,2})$")
_YEAR_MONTH_DAY_RE = re.compile(r"^(?P<y>\d{4})[-/](?P<m>\d{1,2})[-/](?P<d>\d{1,2})$")


def _parse_date_to_month_index(
    raw: Any,
    *,
    is_end: bool,
    reference_date: date,
) -> int | None:
    """Parse YYYY, YYYY-MM, YYYY-MM-DD, or 'present' into an integer month index.

    Month index = year * 12 + (month - 1).
    """
    if raw is None:
        return None
    if not isinstance(raw, str):
        return None
    text = raw.strip().casefold()
    if not text:
        return None

    if text in _PRESENT_KEYWORDS:
        return reference_date.year * 12 + (reference_date.month - 1)

    m = _YEAR_MONTH_DAY_RE.match(text)
    if m:
        year = int(m.group("y"))
        month = int(m.group("m"))
        if 1 <= month <= 12 and 1900 <= year <= 2200:
            return year * 12 + (month - 1)
        return None

    m = _YEAR_MONTH_RE.match(text)
    if m:
        year = int(m.group("y"))
        month = int(m.group("m"))
        if 1 <= month <= 12 and 1900 <= year <= 2200:
            return year * 12 + (month - 1)
        return None

    m = _YEAR_RE.match(text)
    if m:
        year = int(m.group("y"))
        if 1900 <= year <= 2200:
            month = 12 if is_end else 1
            return year * 12 + (month - 1)
        return None

    return None


def merge_month_intervals(intervals: list[tuple[int, int]]) -> list[tuple[int, int]]:
    """Merge overlapping or adjacent inclusive month intervals `(start, end)`."""
    if not intervals:
        return []
    ordered = sorted(intervals, key=lambda pair: (pair[0], pair[1]))
    merged: list[tuple[int, int]] = [ordered[0]]
    for start, end in ordered[1:]:
        prev_start, prev_end = merged[-1]
        if start <= prev_end + 1:
            merged[-1] = (prev_start, max(prev_end, end))
        else:
            merged.append((start, end))
    return merged


def compute_experience_months_from_roles(
    experience: Any,
    *,
    reference_date: date | None = None,
) -> tuple[int, list[tuple[int, int]], list[str]]:
    """Sum unique months across experience date ranges after merging overlaps."""
    ref = reference_date or date.today()
    warnings: list[str] = []
    if not isinstance(experience, list):
        return 0, [], warnings

    intervals: list[tuple[int, int]] = []
    for idx, role in enumerate(experience):
        if not isinstance(role, Mapping):
            continue
        start_raw = role.get("start")
        end_raw = role.get("end")
        start_idx = _parse_date_to_month_index(start_raw, is_end=False, reference_date=ref)
        if start_idx is None:
            if start_raw is not None and not (isinstance(start_raw, str) and not start_raw.strip()):
                warnings.append(
                    f"experience[{idx}] unparseable start date {start_raw!r}; range skipped."
                )
            continue
        if end_raw is None or (isinstance(end_raw, str) and not end_raw.strip()):
            # Missing end date is skipped rather than assumed ongoing to avoid inflating tenure.
            warnings.append(f"experience[{idx}] missing end date; range skipped.")
            continue
        end_idx = _parse_date_to_month_index(end_raw, is_end=True, reference_date=ref)
        if end_idx is None:
            warnings.append(f"experience[{idx}] unparseable end date {end_raw!r}; range skipped.")
            continue
        if end_idx < start_idx:
            warnings.append(f"experience[{idx}] end date precedes start date; range skipped.")
            continue
        intervals.append((start_idx, end_idx))

    merged = merge_month_intervals(intervals)
    total_months = sum((end - start + 1) for start, end in merged)
    return total_months, merged, warnings


def compute_experience_fit(
    job: Mapping[str, Any],
    candidate: Mapping[str, Any],
    *,
    reference_date: date | None = None,
) -> dict[str, Any]:
    """Compute experience fit score in [0, 100], or None if job sets no minimum."""
    min_raw = job.get("min_experience_months")
    if min_raw is None:
        return {
            "score": None,
            "months_used": None,
            "min_months": None,
            "source": "not_applicable",
            "merged_interval_count": 0,
            "warnings": [],
        }
    if isinstance(min_raw, bool) or not isinstance(min_raw, (int, float)):
        raise ValueError(f"min_experience_months must be numeric or None, got {min_raw!r}")
    min_months = float(min_raw)
    if not math.isfinite(min_months):
        raise ValueError("min_experience_months must be finite.")
    if min_months <= 0.0:
        return {
            "score": None,
            "months_used": None,
            "min_months": min_months,
            "source": "not_applicable",
            "merged_interval_count": 0,
            "warnings": [],
        }

    warnings: list[str] = []
    merged_count = 0
    total_raw = candidate.get("total_experience_months")
    if (
        total_raw is not None
        and not isinstance(total_raw, bool)
        and isinstance(total_raw, (int, float))
        and math.isfinite(float(total_raw))
        and float(total_raw) >= 0.0
    ):
        months_used = float(total_raw)
        source = "total_experience_months"
    else:
        if total_raw is not None:
            warnings.append(
                f"Invalid total_experience_months {total_raw!r}; falling back to experience date ranges."
            )
        computed, merged, role_warnings = compute_experience_months_from_roles(
            candidate.get("experience"), reference_date=reference_date
        )
        warnings.extend(role_warnings)
        merged_count = len(merged)
        if merged:
            months_used = float(computed)
            source = "merged_experience_dates"
        else:
            months_used = 0.0
            source = "none_provided"

    score = min(100.0, 100.0 * months_used / min_months)
    return {
        "score": score,
        "months_used": months_used,
        "min_months": min_months,
        "source": source,
        "merged_interval_count": merged_count,
        "warnings": warnings,
    }


# Degree hierarchy: 1=High School, 2=Diploma/Associate, 3=Bachelor, 4=Master, 5=Doctorate.
_DEGREE_PATTERNS: list[tuple[int, str, re.Pattern[str]]] = [
    (
        5,
        "doctorate",
        re.compile(
            r"(?<![A-Za-z0-9])(?:ph\.?\s?d\.?|d\.?\s?phil\.?|doctorate|doctoral|doctor of philosophy)(?![A-Za-z0-9])",
            re.IGNORECASE,
        ),
    ),
    (
        4,
        "master",
        re.compile(
            r"(?<![A-Za-z0-9])(?:m\.?\s?tech\.?|m\.?\s?e\.?|m\.?\s?sc\.?|m\.?\s?s\.?|m\.?c\.?a\.?|m\.?b\.?a\.?|m\.?\s?com\.?|m\.?\s?a\.?|pgdm|post\s?graduate|master(?:'s|s)?)(?![A-Za-z0-9])",
            re.IGNORECASE,
        ),
    ),
    (
        3,
        "bachelor",
        re.compile(
            r"(?<![A-Za-z0-9])(?:b\.?\s?tech\.?|b\.?\s?e\.?|b\.?\s?sc\.?|b\.?\s?s\.?|b\.?c\.?a\.?|b\.?b\.?a\.?|b\.?\s?com\.?|b\.?\s?a\.?|under\s?graduate|bachelor(?:'s|s)?)(?![A-Za-z0-9])",
            re.IGNORECASE,
        ),
    ),
    (
        2,
        "diploma",
        re.compile(
            r"(?<![A-Za-z0-9])(?:diploma|polytechnic|a\.?\s?a\.?\s?s\.?|a\.?\s?s\.?|a\.?\s?a\.?|associate(?:'s|s)?)(?![A-Za-z0-9])",
            re.IGNORECASE,
        ),
    ),
    (
        1,
        "high_school",
        re.compile(
            r"(?<![A-Za-z0-9])(?:high\s?school|secondary|hsc|ssc|12th|10th|ged)(?![A-Za-z0-9])",
            re.IGNORECASE,
        ),
    ),
]

_FIELD_FAMILIES: dict[str, str] = {
    "computer science": "computing",
    "cs": "computing",
    "cse": "computing",
    "computer engineering": "computing",
    "software engineering": "computing",
    "information technology": "computing",
    "it": "computing",
    "computing": "computing",
    "computer applications": "computing",
    "data science": "data_ai",
    "artificial intelligence": "data_ai",
    "ai": "data_ai",
    "machine learning": "data_ai",
    "ml": "data_ai",
    "statistics": "data_ai",
    "mathematics": "math",
    "maths": "math",
    "math": "math",
    "electrical engineering": "electrical",
    "electrical": "electrical",
    "electronics": "electrical",
    "ece": "electrical",
    "eee": "electrical",
    "mechanical engineering": "mechanical",
    "mechanical": "mechanical",
    "civil engineering": "civil",
    "civil": "civil",
    "business administration": "business",
    "management": "business",
    "commerce": "business",
    "finance": "business",
    "economics": "business",
    "physics": "physics",
}

_FIELD_IN_RE = re.compile(r"\bin\s+(.+)$", re.IGNORECASE)
_FIELD_OF_RE = re.compile(r"\bof\s+(.+)$", re.IGNORECASE)

# Generic degree-title nouns following "of" (e.g. "Master of Science",
# "Bachelor of Engineering") that should NOT be treated as academic fields.
_GENERIC_DEGREE_NOUNS: frozenset[str] = frozenset(
    {
        "science",
        "engineering",
        "technology",
        "arts",
        "commerce",
        "business administration",
        "philosophy",
    }
)

_COMPUTING_DEGREE_ABBREV_RE = re.compile(
    r"(?<![A-Za-z0-9])(?:b\.?\s?c\.?\s?a\.?|m\.?\s?c\.?\s?a\.?)(?![A-Za-z0-9])",
    re.IGNORECASE,
)


def _infer_field_from_degree_abbrev(text: str) -> tuple[str | None, str | None]:
    if isinstance(text, str) and _COMPUTING_DEGREE_ABBREV_RE.search(text):
        return "computer applications", "computing"
    return None, None


def _detect_degree_level(text: str) -> tuple[int, str | None]:
    if not isinstance(text, str) or not text.strip():
        return 0, None
    for level, label, pattern in _DEGREE_PATTERNS:
        match = pattern.search(text)
        if not match:
            continue
        raw_tok = match.group(0).strip()
        matched_tok = raw_tok.casefold().replace(".", "").replace(" ", "")
        if matched_tok in {"me", "be", "ma", "ba", "ms", "bs", "aa", "as"}:
            # Reject Title-Case/lowercase English prose ('As a dev', 'Be fluent',
            # 'Ms. Example'); accept uppercase ('MS', 'M.S.', 'BE', 'B.E.') or
            # exact standalone non-honorific degree strings.
            is_standalone = (
                text.strip().casefold() == raw_tok.casefold()
                and raw_tok.rstrip(".") != "Ms"
            )
            if not (raw_tok.isupper() or is_standalone):
                continue
        return level, label
    return 0, None


def _normalize_field(raw_field: str | None) -> tuple[str | None, str | None]:
    if not isinstance(raw_field, str) or not raw_field.strip():
        return None, None
    cleaned = re.sub(r"[^\w\s&/-]", " ", raw_field.casefold())
    cleaned = re.sub(r"\s+", " ", cleaned).strip()
    if not cleaned:
        return None, None
    # Remove trailing degree qualifiers if present.
    if cleaned in _FIELD_FAMILIES:
        return cleaned, _FIELD_FAMILIES[cleaned]
    for phrase, family in sorted(_FIELD_FAMILIES.items(), key=lambda kv: -len(kv[0])):
        pat = re.compile(rf"(?<![a-z0-9]){re.escape(phrase)}(?![a-z0-9])")
        if pat.search(cleaned):
            return cleaned, family
    return cleaned, None


def _extract_field_from_requirement(req_text: str) -> tuple[str | None, str | None]:
    stripped = req_text.strip()
    match_in = _FIELD_IN_RE.search(stripped)
    if match_in:
        return _normalize_field(match_in.group(1))
    match_of = _FIELD_OF_RE.search(stripped)
    if match_of:
        candidate_field = match_of.group(1).strip()
        norm_field, norm_family = _normalize_field(candidate_field)
        if norm_field is None or norm_field in _GENERIC_DEGREE_NOUNS:
            return None, None
        return norm_field, norm_family
    return None, None


def _fields_match(
    req_field: str,
    req_family: str | None,
    cand_field: str | None,
    cand_family: str | None,
) -> bool:
    if not cand_field:
        return False
    if req_field == cand_field:
        return True
    if req_family is not None and cand_family is not None:
        return req_family == cand_family
    # At least one family is unknown: require word-boundary containment and
    # disallow substring matching on short abbreviations (e.g. 'cs', 'it', 'ai').
    if len(req_field) <= 3 or len(cand_field) <= 3:
        return False
    if re.search(rf"(?<![a-z0-9]){re.escape(req_field)}(?![a-z0-9])", cand_field):
        return True
    if re.search(rf"(?<![a-z0-9]){re.escape(cand_field)}(?![a-z0-9])", req_field):
        return True
    return False


def compute_education_fit(
    job: Mapping[str, Any],
    candidate: Mapping[str, Any],
) -> dict[str, Any]:
    """Compute education fit score in [0, 100], or None if job omits education.

    Higher or equal degrees satisfy lower requirements. Graduation years are
    deliberately ignored so no candidate is penalized for age.
    """
    job_edu_raw = job.get("education")
    if isinstance(job_edu_raw, str):
        job_reqs = [job_edu_raw.strip()] if job_edu_raw.strip() else []
    elif isinstance(job_edu_raw, list):
        job_reqs = [r.strip() for r in job_edu_raw if isinstance(r, str) and r.strip()]
    else:
        job_reqs = []

    if not job_reqs:
        return {
            "score": None,
            "best_requirement": None,
            "best_candidate_degree": None,
            "reason": "not_applicable",
        }

    cand_edu_raw = candidate.get("education")
    cand_entries: list[dict[str, Any]] = []
    if isinstance(cand_edu_raw, list):
        for item in cand_edu_raw:
            if isinstance(item, Mapping):
                degree_text = str(item.get("degree") or "").strip()
                field_text = str(item.get("field") or "").strip()
                level, label = _detect_degree_level(degree_text)
                if not field_text and degree_text:
                    f_norm, f_fam = _extract_field_from_requirement(degree_text)
                    if f_norm is None:
                        f_norm, f_fam = _infer_field_from_degree_abbrev(degree_text)
                else:
                    f_norm, f_fam = _normalize_field(field_text)
                cand_entries.append(
                    {
                        "raw": (
                            f"{degree_text} in {field_text}"
                            if (degree_text and field_text)
                            else (degree_text or field_text)
                        ),
                        "level": level,
                        "label": label,
                        "field": f_norm,
                        "family": f_fam,
                    }
                )
            elif isinstance(item, str) and item.strip():
                level, label = _detect_degree_level(item)
                f_norm, f_fam = _extract_field_from_requirement(item)
                if f_norm is None:
                    f_norm, f_fam = _infer_field_from_degree_abbrev(item)
                cand_entries.append(
                    {
                        "raw": item.strip(),
                        "level": level,
                        "label": label,
                        "field": f_norm,
                        "family": f_fam,
                    }
                )

    if not cand_entries:
        return {
            "score": 0.0,
            "best_requirement": job_reqs[0],
            "best_candidate_degree": None,
            "reason": "no_education_listed",
        }

    best_score = -1.0
    best_detail: dict[str, Any] = {}

    for req in job_reqs:
        req_level, req_label = _detect_degree_level(req)
        req_field, req_family = _extract_field_from_requirement(req)

        for cand in cand_entries:
            cand_level = cand["level"]
            if req_level > 0:
                if cand_level >= req_level:
                    if req_field is None:
                        score = 100.0
                        reason = "degree_level_met"
                    elif cand["field"] is None:
                        score = 85.0
                        reason = "degree_level_met_field_unspecified"
                    elif _fields_match(req_field, req_family, cand["field"], cand["family"]):
                        score = 100.0
                        reason = "degree_and_field_met"
                    else:
                        score = 80.0
                        reason = "degree_level_met_different_field"
                elif cand_level > 0:
                    score = 100.0 * (cand_level / req_level)
                    reason = "below_required_degree_level"
                else:
                    score = 0.0
                    reason = "unrecognized_candidate_degree"
            else:
                req_low = req.casefold()
                cand_low = cand["raw"].casefold()
                if req_low and req_low in cand_low:
                    score = 100.0
                    reason = "text_match"
                else:
                    score = 0.0
                    reason = "no_text_match"

            if score > best_score:
                best_score = score
                best_detail = {
                    "score": score,
                    "best_requirement": req,
                    "best_candidate_degree": cand["raw"] or None,
                    "required_level": req_label,
                    "candidate_level": cand["label"],
                    "reason": reason,
                }

    return best_detail
