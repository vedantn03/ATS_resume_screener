# Matching Module (`matching/`)

Member 3's implementation of AI semantic matching, skill/experience/education scoring, privacy sanitization, deterministic ranking, and evaluation metrics for the ATS Resume Screener project.

All code, samples, and tests are contained strictly inside `matching/`. No database, API server, or frontend code lives here.

## Setup & How to Run

Run all commands below from the project root folder (`d:\Projects\ATS Resume screener`).

### 1. Prerequisites & Installation

- **Python 3.10+** (verified on Python **3.13.12**).
- **Zero-dependency core:** `match`, `match_tfidf_baseline`, `privacy`, `skills`, `fit`, `tfidf`, `scoring`, and `evaluation` run strictly on the Python standard library. You do **not** need to install any third-party packages to run matching with `semantic_mode="tfidf"` or the honest TF-IDF fallback in `semantic_mode="auto"`.
- **Full dependencies (Sentence-BERT + tests):** `matching/requirements.txt` lists:
  - `sentence-transformers>=3.0.0`, `torch>=2.2.0`, `transformers>=4.40.0`, `numpy>=1.26.0` (for `all-MiniLM-L6-v2` embeddings)
  - `pytest>=8.0.0` (for the test suite)

  Install them (optionally inside a virtual environment) with:

  ```powershell
  python -m pip install -r matching/requirements.txt
  ```

  If you only want to run tests without downloading PyTorch / Sentence-Transformers:

  ```powershell
  python -m pip install pytest>=8.0.0
  ```

- **Model caching (`all-MiniLM-L6-v2`):**
  - By default, `match()` calls `SentenceTransformer("all-MiniLM-L6-v2", local_files_only=True)` so offline runs never hang trying to reach the internet.
  - On a **new machine with internet access**, you can pre-download and cache the weights once:

    ```powershell
    python -c "from sentence_transformers import SentenceTransformer; SentenceTransformer('all-MiniLM-L6-v2')"
    ```

    Alternatively, pass `local_files_only=False` to `match()` on a machine with internet access.
  - `matching/semantic.py` automatically sets `USE_TF=0` and `TRANSFORMERS_NO_TF=1` via `os.environ.setdefault(...)` before importing `sentence_transformers`. This uses PyTorch only and avoids unused TensorFlow/Keras initialization (including `.keras/keras.json` permission errors in restricted environments).
 
### 2. Run on the Included Synthetic Samples

Run the hybrid matcher (`match()` in default `semantic_mode="auto"`, which uses local `all-MiniLM-L6-v2` when cached and honestly falls back to TF-IDF otherwise):

```powershell
python -c "import json; from matching import match; job = json.load(open('matching/samples/sample_job.json', encoding='utf-8')); cands = json.load(open('matching/samples/sample_candidates.json', encoding='utf-8'))['candidates']; print(json.dumps(match(job, cands), indent=2))"
```

Run the pure TF-IDF + cosine similarity baseline (`match_tfidf_baseline()`):

```powershell
python -c "import json; from matching import match_tfidf_baseline; job = json.load(open('matching/samples/sample_job.json', encoding='utf-8')); cands = json.load(open('matching/samples/sample_candidates.json', encoding='utf-8'))['candidates']; print(json.dumps(match_tfidf_baseline(job, cands), indent=2))"
```

Run explicitly with `semantic_mode="tfidf"` (no ML packages or model weights needed) or `semantic_mode="sbert"` (requires local `all-MiniLM-L6-v2`; otherwise sets `scores["semantic"] = null` and rescales remaining weights):

```powershell
python -c "import json; from matching import match; job = json.load(open('matching/samples/sample_job.json', encoding='utf-8')); cands = json.load(open('matching/samples/sample_candidates.json', encoding='utf-8'))['candidates']; print(json.dumps([{ 'rank': r['rank'], 'candidate_id': r['candidate_id'], 'overall_score': r['overall_score'], 'semantic_backend': r['details']['semantic_backend'] } for r in match(job, cands, semantic_mode='tfidf')], indent=2))"
```

```powershell
python -c "import json; from matching import match; job = json.load(open('matching/samples/sample_job.json', encoding='utf-8')); cands = json.load(open('matching/samples/sample_candidates.json', encoding='utf-8'))['candidates']; print(json.dumps([{ 'rank': r['rank'], 'candidate_id': r['candidate_id'], 'overall_score': r['overall_score'], 'semantic_backend': r['details']['semantic_backend'] } for r in match(job, cands, semantic_mode='sbert')], indent=2))"
```

Always check `result["details"]["semantic_backend"]` to see which backend actually ran:

| `details["semantic_backend"]` | Meaning |
| --- | --- |
| `"sentence_transformers"` | Local `all-MiniLM-L6-v2` Sentence-BERT ran |
| `"tfidf"` | Caller explicitly chose `semantic_mode="tfidf"` |
| `"tfidf_fallback"` | `"auto"` mode fell back to TF-IDF because Sentence-BERT was unavailable (see `details["warnings"]`) |
| `"tfidf_baseline"` | Result came from `match_tfidf_baseline()` |
| `"unavailable"` | `"sbert"` mode could not load Sentence-BERT; `scores["semantic"]` is `null` and active weights were rescaled |
| `"not_applicable"` | Job had no title, skills, or `raw_text` for semantic matching |

### 3. Run with Your Own Data

Pass a Section 11 `job` dict and list of parsed `candidates` dicts (see `matching/samples/` for fuller examples):

```powershell
python -c "import json; from matching import match; job = {'job_id': 'j_001', 'title': 'Backend Intern', 'required_skills': ['Python', 'SQL'], 'preferred_skills': ['Docker'], 'min_experience_months': 0, 'education': ['B.Tech'], 'raw_text': 'Build REST APIs in Python and SQL.'}; candidates = [{'schema_version': '0.1', 'candidate_id': 'c_001', 'skills': [{'name': 'Python', 'found_as': 'py'}], 'experience': [{'title': 'Intern', 'start': '2026-06', 'end': '2026-08', 'description': 'Built an API in Python.'}], 'education': [{'degree': 'B.Tech', 'field': 'Computer Science'}], 'sections': {'projects': 'REST API with Python'}}]; print(json.dumps(match(job, candidates, semantic_mode='tfidf'), indent=2))"
```

### 4. Run the Evaluation Metrics Utility

Once you have **real human-rated** relevance judgments, use `matching/evaluation.py` to score and compare ranking methods (example below uses inline placeholder ratings strictly to demonstrate the API — synthetic fixtures are **not** real evaluation benchmarks):

```powershell
python -c "import json; from matching import compare_methods, match, match_tfidf_baseline, ndcg_at_k, precision_at_k, spearman_correlation; print('P@2:', precision_at_k(['a', 'b', 'c'], {'a', 'c'}, 2)); print('NDCG@2:', round(ndcg_at_k(['a', 'b'], {'a': 3, 'b': 1}, 2), 4)); print('Spearman:', round(spearman_correlation([1, 2, 3], [10, 20, 30]), 4)); dataset = [{'job': {'job_id': 'j_demo', 'title': 'Backend Dev', 'required_skills': ['Python', 'SQL'], 'min_experience_months': 0}, 'candidates': [{'candidate_id': 'c1', 'skills': ['Python', 'SQL'], 'sections': {'projects': 'Python SQL backend'}}, {'candidate_id': 'c2', 'skills': ['Python'], 'sections': {'projects': 'Python scripts'}}], 'relevance_scores': {'c1': 3, 'c2': 1}}]; print(json.dumps(compare_methods({'hybrid_tfidf': lambda j, cs: match(j, cs, semantic_mode='tfidf'), 'tfidf_baseline': match_tfidf_baseline}, dataset, k=2), indent=2))"
```

### 5. Run the Test Suite

```powershell
python -m pytest matching/tests -v
```

To run without creating `.pytest_cache/` at the repository root:

```powershell
python -m pytest -p no:cacheprovider matching/tests -v
```

Note: tests that exercise Sentence-BERT inference run only if `all-MiniLM-L6-v2` is loadable locally; fallback tests explicitly simulate unavailability via monkeypatching so both paths are verified.

## Optional Keyword Arguments for `match()`

- `weights`: mapping over `{"skill", "semantic", "experience", "education"}` (default `0.40 / 0.30 / 0.20 / 0.10`)
- `preferred_weight`: weight assigned to `preferred_skills` when both required & preferred skills exist (default `0.20`, so required skills carry `80%`)
- `semantic_mode`: `"auto"` (default), `"sbert"`, or `"tfidf"`
- `model_name`: default `"all-MiniLM-L6-v2"`
- `local_files_only`: default `True` (prevents hanging on network downloads when offline)
- `scan_sections`: default `False` (matches parsed `candidate["skills"]` strictly to avoid prose false positives; set `True` to additionally scan free-text sections with safe boundary regexes)
- `reference_date`: optional `datetime.date` for deterministic parsing of `"present"`/`"current"` experience end dates
- `min_evidence_similarity`: optional float in `[0.0, 1.0]` filtering low-similarity noise from `evidence` / `evidence_details` (defaults: `0.30` for Sentence-BERT / custom encoders, `0.10` for TF-IDF and TF-IDF fallback; also supported on `match_tfidf_baseline()`)

## Section 11 Input/Output Contract (v0.1)

Every element returned by `match()` and `match_tfidf_baseline()` includes all Section 11 top-level keys:

- `job_id`, `candidate_id`, `rank` (1-based)
- `overall_score` (float in `[0, 100]` or `null` if all components are `null`)
- `scores`: `{"skill", "semantic", "experience", "education"}` (each `[0, 100]` or `null`)
- `matched_skills`, `missing_skills` (deduplicated canonical **required** skills)
- `evidence`: grounded `[{"requirement": str, "resume_text": str}, ...]` substrings from sanitized candidate text
- `status`: `"new"`
- `is_mock`: `false`

Additional transparency metadata (`semantic_backend`, `weights_used`, `preferred_matched_skills`, `preferred_missing_skills`, `skill_breakdown`, `experience_months_used`, `education_detail`, `evidence_details`, `warnings`) is placed under `details`.

## Scoring Rules & Edge Cases

- **Null component exclusion & weight rescaling**: Non-applicable components (`min_experience_months <= 0` or omitted, missing job `education`, no job skills, no job requirement text, or unavailable Sentence-BERT in `"sbert"` mode) are returned as `None` and excluded; active weights are rescaled to sum to `1.0`.
- **Skill matching**: Normalizes common tech aliases (`JS` -> `JavaScript`, `Postgres` -> `PostgreSQL`, `k8s` -> `Kubernetes`, `sklearn` -> `scikit-learn`, etc.) with safe boundary matching so `Java` != `JavaScript`, `SQL` != `NoSQL` / `PostgreSQL`, and `C` != `C++` / `C#` / `CSS`.
- **Experience fit**: Uses `total_experience_months` when provided and valid (`>= 0`); otherwise merges overlapping/adjacent date intervals from `experience[].start/end` before summing unique months.
- **Education fit**: Degree hierarchy (`high_school` < `diploma` < `bachelor` < `master` < `doctorate`). Higher or equal degrees satisfy lower requirements. Unrelated field with matching degree level receives `80.0`; unspecified candidate field receives `85.0`; lower degree receives `100.0 * cand_level / req_level`. `end_year` is never used (no age proxy penalty).
- **Privacy & Bias Safety**: `contact` and PII/demographic keys (`name`, `email`, `phone`, `links`, `address`, `gender`, `sex`, `age`, `dob`, `photo`, `marital_status`, `nationality`, `ethnicity`, `race`, `religion`, etc.) are stripped before scoring. Candidate name tokens (length >= 2, skipping short tech tokens like `Go`, `C`, `R`), emails, phones (including Indian landlines and sentence-end punctuation, while preserving 4-digit year ranges, versions, and IPv4 addresses), URLs, honorifics (preserving lowercase `"miss"`), and gendered pronouns/nouns (including curly-apostrophe possessives) are redacted with word-boundary regexes without altering technical words like `schema`, `management`, `branch`, or `React`. Inputs are never mutated.
- **Deterministic ranking**: Unrounded sort key `(-has_overall, -overall_raw, -skill_raw, -semantic_raw, candidate_id)`.

## Honest Semantic Backend & Fallback Handling

`matching/semantic.py` lazily loads `all-MiniLM-L6-v2` via `sentence-transformers` with `local_files_only=True` and sets `USE_TF=0` / `TRANSFORMERS_NO_TF=1` via `setdefault` to skip unused TensorFlow/Keras imports.

- **`semantic_mode="auto"`**: Uses Sentence-BERT when loadable locally (`details["semantic_backend"] = "sentence_transformers"`). If unavailable, falls back to pure-Python TF-IDF chunk-to-requirement cosine similarity with `details["semantic_backend"] = "tfidf_fallback"` and records a warning in `details["warnings"]`. TF-IDF is never disguised as Sentence-BERT.
- **`semantic_mode="sbert"`**: Requires Sentence-BERT; if unavailable, sets `scores["semantic"] = None`, rescales remaining weights, sets `details["semantic_backend"] = "unavailable"`, and logs a warning.
- **`semantic_mode="tfidf"`**: Explicitly runs TF-IDF chunk similarity (`details["semantic_backend"] = "tfidf"`).

## Limitations

- All files in `matching/samples/` are synthetic/invented placeholders.
- `matching/evaluation.py` implements `precision_at_k`, `ndcg_at_k`, `spearman_correlation` (with average-rank ties), and dual-rater agreement helpers, **without** fabricated benchmark numbers — real human-rated datasets are still required to report empirical ranking quality.
- Exact skill matching does not infer parent/child taxonomies (e.g., listing only `PostgreSQL` does not automatically count as listing `SQL`, though semantic matching captures their similarity).
- `sentence-transformers` is optional; if absent or offline without cached weights, `"auto"` mode degrades honestly to TF-IDF chunk similarity.
