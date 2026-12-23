"""Rule-based work/internship experience extraction and overlap-safe duration math."""

from __future__ import annotations

import re
from datetime import date

from ..schemas.candidate import CandidateExperience

_MONTHS: dict[str, int] = {
    "jan": 1, "january": 1,
    "feb": 2, "february": 2,
    "mar": 3, "march": 3,
    "apr": 4, "april": 4,
    "may": 5,
    "jun": 6, "june": 6,
    "jul": 7, "july": 7,
    "aug": 8, "august": 8,
    "sep": 9, "sept": 9, "september": 9,
    "oct": 10, "october": 10,
    "nov": 11, "november": 11,
    "dec": 12, "december": 12,
}

_DATE_TOKEN = (
    r"(?:(?:jan|feb|mar|apr|may|jun|jul|aug|sep|sept|oct|nov|dec)[a-z]*\s+\d{4}"
    r"|\d{1,2}/\d{4}"
    r"|\d{4}-\d{2}"
    r"|(?:19|20)\d{2})"
)
_DATE_RANGE_RE = re.compile(
    rf"(?P<start>{_DATE_TOKEN})\s*(?:[-\u2013\u2014]|to)\s*(?P<end>present|current|now|{_DATE_TOKEN})",
    re.IGNORECASE,
)

_TITLE_KEYWORDS = re.compile(
    r"\b(?:engineer|developer|intern|internship|analyst|manager|lead|architect|consultant|associate|scientist|designer|administrator|programmer)\b",
    re.IGNORECASE,
)


def _parse_date_token(token: str, today: date) -> tuple[int, int, str] | None:
    """Parse a date token into (year, month, normalized_str)."""
    cleaned = token.strip().lower()
    if cleaned in {"present", "current", "now"}:
        return today.year, today.month, "present"

    # YYYY-MM
    m = re.fullmatch(r"(\d{4})-(\d{2})", cleaned)
    if m:
        year, month = int(m.group(1)), int(m.group(2))
        if 1950 <= year <= 2100 and 1 <= month <= 12:
            return year, month, f"{year:04d}-{month:02d}"
        return None

    # MM/YYYY
    m = re.fullmatch(r"(\d{1,2})/(\d{4})", cleaned)
    if m:
        month, year = int(m.group(1)), int(m.group(2))
        if 1950 <= year <= 2100 and 1 <= month <= 12:
            return year, month, f"{year:04d}-{month:02d}"
        return None

    # Month YYYY
    m = re.fullmatch(r"([a-z]+)\s+(\d{4})", cleaned)
    if m and m.group(1) in _MONTHS:
        month, year = _MONTHS[m.group(1)], int(m.group(2))
        if 1950 <= year <= 2100:
            return year, month, f"{year:04d}-{month:02d}"
        return None

    # YYYY
    m = re.fullmatch(r"((?:19|20)\d{2})", cleaned)
    if m:
        year = int(m.group(1))
        return year, 1, f"{year:04d}"

    return None


def _month_index(year: int, month: int) -> int:
    return year * 12 + (month - 1)


def _split_title_company(line: str) -> tuple[str | None, str | None]:
    """Best-effort split of a header line into (title, company)."""
    cleaned = _DATE_RANGE_RE.sub("", line).strip(" |-–—,\t")
    if not cleaned:
        return None, None
    for sep in (" at ", " | ", " - ", " – ", " — ", ", "):
        if sep in cleaned:
            left, right = cleaned.split(sep, 1)
            left, right = left.strip(), right.strip()
            if left and right:
                return left, right
    if _TITLE_KEYWORDS.search(cleaned):
        return cleaned, None
    return None, cleaned


def extract_experience(
    sections: dict[str, str],
    today: date | None = None,
) -> tuple[list[CandidateExperience], int | None, list[str]]:
    """Extract experience records and compute overlap-free total months.

    Returns ``(records, total_experience_months, warnings)``.
    Only reads ``sections["experience"]`` so academic projects are never
    counted as professional employment.
    """
    exp_text = sections.get("experience", "").strip()
    if not exp_text:
        return [], None, []

    ref_date = today or date.today()
    blocks = [b.strip() for b in re.split(r"\n{2,}", exp_text) if b.strip()]
    records: list[CandidateExperience] = []
    intervals: list[tuple[int, int]] = []
    warnings: list[str] = []

    for block in blocks:
        lines = [ln.strip() for ln in block.split("\n") if ln.strip()]
        if not lines:
            continue

        title, company = _split_title_company(lines[0])
        range_match = _DATE_RANGE_RE.search(block)
        start_str: str | None = None
        end_str: str | None = None
        duration_months: int | None = None

        if range_match:
            start_parsed = _parse_date_token(range_match.group("start"), ref_date)
            end_parsed = _parse_date_token(range_match.group("end"), ref_date)
            if start_parsed and end_parsed:
                s_idx = _month_index(start_parsed[0], start_parsed[1])
                e_idx = _month_index(end_parsed[0], end_parsed[1])
                start_str = start_parsed[2]
                end_str = end_parsed[2]
                if e_idx >= s_idx:
                    # Inclusive month count (e.g., Jan 2024 - Dec 2024 = 12 months).
                    duration_months = (e_idx - s_idx) + 1
                    intervals.append((s_idx, e_idx))
                else:
                    warnings.append(
                        f"Ignored invalid experience date range ({start_str} to {end_str})."
                    )
            else:
                warnings.append("Some experience dates could not be parsed reliably.")
        else:
            warnings.append("Experience entry found without a recognizable date range.")

        description_lines = [
            ln.lstrip("- ").strip()
            for ln in lines[1:]
            if not _DATE_RANGE_RE.fullmatch(ln.strip())
        ]
        description = " ".join(description_lines) if description_lines else None

        records.append(
            CandidateExperience(
                title=title,
                company=company,
                start_date=start_str,
                end_date=end_str,
                duration_months=duration_months,
                description=description,
            )
        )

    total_months: int | None = None
    if intervals:
        # Merge overlapping calendar month intervals to avoid double-counting.
        intervals.sort()
        merged: list[tuple[int, int]] = [intervals[0]]
        for s_idx, e_idx in intervals[1:]:
            prev_s, prev_e = merged[-1]
            if s_idx <= prev_e + 1:
                merged[-1] = (prev_s, max(prev_e, e_idx))
            else:
                merged.append((s_idx, e_idx))
        total_months = sum((e_idx - s_idx) + 1 for s_idx, e_idx in merged)

    return records, total_months, warnings
