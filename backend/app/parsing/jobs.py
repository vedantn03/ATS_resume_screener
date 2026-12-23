"""Explainable, rule-based job description parser reusing the shared skill dictionary."""

from __future__ import annotations

import re
from dataclasses import dataclass, field

from .cleaning import clean_resume_text
from .education import _DEGREE_PATTERNS
from .skills import _match_in_text, load_skill_dictionary

_JOB_SECTION_HEADINGS: dict[str, tuple[str, ...]] = {
    "required_skills": (
        "required skills",
        "must have",
        "must-have",
        "mandatory",
        "mandatory skills",
        "requirements",
        "key requirements",
        "technical requirements",
    ),
    "preferred_skills": (
        "preferred skills",
        "good to have",
        "good-to-have",
        "nice to have",
        "nice-to-have",
        "desired skills",
        "preferred qualifications",
        "bonus",
        "plus",
    ),
    "experience": (
        "experience",
        "experience required",
        "minimum experience",
        "work experience",
    ),
    "education": (
        "education",
        "qualification",
        "qualifications",
        "educational qualification",
        "academic requirements",
    ),
}

_ALIAS_TO_JOB_SECTION: dict[str, str] = {
    alias: key for key, aliases in _JOB_SECTION_HEADINGS.items() for alias in aliases
}
_HEADING_PUNCT_RE = re.compile(r"[:\-\u2013\u2014]+$")

_YEARS_RE = re.compile(
    r"\b(\d+(?:\.\d+)?)\s*(?:\+|plus)?\s*(?:-\s*\d+(?:\.\d+)?)?\s*(?:years?|yrs?)\b",
    re.IGNORECASE,
)
_MONTHS_RE = re.compile(r"\b(\d+)\s*(?:\+|plus)?\s*(?:months?|mos?)\b", re.IGNORECASE)
_FRESHER_RE = re.compile(r"\b(?:fresher|freshers|no experience required|0\s+years?)\b", re.IGNORECASE)


@dataclass
class JobParseResult:
    """Structured output from rule-based job description parsing."""

    title: str
    required_skills: list[str] = field(default_factory=list)
    preferred_skills: list[str] = field(default_factory=list)
    min_experience_months: int | None = None
    education: list[str] = field(default_factory=list)
    raw_text: str = ""
    warnings: list[str] = field(default_factory=list)


def _match_job_heading(line: str) -> str | None:
    candidate = line.strip()
    if not candidate or len(candidate) > 45 or len(candidate.split()) > 5:
        return None
    normalized = _HEADING_PUNCT_RE.sub("", candidate).strip().lower()
    normalized = re.sub(r"\s+", " ", normalized)
    return _ALIAS_TO_JOB_SECTION.get(normalized)


def _split_job_sections(cleaned_text: str) -> dict[str, str]:
    sections: dict[str, list[str]] = {}
    current: str | None = None
    for line in cleaned_text.split("\n"):
        matched = _match_job_heading(line)
        if matched is not None:
            current = matched
            sections.setdefault(current, [])
            continue
        if current is None:
            if line.strip():
                current = "general"
                sections.setdefault(current, []).append(line)
        else:
            sections[current].append(line)

    return {
        key: "\n".join(lines).strip()
        for key, lines in sections.items()
        if "\n".join(lines).strip()
    }


def _extract_skills_from_text(text: str, skill_dict: dict[str, list[str]]) -> list[str]:
    found: list[str] = []
    for canonical, aliases in skill_dict.items():
        for alias in aliases:
            if _match_in_text(text, alias) is not None:
                found.append(canonical)
                break
    return found


def _extract_min_experience_months(text: str) -> int | None:
    if _FRESHER_RE.search(text):
        return 0
    months_match = _MONTHS_RE.search(text)
    if months_match:
        return int(months_match.group(1))
    years_match = _YEARS_RE.search(text)
    if years_match:
        return round(float(years_match.group(1)) * 12)
    return None


def _extract_education(text: str) -> list[str]:
    degrees: list[str] = []
    for canonical, pattern in _DEGREE_PATTERNS:
        if pattern.search(text) and canonical not in degrees:
            degrees.append(canonical)
    return degrees


def parse_job_description(title: str, raw_text: str) -> JobParseResult:
    """Parse a job description into structured requirements without inventing fields."""
    cleaned = clean_resume_text(raw_text)
    sections = _split_job_sections(cleaned)
    skill_dict = load_skill_dictionary()

    required_text = sections.get("required_skills", "")
    preferred_text = sections.get("preferred_skills", "")

    if required_text:
        required_skills = _extract_skills_from_text(required_text, skill_dict)
    else:
        # Fallback: scan general text excluding preferred section.
        general_text = "\n".join(
            v for k, v in sections.items() if k != "preferred_skills"
        )
        required_skills = _extract_skills_from_text(general_text, skill_dict)

    preferred_skills_raw = _extract_skills_from_text(preferred_text, skill_dict) if preferred_text else []
    required_set = set(required_skills)
    preferred_skills = [s for s in preferred_skills_raw if s not in required_set]

    exp_source = sections.get("experience", cleaned)
    min_exp = _extract_min_experience_months(exp_source)
    if min_exp is None and exp_source != cleaned:
        min_exp = _extract_min_experience_months(cleaned)

    edu_source = sections.get("education", cleaned)
    education = _extract_education(edu_source)
    if not education and edu_source != cleaned:
        education = _extract_education(cleaned)

    warnings: list[str] = []
    if not required_skills:
        warnings.append("No required skills from the controlled dictionary were detected.")
    if not preferred_skills:
        warnings.append("No preferred skills were detected.")
    if min_exp is None:
        warnings.append("Minimum experience duration could not be determined.")
    if not education:
        warnings.append("No education requirements were detected.")

    return JobParseResult(
        title=title.strip(),
        required_skills=required_skills,
        preferred_skills=preferred_skills,
        min_experience_months=min_exp,
        education=education,
        raw_text=raw_text,
        warnings=warnings,
    )
