"""Conservative contact information extraction for Candidate v0.1."""

from __future__ import annotations

import re

from ..schemas.candidate import CandidateContact

_EMAIL_RE = re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b")

# Supports Indian (+91 ...) and international formats with spaces, hyphens, or parentheses.
# Negative lookbehind/lookahead avoids matching years, IDs, or long numeric tokens.
_PHONE_RE = re.compile(
    r"(?<!\w)(?:\+?\d{1,3}[\s.-]?)?(?:\(?\d{2,5}\)?[\s.-]?)?\d{3,5}[\s.-]?\d{4,5}(?!\w)"
)

_LINKEDIN_RE = re.compile(
    r"(?:https?://)?(?:www\.)?linkedin\.com/in/[A-Za-z0-9\-_%]+/?",
    re.IGNORECASE,
)
_GITHUB_RE = re.compile(
    r"(?:https?://)?(?:www\.)?github\.com/[A-Za-z0-9\-_]+/?",
    re.IGNORECASE,
)

# Common non-name words that frequently appear in headers/titles/headings.
_NON_NAME_WORDS = {
    "resume",
    "curriculum",
    "vitae",
    "cv",
    "summary",
    "profile",
    "objective",
    "skills",
    "experience",
    "education",
    "projects",
    "engineer",
    "developer",
    "intern",
    "analyst",
    "manager",
    "architect",
    "student",
    "specialist",
    "consultant",
    "university",
    "institute",
    "college",
    "school",
    "technologies",
    "solutions",
    "systems",
    "labs",
    "india",
}

_LOCATION_RE = re.compile(
    r"\b([A-Z][a-z]+(?:\s+[A-Z][a-z]+)?,\s*(?:[A-Z][a-z]+(?:\s+[A-Z][a-z]+)?|[A-Z]{2}))\b"
)


def _extract_phone(text: str) -> str | None:
    """Return the first plausible phone number (10 to 13 digits)."""
    for match in _PHONE_RE.finditer(text):
        candidate = match.group(0).strip()
        digits = re.sub(r"\D", "", candidate)
        if 10 <= len(digits) <= 13:
            # Skip date-like sequences such as 2020-2024 or 01/02/2023.
            if re.fullmatch(r"(19|20)\d{2}[\s.-]?(19|20)\d{2}", candidate):
                continue
            return candidate
    return None


def _normalize_url(url: str) -> str:
    url = url.rstrip(".,;)")
    if not url.lower().startswith(("http://", "https://")):
        return f"https://{url}"
    return url


def _extract_name(header_text: str) -> str | None:
    """Conservatively pick a candidate name from the resume header."""
    for raw_line in header_text.split("\n")[:5]:
        line = raw_line.strip()
        if not line:
            continue
        if any(token in line.lower() for token in ("@", "http", "linkedin", "github", "|")):
            continue
        if any(ch.isdigit() for ch in line):
            continue
        words = line.split()
        if not (2 <= len(words) <= 4):
            continue
        if not all(re.fullmatch(r"[A-Za-z.'-]+", w) for w in words):
            continue
        if any(w.lower().strip(".") in _NON_NAME_WORDS for w in words):
            continue
        # Require capitalized words or ALL CAPS name.
        if all(w[0].isupper() for w in words):
            return line.title() if line.isupper() else line
    return None


def _extract_location(header_text: str) -> str | None:
    """Extract a City, State/Country pattern from the header/contact area."""
    for line in header_text.split("\n")[:6]:
        if "@" in line or "http" in line.lower():
            # Strip URLs/emails before checking for location tokens on the same line.
            line = _EMAIL_RE.sub(" ", line)
            line = _LINKEDIN_RE.sub(" ", line)
            line = _GITHUB_RE.sub(" ", line)
        match = _LOCATION_RE.search(line)
        if match:
            candidate = match.group(1).strip()
            if not any(w.lower() in {"b.tech", "m.tech", "python", "java"} for w in candidate.split()):
                return candidate
    return None


def extract_contact(cleaned_text: str, sections: dict[str, str]) -> CandidateContact:
    """Extract contact fields using the header section first, falling back to full text."""
    header = sections.get("header", "\n".join(cleaned_text.split("\n")[:8]))

    email_match = _EMAIL_RE.search(header) or _EMAIL_RE.search(cleaned_text)
    email = email_match.group(0) if email_match else None

    phone = _extract_phone(header) or _extract_phone(cleaned_text)

    linkedin_match = _LINKEDIN_RE.search(header) or _LINKEDIN_RE.search(cleaned_text)
    linkedin = _normalize_url(linkedin_match.group(0)) if linkedin_match else None

    github_match = _GITHUB_RE.search(header) or _GITHUB_RE.search(cleaned_text)
    github = _normalize_url(github_match.group(0)) if github_match else None

    name = _extract_name(header)
    location = _extract_location(header)

    return CandidateContact(
        name=name,
        email=email,
        phone=phone,
        location=location,
        linkedin=linkedin,
        github=github,
    )
