"""Job description contract model (schema version 0.1)."""

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class ParsedJob(BaseModel):
    """Shared job description representation consumed by the matching module (v0.1)."""

    model_config = ConfigDict(extra="forbid")

    schema_version: Literal["0.1"] = "0.1"
    job_id: str = Field(..., min_length=1)
    title: str = Field(..., min_length=1)
    required_skills: list[str] = Field(default_factory=list)
    preferred_skills: list[str] = Field(default_factory=list)
    min_experience_months: int | None = Field(default=None, ge=0)
    education: list[str] = Field(default_factory=list)
    raw_text: str = Field(default="")
