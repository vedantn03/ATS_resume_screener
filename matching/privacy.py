"""Privacy stripping and bias-safe text sanitization for candidate matching.

All PII fields (contact details, names, emails, phones, URLs, demographic keys)
and gendered language / honorifics are removed or redacted before any TF-IDF,
semantic scoring, or evidence extraction runs.
"""

from __future__ import annotations

import copy
import re
from typing import Any, Mapping, Sequence

# Top-level or nested keys stripped unconditionally before scoring.
PII_KEYS: frozenset[str] = frozenset(
    {
        "contact",
        "name",
        "full_name",
        "first_name",
        "last_name",
        "email",
        "phone",
        "mobile",
        "telephone",
        "links",
        "url",
        "urls",
        "linkedin",
        "github",
        "portfolio",
        "website",
        "address",
        "location",
        "city",
        "state",
        "zip",
        "postal_code",
        "gender",
        "sex",
        "age",
        "dob",
        "date_of_birth",
        "birth_date",
        "photo",
        "avatar",
        "image",
        "marital_status",
        "nationality",
        "ethnicity",
        "race",
        "religion",
        "pronouns",
    }
)

# Education year keys stripped during sanitization so graduation year cannot
# act as an age proxy. Institution names are excluded from semantic/TF-IDF text
# chunks inside `matching/semantic.py` (`extract_candidate_chunks`).
EDUCATION_EXCLUDED_KEYS: frozenset[str] = frozenset(
    {"end_year", "start_year", "graduation_year", "year"}
)

# Short tech terms/abbreviations never used as name-redaction tokens so a
# surname like 'Go' or short tech token never strips technical skills from prose.
_TECH_NAME_SKIP_TOKENS: frozenset[str] = frozenset(
    {
        "go",
        "c",
        "r",
        "js",
        "ts",
        "py",
        "ai",
        "ml",
        "dl",
        "cv",
        "ui",
        "ux",
        "qa",
        "ci",
        "cd",
        "db",
        "os",
        "ip",
        "io",
        "it",
        "cs",
        "se",
        "sql",
        "aws",
        "gcp",
        "api",
        "css",
        "php",
        "git",
        "vue",
        "net",
        "dev",
        "ops",
        "bi",
    }
)

_EMAIL_RE = re.compile(
    r"(?<![A-Za-z0-9._%+-])[A-Za-z0-9._%+-]+@(?:[A-Za-z0-9-]+\.)+[A-Za-z]{2,}(?![A-Za-z0-9_%+-]|\.[A-Za-z0-9])"
)

_URL_RE = re.compile(
    r"(?:https?://|www\.)[^\s)\]}>\"']+|\b(?:linkedin\.com|github\.com|gitlab\.com|twitter\.com|x\.com)/[^\s)\]}>\"']+",
    re.IGNORECASE,
)

# Conservative phone pattern: supports international country codes (+91, +1),
# 5+5 mobile formats (+91 98765 43210), US (415) 555-0199, and Indian landlines
# (080-12345678, 022-26543210). Allows trailing sentence punctuation (e.g. '.')
# while preserving versions (3.13.12), IPv4 addresses, and 4-digit year ranges.
_PHONE_RE = re.compile(
    r"(?<![A-Za-z0-9.])"
    r"(?:\+?\d{1,3}[\s.\-]+)?"
    r"(?:\(\d{2,5}\)[\s.\-]?|\d{2,5}[\s.\-])"
    r"\d{3,8}(?:[\s.\-]\d{3,5})?"
    r"(?![A-Za-z0-9]|\.\d)"
)
_LONG_DIGIT_PHONE_RE = re.compile(r"(?<![A-Za-z0-9.])\+?\d{10,15}(?![A-Za-z0-9]|\.\d)")
_YEAR_RANGE_RE = re.compile(r"^(?:19|20)\d{2}[\s\-/]+(?:19|20)\d{2}$")
_IPV4_RE = re.compile(r"^(\d{1,3})\.(\d{1,3})\.(\d{1,3})\.(\d{1,3})$")


def _phone_sub(match: re.Match[str]) -> str:
    raw = match.group(0)
    if _YEAR_RANGE_RE.match(raw):
        return raw
    ip_match = _IPV4_RE.match(raw)
    if ip_match and all(0 <= int(octet) <= 255 for octet in ip_match.groups()):
        return raw
    digits = sum(ch.isdigit() for ch in raw)
    return " " if digits >= 8 else raw

_HONORIFICS_RE = re.compile(
    r"(?<![A-Za-z0-9_])(?:mr|mrs|ms|mx|shri|smt)\.?(?![A-Za-z0-9_])",
    re.IGNORECASE,
)
# Match 'Miss' case-sensitively so lowercase 'miss' (e.g. 'cache miss rate') stays intact.
_HONORIFIC_MISS_RE = re.compile(r"(?<![A-Za-z0-9_])Miss\.?(?![A-Za-z0-9_])")

_GENDERED_TERMS_RE = re.compile(
    r"(?<![A-Za-z0-9_])"
    r"(?:he|she|him|her|his|hers|himself|herself|"
    r"male|female|man|woman|men|women|boy|girl|"
    r"gentleman|lady)(?:['\u2019]s)?"
    r"(?![A-Za-z0-9_])",
    re.IGNORECASE,
)

_MULTI_SPACE_RE = re.compile(r"[ \t]{2,}")
_SPACE_BEFORE_PUNCT_RE = re.compile(r"[ \t]+([,.;:!?])")
_SPACE_AFTER_OPEN_RE = re.compile(r"([(\[])[ \t]+")
_MULTI_NEWLINE_RE = re.compile(r"\n{3,}")


def extract_name_tokens(candidate: Mapping[str, Any]) -> tuple[str, ...]:
    """Extract multi-character name tokens from candidate contact/name fields.

    Single-character initials (e.g. 'C', 'R', 'A') are deliberately skipped so
    they cannot erase technical tokens in resume text.
    """
    raw_names: list[str] = []
    contact = candidate.get("contact")
    if isinstance(contact, Mapping):
        name_val = contact.get("name")
        if isinstance(name_val, str):
            raw_names.append(name_val)
    top_name = candidate.get("name")
    if isinstance(top_name, str):
        raw_names.append(top_name)

    tokens: list[str] = []
    seen: set[str] = set()
    for raw in raw_names:
        for tok in re.split(r"[\s,.;:/\\|()\[\]{}]+", raw.strip()):
            cleaned = tok.strip("'-")
            if len(cleaned) < 2:
                continue
            key = cleaned.casefold()
            if key in _TECH_NAME_SKIP_TOKENS:
                continue
            if key not in seen:
                seen.add(key)
                tokens.append(cleaned)
    # Longest tokens first so multi-part names redact cleanly.
    tokens.sort(key=len, reverse=True)
    return tuple(tokens)


def _redact_name_tokens(text: str, name_tokens: Sequence[str]) -> str:
    result = text
    for tok in name_tokens:
        if len(tok) < 2 or tok.casefold() in _TECH_NAME_SKIP_TOKENS:
            continue
        pattern = re.compile(
            rf"(?<![A-Za-z0-9_]){re.escape(tok)}(?:['\u2019]s)?(?![A-Za-z0-9_])",
            re.IGNORECASE,
        )
        result = pattern.sub(" ", result)
    return result


def sanitize_text(text: str, name_tokens: Sequence[str] = ()) -> str:
    """Remove emails, URLs, phones, honorifics, gendered terms, and name tokens.

    Uses strict word-boundary regexes so technical terms like 'schema',
    'management', 'branch', or 'React' are never corrupted.
    """
    if not isinstance(text, str) or not text:
        return ""

    out = text
    out = _EMAIL_RE.sub(" ", out)
    out = _URL_RE.sub(" ", out)
    out = _PHONE_RE.sub(_phone_sub, out)
    out = _LONG_DIGIT_PHONE_RE.sub(" ", out)
    if name_tokens:
        out = _redact_name_tokens(out, name_tokens)
    out = _HONORIFICS_RE.sub(" ", out)
    out = _HONORIFIC_MISS_RE.sub(" ", out)
    out = _GENDERED_TERMS_RE.sub(" ", out)

    # Tidy spacing per line while preserving line breaks for downstream chunking.
    cleaned_lines: list[str] = []
    for line in out.replace("\r\n", "\n").replace("\r", "\n").split("\n"):
        line = _MULTI_SPACE_RE.sub(" ", line)
        line = _SPACE_BEFORE_PUNCT_RE.sub(r"\1", line)
        line = _SPACE_AFTER_OPEN_RE.sub(r"\1", line)
        cleaned_lines.append(line.strip())
    result = "\n".join(cleaned_lines)
    result = _MULTI_NEWLINE_RE.sub("\n\n", result).strip()
    return result


def _strip_pii_keys_recursive(value: Any, name_tokens: Sequence[str]) -> Any:
    if isinstance(value, Mapping):
        cleaned: dict[str, Any] = {}
        for k, v in value.items():
            if isinstance(k, str) and k.strip().casefold() in PII_KEYS:
                continue
            cleaned[k] = _strip_pii_keys_recursive(v, name_tokens)
        return cleaned
    if isinstance(value, list):
        return [_strip_pii_keys_recursive(item, name_tokens) for item in value]
    if isinstance(value, str):
        return sanitize_text(value, name_tokens)
    return copy.deepcopy(value)


def sanitize_candidate(candidate: Mapping[str, Any]) -> dict[str, Any]:
    """Return a non-mutated, PII-stripped, text-sanitized copy of a candidate."""
    if not isinstance(candidate, Mapping):
        raise TypeError(f"Expected candidate mapping, got {type(candidate).__name__}")

    name_tokens = extract_name_tokens(candidate)
    sanitized: dict[str, Any] = {}

    for key, val in candidate.items():
        if isinstance(key, str) and key.strip().casefold() in PII_KEYS:
            continue
        if key == "candidate_id":
            # Preserve identifier exactly so ranking & references remain intact.
            sanitized[key] = copy.deepcopy(val)
        elif key == "skills":
            # Preserve skill names/found_as intact (do not run gendered/name
            # redaction over structured skill labels such as 'Go' or 'R').
            sanitized[key] = _sanitize_skills_field(val)
        elif key == "education":
            sanitized[key] = _sanitize_education_field(val, name_tokens)
        elif key == "experience":
            sanitized[key] = _sanitize_experience_field(val, name_tokens)
        elif key == "sections":
            sanitized[key] = _sanitize_sections_field(val, name_tokens)
        elif key == "total_experience_months":
            sanitized[key] = copy.deepcopy(val)
        else:
            sanitized[key] = _strip_pii_keys_recursive(val, name_tokens)

    return sanitized


def _sanitize_skills_field(skills: Any) -> Any:
    if not isinstance(skills, list):
        return copy.deepcopy(skills)
    cleaned: list[Any] = []
    for item in skills:
        if isinstance(item, Mapping):
            entry = {
                k: copy.deepcopy(v)
                for k, v in item.items()
                if not (isinstance(k, str) and k.strip().casefold() in PII_KEYS)
            }
            cleaned.append(entry)
        elif isinstance(item, str):
            cleaned.append(item.strip())
    return cleaned


def _sanitize_education_field(education: Any, name_tokens: Sequence[str]) -> Any:
    if not isinstance(education, list):
        return copy.deepcopy(education)
    cleaned: list[Any] = []
    for item in education:
        if isinstance(item, Mapping):
            entry: dict[str, Any] = {}
            for k, v in item.items():
                if not isinstance(k, str):
                    entry[k] = _strip_pii_keys_recursive(v, name_tokens)
                    continue
                k_low = k.strip().casefold()
                if k_low in PII_KEYS or k_low in EDUCATION_EXCLUDED_KEYS:
                    continue
                entry[k] = _strip_pii_keys_recursive(v, name_tokens)
            cleaned.append(entry)
        elif isinstance(item, str):
            cleaned.append(sanitize_text(item, name_tokens))
    return cleaned


def _sanitize_experience_field(experience: Any, name_tokens: Sequence[str]) -> Any:
    if not isinstance(experience, list):
        return copy.deepcopy(experience)
    cleaned: list[Any] = []
    for item in experience:
        if isinstance(item, Mapping):
            entry: dict[str, Any] = {}
            for k, v in item.items():
                if isinstance(k, str) and k.strip().casefold() in PII_KEYS:
                    continue
                if k in {"start", "end"}:
                    entry[k] = copy.deepcopy(v)
                else:
                    entry[k] = _strip_pii_keys_recursive(v, name_tokens)
            cleaned.append(entry)
        elif isinstance(item, str):
            cleaned.append(sanitize_text(item, name_tokens))
    return cleaned


def _sanitize_sections_field(sections: Any, name_tokens: Sequence[str]) -> Any:
    if not isinstance(sections, Mapping):
        return _strip_pii_keys_recursive(sections, name_tokens)
    cleaned: dict[str, Any] = {}
    for k, v in sections.items():
        if isinstance(k, str) and k.strip().casefold() in PII_KEYS:
            continue
        cleaned[k] = _strip_pii_keys_recursive(v, name_tokens)
    return cleaned
