"""Phase 1 verification tests: imports, Pydantic schemas, JSON Schemas, samples, and skills."""

from __future__ import annotations

import json
import sys
from pathlib import Path

import jsonschema
import pytest
from pydantic import ValidationError

REPO_ROOT = Path(__file__).resolve().parents[2]
BACKEND_DIR = REPO_ROOT / "backend"
CONTRACTS_DIR = REPO_ROOT / "contracts"
SAMPLES_DIR = REPO_ROOT / "samples"
SKILLS_FILE = BACKEND_DIR / "data" / "skills.json"

if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.config import Settings  # noqa: E402
from app.main import app  # noqa: E402
from app.schemas import (  # noqa: E402
    Candidate,
    MatchResult,
    ParsedJob,
)


def _load_json(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def test_backend_modules_and_app_import() -> None:
    assert app.title == "Intelligent Talent Screening Platform API"
    settings = Settings()
    assert settings.api_prefix == "/api"


def test_candidate_samples_validate_with_pydantic_and_jsonschema() -> None:
    schema = _load_json(CONTRACTS_DIR / "candidate.schema.json")
    for name in ("sample_candidate.json", "sample_candidate_2.json"):
        data = _load_json(SAMPLES_DIR / name)
        jsonschema.validate(instance=data, schema=schema)
        model = Candidate.model_validate(data)
        assert model.schema_version == "0.1"
        assert model.candidate_id == data["candidate_id"]


def test_job_samples_validate_with_pydantic_and_jsonschema() -> None:
    schema = _load_json(CONTRACTS_DIR / "job.schema.json")
    for name in ("sample_job.json", "sample_job_2.json"):
        data = _load_json(SAMPLES_DIR / name)
        jsonschema.validate(instance=data, schema=schema)
        model = ParsedJob.model_validate(data)
        assert model.schema_version == "0.1"
        assert model.job_id == data["job_id"]


def test_match_result_sample_validates_and_allows_null_scores() -> None:
    schema = _load_json(CONTRACTS_DIR / "match_result.schema.json")
    data = _load_json(SAMPLES_DIR / "sample_match_result.json")
    jsonschema.validate(instance=data, schema=schema)
    model = MatchResult.model_validate(data)
    assert model.scores.experience is None
    assert model.is_mock is True
    assert model.status == "new"


def test_optional_fields_default_cleanly() -> None:
    candidate = Candidate.model_validate({"candidate_id": "c_min"})
    assert candidate.contact.name is None
    assert candidate.total_experience_months is None
    assert candidate.skills == []
    assert candidate.experience == []
    assert candidate.education == []

    job = ParsedJob.model_validate({"job_id": "j_min", "title": "Intern"})
    assert job.min_experience_months is None
    assert job.required_skills == []


def test_invalid_payloads_are_rejected() -> None:
    with pytest.raises(ValidationError):
        Candidate.model_validate({"candidate_id": "", "total_experience_months": -1})

    with pytest.raises(ValidationError):
        ParsedJob.model_validate({"job_id": "j_bad"})  # missing title

    with pytest.raises(ValidationError):
        MatchResult.model_validate(
            {
                "job_id": "j_001",
                "candidate_id": "c_001",
                "overall_score": 150,  # out of range
                "status": "unknown",  # invalid enum
            }
        )

    with pytest.raises(ValidationError):
        Candidate.model_validate({"candidate_id": "c_extra", "unexpected": True})


def test_skill_dictionary_structure_is_valid() -> None:
    data = _load_json(SKILLS_FILE)
    assert isinstance(data, dict)
    expected_categories = {
        "programming_languages",
        "frontend_development",
        "backend_development",
        "databases",
        "cloud",
        "devops",
        "ai_and_machine_learning",
        "data_science",
        "operating_systems",
        "version_control",
        "software_testing",
    }
    assert expected_categories.issubset(data.keys())
    for category, skills in data.items():
        assert isinstance(skills, dict), f"{category} must map skill name to aliases"
        for canonical, aliases in skills.items():
            assert isinstance(canonical, str) and canonical
            assert isinstance(aliases, list) and all(isinstance(a, str) and a for a in aliases)
    # Guard against ambiguous single-letter auto-normalization
    all_keys = {k for group in data.values() for k in group}
    assert "C" not in all_keys
    assert "R" not in all_keys


def test_env_example_contains_placeholders_only() -> None:
    env_example = (BACKEND_DIR / ".env.example").read_text(encoding="utf-8")
    for key in ("DATABASE_URL=", "APP_ENV=", "DEBUG=", "API_PREFIX="):
        assert key in env_example
    assert "CHANGE_ME" in env_example
