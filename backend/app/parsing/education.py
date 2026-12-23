"""Rule-based education extraction from the resume education section."""

from __future__ import annotations

import re

from ..schemas.candidate import CandidateEducation

_DEGREE_PATTERNS: tuple[tuple[str, re.Pattern[str]], ...] = (
    ("B.Tech", re.compile(r"\b(?:b\.?\s*tech|bachelor of technology)\b", re.IGNORECASE)),
    ("B.E.", re.compile(r"\b(?:b\.?\s*e\.?|bachelor of engineering)\b", re.IGNORECASE)),
    ("B.Sc", re.compile(r"\b(?:b\.?\s*sc|bachelor of science)\b", re.IGNORECASE)),
    ("BCA", re.compile(r"\b(?:bca|bachelor of computer applications)\b", re.IGNORECASE)),
    ("MCA", re.compile(r"\b(?:mca|master of computer applications)\b", re.IGNORECASE)),
    ("M.Tech", re.compile(r"\b(?:m\.?\s*tech|master of technology)\b", re.IGNORECASE)),
    ("M.Sc", re.compile(r"\b(?:m\.?\s*sc|master of science)\b", re.IGNORECASE)),
    ("MBA", re.compile(r"\b(?:mba|master of business administration)\b", re.IGNORECASE)),
    ("PhD", re.compile(r"\b(?:ph\.?\s*d\.?|doctor of philosophy)\b", re.IGNORECASE)),
    ("Diploma", re.compile(r"\bdiploma\b", re.IGNORECASE)),
)

_FIELD_RE = re.compile(
    r"\b(?:in|of)\s+([A-Za-z][A-Za-z &/]{2,40}?)(?=[,\n\-|()]|\b20\d{2}\b|\b19\d{2}\b|\bcgpa\b|\bgpa\b|$)",
    re.IGNORECASE,
)

_INSTITUTION_RE = re.compile(
    r"([A-Za-z0-9][A-Za-z0-9 .,&'()-]{2,80}?(?:University|Institute|College|School|Polytechnic|Academy)(?:\s+of\s+[A-Za-z &]+)?)",
    re.IGNORECASE,
)

_YEAR_RE = re.compile(r"\b(19\d{2}|20\d{2})\b")
_GRADE_RE = re.compile(
    r"\b(\d+(?:\.\d+)?\s*(?:CGPA|GPA|%)|\b(?:CGPA|GPA)\s*[:\-]?\s*\d+(?:\.\d+)?)\b",
    re.IGNORECASE,
)


def _match_degree(text: str) -> str | None:
    for canonical, pattern in _DEGREE_PATTERNS:
        if pattern.search(text):
            return canonical
    return None


def _extract_graduation_year(text: str) -> int | None:
    years = [int(y) for y in _YEAR_RE.findall(text) if 1950 <= int(y) <= 2100]
    if not years:
        return None
    # For a range like "2023 - 2027", the latest year is the graduation year.
    return max(years)


def extract_education(sections: dict[str, str]) -> list[CandidateEducation]:
    """Extract structured education records strictly from the education section.

    Restricting parsing to ``sections["education"]`` prevents confusing
    employment date ranges with graduation years.
    """
    education_text = sections.get("education", "").strip()
    if not education_text:
        return []

    # Split into candidate blocks by blank lines, or treat each degree-bearing line.
    blocks = [b.strip() for b in re.split(r"\n{2,}", education_text) if b.strip()]
    records: list[CandidateEducation] = []

    for block in blocks:
        lines = [ln.strip() for ln in block.split("\n") if ln.strip()]
        degree_hits = [ln for ln in lines if _match_degree(ln) is not None]

        if len(degree_hits) > 1:
            # Multiple degrees listed in a compact block without blank lines.
            for line in lines:
                degree = _match_degree(line)
                if not degree:
                    continue
                field_match = _FIELD_RE.search(line)
                inst_match = _INSTITUTION_RE.search(line)
                grade_match = _GRADE_RE.search(line)
                records.append(
                    CandidateEducation(
                        degree=degree,
                        field_of_study=field_match.group(1).strip() if field_match else None,
                        institution=inst_match.group(1).strip() if inst_match else None,
                        graduation_year=_extract_graduation_year(line),
                        grade=grade_match.group(1).strip() if grade_match else None,
                    )
                )
            continue

        degree = _match_degree(block)
        inst_match = _INSTITUTION_RE.search(block)
        if degree is None and inst_match is None:
            continue

        field_match = _FIELD_RE.search(block)
        grade_match = _GRADE_RE.search(block)
        records.append(
            CandidateEducation(
                degree=degree,
                field_of_study=field_match.group(1).strip() if field_match else None,
                institution=inst_match.group(1).strip() if inst_match else None,
                graduation_year=_extract_graduation_year(block),
                grade=grade_match.group(1).strip() if grade_match else None,
            )
        )

    return records
