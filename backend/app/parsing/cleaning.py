"""Modular, conservative resume text cleaning utilities.

Preserves meaningful line breaks, paragraph boundaries, numbers, dates,
emails, and technical terms while normalizing common OCR and whitespace noise.
"""

from __future__ import annotations

import re

# Common OCR bullet characters mapped to a single consistent ASCII bullet.
_BULLET_PREFIX_RE = re.compile(r"^[\u2022\u2023\u25e6\u2043\u2219\u25aa\u25cf\u00b7\*]\s*")
_MULTIPLE_SPACES_RE = re.compile(r"[ \t\f\v]+")
_EXCESS_BLANK_LINES_RE = re.compile(r"\n{3,}")


def clean_resume_text(raw_text: str) -> str:
    """Return a cleaned copy of ``raw_text`` without modifying the original.

    Steps applied:
    1. Normalize Windows (CRLF) and legacy Mac (CR) line endings to LF.
    2. Strip trailing/leading whitespace on each line and collapse repeated spaces/tabs.
    3. Normalize common OCR bullet symbols at the start of lines to ``"- "``.
    4. Collapse three or more consecutive blank lines into a single blank line.
    5. Strip outer leading/trailing blank lines.
    """
    normalized = raw_text.replace("\r\n", "\n").replace("\r", "\n")
    cleaned_lines: list[str] = []

    for line in normalized.split("\n"):
        collapsed = _MULTIPLE_SPACES_RE.sub(" ", line).strip()
        if collapsed:
            collapsed = _BULLET_PREFIX_RE.sub("- ", collapsed)
        cleaned_lines.append(collapsed)

    joined = "\n".join(cleaned_lines)
    joined = _EXCESS_BLANK_LINES_RE.sub("\n\n", joined)
    return joined.strip()
