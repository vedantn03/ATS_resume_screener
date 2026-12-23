"""Dictionary-driven, section-aware skill extraction and normalization."""

from __future__ import annotations

import json
import re
from functools import lru_cache
from pathlib import Path

from ..schemas.candidate import CandidateSkill

try:
    from rapidfuzz import fuzz as _rapidfuzz_fuzz  # type: ignore[import-not-found]
except ImportError:
    _rapidfuzz_fuzz = None

DEFAULT_SKILLS_PATH = Path(__file__).resolve().parents[2] / "data" / "skills.json"

# Sections prioritized when assigning evidence for a deduplicated canonical skill.
_SECTION_PRIORITY = (
    "skills",
    "experience",
    "projects",
    "certifications",
    "summary",
    "education",
    "achievements",
    "header",
)

# Short terms that are ambiguous in lowercase prose and must not be fuzzy-matched
# or matched casually without explicit casing/word-boundary context.
_STRICT_EXACT_ALIASES = {"js", "ts", "py", "ai", "go", "rest", "css", "html", "sql"}


@lru_cache(maxsize=4)
def load_skill_dictionary(path: str | None = None) -> dict[str, list[str]]:
    """Flatten categorized skills.json into canonical_name -> [aliases]."""
    skills_path = Path(path) if path else DEFAULT_SKILLS_PATH
    raw: dict[str, dict[str, list[str]]] = json.loads(skills_path.read_text(encoding="utf-8"))
    flattened: dict[str, list[str]] = {}
    for _category, group in raw.items():
        for canonical, aliases in group.items():
            # Ensure canonical name itself is always checked alongside aliases.
            combined = list(dict.fromkeys([canonical, *aliases]))
            flattened[canonical] = combined
    return flattened


def _build_term_pattern(term: str) -> re.Pattern[str]:
    """Build a boundary-safe regex supporting symbols like C++, C#, and Node.js."""
    escaped = re.escape(term)
    return re.compile(rf"(?<![A-Za-z0-9]){escaped}(?![A-Za-z0-9])", re.IGNORECASE)


def _match_in_text(text: str, alias: str) -> str | None:
    """Return the matched surface text if alias appears cleanly in text."""
    alias_clean = alias.strip()
    if not alias_clean:
        return None
    pattern = _build_term_pattern(alias_clean)
    match = pattern.search(text)
    if not match:
        return None
    found = match.group(0)
    # For very short ambiguous aliases, avoid matching lowercase common words
    # when the term is e.g. "go" or "ai" in running prose.
    if alias_clean.lower() in {"go", "ai"} and found.islower():
        return None
    return found


def _fuzzy_match_token(token: str, canonical_terms: list[str], threshold: int = 92) -> tuple[str, str] | None:
    """Conservative optional fuzzy match for obvious single-token typos (e.g. 'Postgress')."""
    if _rapidfuzz_fuzz is None or len(token) < 6 or not token.isalpha():
        return None
    best_score = 0.0
    best_canonical: str | None = None
    for canonical in canonical_terms:
        if len(canonical) < 6 or " " in canonical:
            continue
        score = float(_rapidfuzz_fuzz.ratio(token.lower(), canonical.lower()))
        if score > best_score:
            best_score = score
            best_canonical = canonical
    if best_canonical and best_score >= threshold:
        return best_canonical, token
    return None


def extract_skills(
    cleaned_text: str,
    sections: dict[str, str],
    skills_path: str | None = None,
) -> list[CandidateSkill]:
    """Extract and normalize unique canonical skills with section evidence."""
    skill_dict = load_skill_dictionary(skills_path)
    found_by_canonical: dict[str, CandidateSkill] = {}

    # Order sections so primary skill/experience sections win evidence attribution.
    ordered_sections: list[tuple[str, str]] = []
    seen_keys: set[str] = set()
    for key in _SECTION_PRIORITY:
        if key in sections:
            ordered_sections.append((key, sections[key]))
            seen_keys.add(key)
    for key, content in sections.items():
        if key not in seen_keys:
            ordered_sections.append((key, content))
    if not ordered_sections and cleaned_text.strip():
        ordered_sections.append(("full_text", cleaned_text))

    for section_name, section_text in ordered_sections:
        for canonical, aliases in skill_dict.items():
            if canonical in found_by_canonical:
                continue
            for alias in aliases:
                surface = _match_in_text(section_text, alias)
                if surface is not None:
                    found_by_canonical[canonical] = CandidateSkill(
                        name=canonical,
                        found_as=surface,
                        section=section_name,
                    )
                    break

    # Conservative fuzzy pass only if RapidFuzz is available and only in skills section.
    if _rapidfuzz_fuzz is not None and "skills" in sections:
        canonical_list = list(skill_dict.keys())
        for token in re.findall(r"[A-Za-z]{6,}", sections["skills"]):
            result = _fuzzy_match_token(token, canonical_list)
            if result is not None:
                canonical, surface = result
                if canonical not in found_by_canonical:
                    found_by_canonical[canonical] = CandidateSkill(
                        name=canonical,
                        found_as=surface,
                        section="skills",
                    )

    return list(found_by_canonical.values())
