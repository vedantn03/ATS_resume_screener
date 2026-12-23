"""Explainable, rule-based resume section detection.

Identifies common resume headings case-insensitively, handles optional trailing
punctuation (e.g. ``Skills:``), avoids treating ordinary sentences as headings,
and returns normalized section keys mapped to preserved section content.
"""

from __future__ import annotations

import re

# Canonical section name -> lowercase heading aliases.
SECTION_HEADINGS: dict[str, tuple[str, ...]] = {
    "summary": (
        "summary",
        "professional summary",
        "profile",
        "career objective",
        "objective",
        "about me",
    ),
    "skills": (
        "skills",
        "technical skills",
        "core competencies",
        "technical expertise",
        "key skills",
    ),
    "experience": (
        "experience",
        "work experience",
        "employment history",
        "professional experience",
        "internships",
        "internship experience",
    ),
    "education": (
        "education",
        "academic qualifications",
        "educational background",
        "academics",
    ),
    "projects": (
        "projects",
        "academic projects",
        "personal projects",
        "key projects",
    ),
    "certifications": (
        "certifications",
        "courses",
        "licenses",
        "licenses and certifications",
        "certificates",
    ),
    "achievements": (
        "achievements",
        "awards",
        "accomplishments",
        "honors",
        "honors and awards",
    ),
}

_ALIAS_TO_CANONICAL: dict[str, str] = {
    alias: canonical
    for canonical, aliases in SECTION_HEADINGS.items()
    for alias in aliases
}

_HEADING_PUNCT_RE = re.compile(r"[:\-\u2013\u2014]+$")
_NON_WORD_SPACE_RE = re.compile(r"\s+")


def _match_heading(line: str) -> str | None:
    """Return canonical section name if ``line`` looks like a known heading."""
    candidate = line.strip()
    if not candidate:
        return None
    # Guard against treating long sentences as headings.
    if len(candidate) > 45 or len(candidate.split()) > 5:
        return None
    # Strip common trailing heading punctuation.
    normalized = _HEADING_PUNCT_RE.sub("", candidate).strip().lower()
    normalized = _NON_WORD_SPACE_RE.sub(" ", normalized)
    return _ALIAS_TO_CANONICAL.get(normalized)


def detect_sections(cleaned_text: str) -> dict[str, str]:
    """Segment cleaned resume text into normalized section buckets.

    Missing sections are omitted rather than invented. Duplicate headings
    are appended with a blank line separator. Text appearing before the first
    recognized heading is placed under ``"header"`` only if non-empty.
    """
    sections: dict[str, list[str]] = {}
    current_section: str | None = None

    for line in cleaned_text.split("\n"):
        matched = _match_heading(line)
        if matched is not None:
            current_section = matched
            sections.setdefault(current_section, [])
            continue

        if current_section is None:
            if line.strip():
                current_section = "header"
                sections.setdefault(current_section, []).append(line)
        else:
            sections[current_section].append(line)

    result: dict[str, str] = {}
    for key, lines in sections.items():
        content = "\n".join(lines).strip()
        if content:
            result[key] = content
    return result
