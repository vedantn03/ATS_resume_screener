"""Service layer for resume text analysis and Phase 3 information extraction.

Coordinates validation, cleaning, section detection, contact/skill/education/
experience extraction, overlap-safe total experience calculation, and Candidate
v0.1 response assembly without database persistence.
"""

from __future__ import annotations

from uuid import uuid4

from ..config import settings
from ..parsing.cleaning import clean_resume_text
from ..parsing.contacts import extract_contact
from ..parsing.education import extract_education
from ..parsing.experience import extract_experience
from ..parsing.sections import detect_sections
from ..parsing.skills import extract_skills
from ..schemas.candidate import Candidate


class ResumeAnalysisError(Exception):
    """Domain error mapped to a stable HTTP status and error code."""

    def __init__(self, message: str, code: str, status_code: int) -> None:
        super().__init__(message)
        self.message = message
        self.code = code
        self.status_code = status_code


def analyze_resume_text(raw_text: str) -> Candidate:
    """Validate, clean, segment, extract fields, and build a Candidate v0.1 payload."""
    if not isinstance(raw_text, str):
        raise ResumeAnalysisError(
            message="resumeText must be a string.",
            code="INVALID_INPUT",
            status_code=400,
        )

    # Preserve original text separately from cleaned text.
    original_text = raw_text

    if not original_text.strip():
        raise ResumeAnalysisError(
            message="Resume text cannot be empty or whitespace only.",
            code="EMPTY_TEXT",
            status_code=400,
        )

    if len(original_text) > settings.max_resume_text_length:
        raise ResumeAnalysisError(
            message=(
                f"Resume text exceeds the maximum allowed size of "
                f"{settings.max_resume_text_length} characters."
            ),
            code="TEXT_TOO_LARGE",
            status_code=413,
        )

    cleaned_text = clean_resume_text(original_text)
    sections = detect_sections(cleaned_text)

    contact = extract_contact(cleaned_text, sections)
    skills = extract_skills(cleaned_text, sections)
    education = extract_education(sections)
    experience, total_experience_months, exp_warnings = extract_experience(sections)

    warnings: list[str] = list(exp_warnings)
    if not sections:
        warnings.append("No standard resume sections were detected.")
    if not any(
        [contact.name, contact.email, contact.phone, contact.linkedin, contact.github]
    ):
        warnings.append("Contact details could not be reliably identified.")
    if not skills:
        warnings.append("No technical skills from the controlled dictionary were detected.")
    if not education:
        warnings.append("Education details could not be reliably identified.")
    elif any(ed.graduation_year is None for ed in education):
        warnings.append("One or more education entries are missing a graduation year.")
    if experience and total_experience_months is None:
        warnings.append("Total experience duration could not be calculated reliably.")

    return Candidate(
        schema_version="0.1",
        candidate_id=f"tmp-{uuid4().hex[:12]}",
        contact=contact,
        skills=skills,
        experience=experience,
        education=education,
        total_experience_months=total_experience_months,
        sections=sections,
        warnings=warnings,
    )
