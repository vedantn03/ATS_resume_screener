"""Skill alias normalization, safe boundary matching, and skill scoring."""

from __future__ import annotations

import re
from typing import Any, Mapping, Sequence

# Maps normalized lowercase alias keys to canonical display names.
# Keep SQL distinct from NoSQL and PostgreSQL, Java distinct from JavaScript,
# and C distinct from C++ / C# to prevent false-positive skill matches.
SKILL_ALIASES: dict[str, str] = {
    "js": "JavaScript",
    "javascript": "JavaScript",
    "ecmascript": "JavaScript",
    "es6": "JavaScript",
    "ts": "TypeScript",
    "typescript": "TypeScript",
    "py": "Python",
    "python": "Python",
    "python3": "Python",
    "python 3": "Python",
    "java": "Java",
    "c": "C",
    "c++": "C++",
    "cpp": "C++",
    "c plus plus": "C++",
    "c#": "C#",
    "csharp": "C#",
    "c sharp": "C#",
    ".net": ".NET",
    "dotnet": ".NET",
    "go": "Go",
    "golang": "Go",
    "r": "R",
    "r language": "R",
    "rlang": "R",
    "rust": "Rust",
    "ruby": "Ruby",
    "php": "PHP",
    "kotlin": "Kotlin",
    "swift": "Swift",
    "scala": "Scala",
    "sql": "SQL",
    "nosql": "NoSQL",
    "postgres": "PostgreSQL",
    "postgresql": "PostgreSQL",
    "psql": "PostgreSQL",
    "mysql": "MySQL",
    "mssql": "SQL Server",
    "sql server": "SQL Server",
    "sqlite": "SQLite",
    "sqlite3": "SQLite",
    "mongodb": "MongoDB",
    "mongo": "MongoDB",
    "redis": "Redis",
    "k8s": "Kubernetes",
    "kubernetes": "Kubernetes",
    "docker": "Docker",
    "node": "Node.js",
    "nodejs": "Node.js",
    "node.js": "Node.js",
    "react": "React",
    "reactjs": "React",
    "react.js": "React",
    "vue": "Vue.js",
    "vuejs": "Vue.js",
    "vue.js": "Vue.js",
    "angular": "Angular",
    "angularjs": "Angular",
    "nextjs": "Next.js",
    "next.js": "Next.js",
    "express": "Express.js",
    "expressjs": "Express.js",
    "express.js": "Express.js",
    "fastapi": "FastAPI",
    "fast api": "FastAPI",
    "django": "Django",
    "flask": "Flask",
    "spring": "Spring",
    "spring boot": "Spring Boot",
    "springboot": "Spring Boot",
    "sklearn": "scikit-learn",
    "scikit-learn": "scikit-learn",
    "scikit learn": "scikit-learn",
    "ml": "Machine Learning",
    "machine learning": "Machine Learning",
    "dl": "Deep Learning",
    "deep learning": "Deep Learning",
    "nlp": "NLP",
    "natural language processing": "NLP",
    "cv": "Computer Vision",
    "computer vision": "Computer Vision",
    "tf": "TensorFlow",
    "tensorflow": "TensorFlow",
    "pytorch": "PyTorch",
    "torch": "PyTorch",
    "pandas": "Pandas",
    "numpy": "NumPy",
    "scipy": "SciPy",
    "matplotlib": "Matplotlib",
    "aws": "AWS",
    "amazon web services": "AWS",
    "gcp": "GCP",
    "google cloud": "GCP",
    "google cloud platform": "GCP",
    "azure": "Azure",
    "microsoft azure": "Azure",
    "git": "Git",
    "github": "GitHub",
    "gitlab": "GitLab",
    "ci/cd": "CI/CD",
    "cicd": "CI/CD",
    "ci cd": "CI/CD",
    "rest": "REST API",
    "rest api": "REST API",
    "rest apis": "REST API",
    "restful": "REST API",
    "restful api": "REST API",
    "restful apis": "REST API",
    "graphql": "GraphQL",
    "html": "HTML",
    "html5": "HTML",
    "css": "CSS",
    "css3": "CSS",
    "linux": "Linux",
    "terraform": "Terraform",
    "jenkins": "Jenkins",
    "pytest": "pytest",
    "jest": "Jest",
    "tableau": "Tableau",
    "power bi": "Power BI",
    "powerbi": "Power BI",
    "excel": "Excel",
    "ms excel": "Excel",
    "microsoft excel": "Excel",
    "apache spark": "Apache Spark",
    "pyspark": "PySpark",
}

# Build reverse lookup from canonical skill (casefolded) -> tuple of aliases.
_CANONICAL_TO_ALIASES: dict[str, set[str]] = {}
for _alias, _canon in SKILL_ALIASES.items():
    _CANONICAL_TO_ALIASES.setdefault(_canon.casefold(), set()).add(_alias)
    _CANONICAL_TO_ALIASES[_canon.casefold()].add(_canon.casefold())

# Short/ambiguous tokens require exact case when scanning unstructured prose.
_CASE_SENSITIVE_IN_PROSE: frozenset[str] = frozenset({"c", "r", "go", "cv", "ml", "dl", "tf", "py", "js", "ts"})

_WS_RE = re.compile(r"\s+")
_EDGE_PUNCT_RE = re.compile(r"^[\s,;:()\[\]{}\"'`]+|[\s,;:()\[\]{}\"'`]+$")


def normalize_skill_key(raw: str) -> str:
    """Lowercase, trim outer punctuation, and collapse whitespace."""
    if not isinstance(raw, str):
        return ""
    cleaned = _EDGE_PUNCT_RE.sub("", raw.strip())
    cleaned = _WS_RE.sub(" ", cleaned)
    return cleaned.casefold()


def normalize_skill(raw: str) -> str:
    """Map a raw skill string to its canonical display name."""
    if not isinstance(raw, str):
        return ""
    cleaned = _EDGE_PUNCT_RE.sub("", raw.strip())
    cleaned = _WS_RE.sub(" ", cleaned)
    if not cleaned:
        return ""
    key = cleaned.casefold()
    if key in SKILL_ALIASES:
        return SKILL_ALIASES[key]
    # Also try stripping a trailing period (e.g. "Python.") unless ".net".
    trimmed = key.rstrip(".")
    if trimmed in SKILL_ALIASES and trimmed != "":
        return SKILL_ALIASES[trimmed]
    # Normalize hyphen/underscore variants for known aliases (e.g. "node_js").
    spaced = key.replace("_", " ").replace("-", " ")
    spaced = _WS_RE.sub(" ", spaced).strip()
    if spaced in SKILL_ALIASES:
        return SKILL_ALIASES[spaced]
    return cleaned


def _dedupe_canonical(skills: Sequence[Any] | None) -> list[str]:
    if not skills:
        return []
    result: list[str] = []
    seen: set[str] = set()
    for item in skills:
        if not isinstance(item, str):
            continue
        canon = normalize_skill(item)
        if not canon:
            continue
        key = canon.casefold()
        if key not in seen:
            seen.add(key)
            result.append(canon)
    return result


def extract_candidate_skills(candidate: Mapping[str, Any]) -> list[str]:
    """Extract deduplicated canonical skill names from parsed `skills` field.

    Accepts dicts containing `name` and/or `found_as`, as well as plain strings.
    """
    raw_skills = candidate.get("skills")
    if not isinstance(raw_skills, list):
        return []

    found: list[str] = []
    seen: set[str] = set()

    def _add(val: Any) -> None:
        if not isinstance(val, str):
            return
        canon = normalize_skill(val)
        if not canon:
            return
        key = canon.casefold()
        if key not in seen:
            seen.add(key)
            found.append(canon)

    def _is_known_alias(val: str) -> bool:
        key = normalize_skill_key(val)
        if key in SKILL_ALIASES or key.rstrip(".") in SKILL_ALIASES:
            return True
        spaced = _WS_RE.sub(" ", key.replace("_", " ").replace("-", " ")).strip()
        return spaced in SKILL_ALIASES

    for entry in raw_skills:
        if isinstance(entry, str):
            _add(entry)
        elif isinstance(entry, Mapping):
            name_val = entry.get("name")
            found_as = entry.get("found_as")
            has_name = isinstance(name_val, str) and bool(name_val.strip())
            if has_name:
                _add(name_val)
            # Only ingest found_as when name is absent or found_as maps cleanly
            # to a known canonical alias (avoid polluting skills with free text).
            if isinstance(found_as, str) and found_as.strip():
                if not has_name or _is_known_alias(found_as):
                    _add(found_as)
    return found


def skill_in_text(skill_name: str, text: str) -> bool:
    """Return True if `skill_name` (or a known alias) appears safely in `text`.

    Boundary rules ensure:
    - 'Java' never matches 'JavaScript'
    - 'SQL' never matches 'NoSQL' or 'PostgreSQL'
    - 'C' never matches 'C++', 'C#', 'CSS', or words containing 'c'
    - Short/ambiguous aliases require uppercase in free-text prose
    """
    if not skill_name or not text:
        return False

    canon = normalize_skill(skill_name)
    canon_key = canon.casefold()
    aliases = _CANONICAL_TO_ALIASES.get(canon_key, {canon_key})

    for alias in aliases:
        if not alias:
            continue
        if alias in _CASE_SENSITIVE_IN_PROSE:
            # For single-letter/acronym short tokens match uppercase; 'go' matches 'Go'.
            literal = "Go" if alias == "go" else alias.upper()
            flags = 0
        else:
            literal = alias
            flags = re.IGNORECASE

        pattern = re.compile(
            rf"(?<![A-Za-z0-9_+#]){re.escape(literal)}(?![A-Za-z0-9_+#])",
            flags,
        )
        if pattern.search(text):
            return True
    return False


def _gather_candidate_free_text(candidate: Mapping[str, Any]) -> str:
    parts: list[str] = []
    sections = candidate.get("sections")
    if isinstance(sections, Mapping):
        for val in sections.values():
            if isinstance(val, str) and val.strip():
                parts.append(val)
    experience = candidate.get("experience")
    if isinstance(experience, list):
        for item in experience:
            if isinstance(item, Mapping):
                for fld in ("title", "description"):
                    val = item.get(fld)
                    if isinstance(val, str) and val.strip():
                        parts.append(val)
    return "\n".join(parts)


def compute_skill_score(
    job: Mapping[str, Any],
    candidate: Mapping[str, Any],
    *,
    preferred_weight: float = 0.20,
    scan_sections: bool = False,
) -> dict[str, Any]:
    """Compute required + preferred skill match score in [0, 100] (or None).

    By default matches strictly against the parsed `candidate["skills"]` list to
    avoid prose false positives. Set `scan_sections=True` to additionally check
    free-text sections and experience descriptions with safe boundary matching.
    """
    if not isinstance(preferred_weight, (int, float)) or isinstance(preferred_weight, bool):
        raise ValueError("preferred_weight must be a float in [0, 1).")
    if not (0.0 <= float(preferred_weight) < 1.0):
        raise ValueError("preferred_weight must satisfy 0.0 <= preferred_weight < 1.0.")
    pref_w = float(preferred_weight)

    required = _dedupe_canonical(job.get("required_skills"))
    required_keys = {s.casefold() for s in required}
    preferred_raw = _dedupe_canonical(job.get("preferred_skills"))
    # Avoid double-counting skills listed in both required and preferred.
    preferred = [s for s in preferred_raw if s.casefold() not in required_keys]

    candidate_skills = extract_candidate_skills(candidate)
    candidate_keys = {s.casefold() for s in candidate_skills}
    free_text = _gather_candidate_free_text(candidate) if scan_sections else ""

    def _matches(skill: str) -> bool:
        if skill.casefold() in candidate_keys:
            return True
        if scan_sections and free_text:
            return skill_in_text(skill, free_text)
        return False

    matched_req = [s for s in required if _matches(s)]
    missing_req = [s for s in required if s not in matched_req]
    matched_pref = [s for s in preferred if _matches(s)]
    missing_pref = [s for s in preferred if s not in matched_pref]

    req_score: float | None = (
        100.0 * len(matched_req) / len(required) if required else None
    )
    pref_score: float | None = (
        100.0 * len(matched_pref) / len(preferred) if preferred else None
    )

    if req_score is not None and pref_score is not None:
        req_w_used = 1.0 - pref_w
        pref_w_used = pref_w
        overall_score: float | None = req_w_used * req_score + pref_w_used * pref_score
    elif req_score is not None:
        req_w_used = 1.0
        pref_w_used = 0.0
        overall_score = req_score
    elif pref_score is not None:
        req_w_used = 0.0
        pref_w_used = 1.0
        overall_score = pref_score
    else:
        req_w_used = None
        pref_w_used = None
        overall_score = None

    return {
        "score": overall_score,
        "matched_skills": matched_req,
        "missing_skills": missing_req,
        "preferred_matched_skills": matched_pref,
        "preferred_missing_skills": missing_pref,
        "required_score": req_score,
        "preferred_score": pref_score,
        "required_weight_used": req_w_used,
        "preferred_weight_used": pref_w_used,
        "candidate_skills": candidate_skills,
        "scan_sections": bool(scan_sections),
    }
