"""Pure-Python TF-IDF vectorizer and cosine similarity baseline.

Runs strictly on the Python standard library with zero heavy dependencies,
deterministic tokenization preserving technical terms (e.g. c++, c#, .net,
node.js, ci/cd), smoothed IDF, L2 normalization, and safe zero-vector handling.
"""

from __future__ import annotations

import math
import re
from collections import Counter
from typing import Mapping, Sequence

# Preserves tech symbols like c++, c#, .net, node.js, ci/cd, scikit-learn.
_TOKEN_RE = re.compile(
    r"(?:"
    r"\.[a-z][a-z0-9+#.-]*|"          # .net, .js
    r"[a-z]+(?:[+#]{1,2})|"            # c++, c#, f#
    r"[a-z0-9]+(?:[./\-][a-z0-9]+)+|"  # node.js, ci/cd, scikit-learn
    r"[a-z0-9]+"
    r")",
    re.IGNORECASE,
)

# Conservative English function-word list (deliberately excludes 'c', 'r', 'go').
STOPWORDS: frozenset[str] = frozenset(
    {
        "a",
        "an",
        "and",
        "are",
        "as",
        "at",
        "be",
        "been",
        "but",
        "by",
        "for",
        "from",
        "had",
        "has",
        "have",
        "in",
        "into",
        "is",
        "it",
        "its",
        "of",
        "on",
        "or",
        "that",
        "the",
        "their",
        "then",
        "there",
        "these",
        "this",
        "to",
        "was",
        "were",
        "will",
        "with",
        "you",
        "your",
    }
)


def tokenize(text: str) -> list[str]:
    """Tokenize text preserving technical tokens and dropping basic stopwords."""
    if not isinstance(text, str) or not text:
        return []
    tokens: list[str] = []
    for match in _TOKEN_RE.finditer(text.casefold()):
        tok = match.group(0).strip(".-/")
        if not tok or tok in STOPWORDS:
            continue
        # Restore leading dot for '.net' (stripped above).
        if match.group(0).startswith(".") and match.group(0) == ".net":
            tok = ".net"
        tokens.append(tok)
    return tokens


def build_tfidf_vectors(documents: Sequence[str]) -> list[dict[str, float]]:
    """Compute smoothed, L2-normalized TF-IDF sparse vectors for `documents`.

    Uses scikit-learn's smooth IDF formula: log((1 + N) / (1 + df)) + 1.0.
    Empty or stopword-only documents produce empty dicts `{}`.
    """
    n_docs = len(documents)
    if n_docs == 0:
        return []

    term_counts: list[Counter[str]] = [Counter(tokenize(doc)) for doc in documents]
    df: Counter[str] = Counter()
    for counts in term_counts:
        for term in counts:
            df[term] += 1

    idf: dict[str, float] = {
        term: math.log((1.0 + n_docs) / (1.0 + freq)) + 1.0
        for term, freq in df.items()
    }

    vectors: list[dict[str, float]] = []
    for counts in term_counts:
        if not counts:
            vectors.append({})
            continue
        raw = {term: float(tf) * idf[term] for term, tf in counts.items()}
        norm = math.sqrt(sum(v * v for v in raw.values()))
        if norm == 0.0:
            vectors.append({})
        else:
            vectors.append({term: v / norm for term, v in raw.items()})
    return vectors


def cosine_similarity(vec_a: Mapping[str, float], vec_b: Mapping[str, float]) -> float:
    """Compute cosine similarity between two sparse vectors, safely clamped to [0, 1]."""
    if not vec_a or not vec_b:
        return 0.0
    # Iterate over the smaller dict for speed.
    if len(vec_a) > len(vec_b):
        vec_a, vec_b = vec_b, vec_a
    dot = sum(val * vec_b.get(term, 0.0) for term, val in vec_a.items())
    norm_a = math.sqrt(sum(val * val for val in vec_a.values()))
    norm_b = math.sqrt(sum(val * val for val in vec_b.values()))
    if norm_a == 0.0 or norm_b == 0.0:
        return 0.0
    sim = dot / (norm_a * norm_b)
    return max(0.0, min(1.0, sim))


def score_documents(query_text: str, candidate_texts: Sequence[str]) -> list[float]:
    """Return TF-IDF cosine similarity in [0, 1] for each candidate against query."""
    if not candidate_texts:
        return []
    vectors = build_tfidf_vectors([query_text, *candidate_texts])
    query_vec = vectors[0]
    return [cosine_similarity(query_vec, cand_vec) for cand_vec in vectors[1:]]


def chunk_similarity_matrix(
    queries: Sequence[str], chunks: Sequence[str]
) -> list[list[float]]:
    """Compute [len(queries) x len(chunks)] TF-IDF cosine similarity matrix.

    Fits IDF strictly over `[*queries, *chunks]` so each candidate's semantic
    fallback score is independent of other candidates in the batch.
    """
    if not queries or not chunks:
        return [[0.0 for _ in chunks] for _ in queries]
    vectors = build_tfidf_vectors([*queries, *chunks])
    q_vecs = vectors[: len(queries)]
    c_vecs = vectors[len(queries) :]
    return [
        [cosine_similarity(qv, cv) for cv in c_vecs]
        for qv in q_vecs
    ]
