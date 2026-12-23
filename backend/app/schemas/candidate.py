"""Candidate parsing contract models (schema version 0.1)."""

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class CandidateContact(BaseModel):
    """Optional candidate contact information extracted from a resume.

    Note: Personal contact fields are intentionally excluded from matching inputs.
    """

    model_config = ConfigDict(extra="forbid")

    name: str | None = Field(default=None, min_length=1)
    email: str | None = Field(default=None, min_length=3)
    phone: str | None = Field(default=None, min_length=5)
    location: str | None = Field(default=None, min_length=1)
    linkedin: str | None = Field(default=None, min_length=5)
    github: str | None = Field(default=None, min_length=5)


class CandidateSkill(BaseModel):
    """A single normalized skill mention found in a candidate resume."""

    model_config = ConfigDict(extra="forbid")

    name: str = Field(..., min_length=1, description="Canonical skill name.")
    found_as: str = Field(..., min_length=1, description="Surface text matched in the resume.")
    section: str | None = Field(default=None, description="Resume section where the skill appeared.")


class CandidateExperience(BaseModel):
    """A structured work or internship experience entry."""

    model_config = ConfigDict(extra="forbid")

    title: str | None = Field(default=None, min_length=1)
    company: str | None = Field(default=None, min_length=1)
    start_date: str | None = Field(default=None, description="ISO-like date string (e.g., YYYY-MM).")
    end_date: str | None = Field(default=None, description="ISO-like date string or 'present'.")
    duration_months: int | None = Field(default=None, ge=0)
    description: str | None = None


class CandidateEducation(BaseModel):
    """A structured education entry extracted from a candidate resume."""

    model_config = ConfigDict(extra="forbid")

    degree: str | None = Field(default=None, min_length=1)
    field_of_study: str | None = Field(default=None, min_length=1)
    institution: str | None = Field(default=None, min_length=1)
    graduation_year: int | None = Field(default=None, ge=1950, le=2100)
    grade: str | None = None


class Candidate(BaseModel):
    """Shared candidate representation produced by the parsing pipeline (v0.1)."""

    model_config = ConfigDict(extra="forbid")

    schema_version: Literal["0.1"] = "0.1"
    candidate_id: str = Field(..., min_length=1)
    contact: CandidateContact = Field(default_factory=CandidateContact)
    skills: list[CandidateSkill] = Field(default_factory=list)
    experience: list[CandidateExperience] = Field(default_factory=list)
    education: list[CandidateEducation] = Field(default_factory=list)
    total_experience_months: int | None = Field(default=None, ge=0)
    sections: dict[str, str] = Field(default_factory=dict)
    warnings: list[str] = Field(default_factory=list)
