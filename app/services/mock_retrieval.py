"""
Mock retrieval: keyword-overlap scoring.

Used when DEMO_MODE=true (or sentence-transformers isn't installed), so
RAG retrieval works with zero model downloads. Scores each chunk by token
overlap with the query, weighted by inverse document frequency across all
chunks (a simplified TF-IDF-style score) - this is good enough to reliably
surface the right policy paragraph for clearly-worded queries without
needing real embeddings, while still meaningfully distinguishing relevant
from irrelevant chunks (unlike plain substring matching).
"""

import math
import re
from collections import Counter

_STOPWORDS = {
    "a", "an", "the", "is", "are", "was", "were", "be", "been", "being",
    "i", "you", "he", "she", "it", "we", "they", "me", "my", "your", "his",
    "her", "its", "our", "their", "this", "that", "these", "those",
    "and", "or", "but", "if", "do", "does", "did", "to", "of", "in", "on",
    "for", "with", "as", "at", "by", "from", "about", "can", "could",
    "will", "would", "should", "may", "might", "have", "has", "had",
    "not", "no", "so", "what", "how", "when", "where", "why", "who",
    "into", "onto", "than", "rather", "someone", "something",
    "cannot", "didn", "wasn", "isn", "doesn", "wouldn", "couldn", "won",
}

# Small, deliberate synonym map for words whose support-chat phrasing
# commonly differs from the policy document's wording (e.g. customers say
# "log in" / "logged in", policy documents say "login"). Kept tiny and
# hand-picked rather than using a real stemmer, since a naive
# suffix-stripper (tested and reverted) caused more mismatches than it
# fixed - e.g. "refunds" -> "refund" is fine, but "logged" -> "logg" or
# "log" colliding with unrelated chunks is not.
_SYNONYMS = {
    "logged": "login",
    "log": "login",
    "signin": "login",
    "sign": "login",
}


def _normalize(word: str) -> str:
    return _SYNONYMS.get(word, word)


def _tokenize(text: str) -> list[str]:
    words = re.findall(r"[a-z0-9]+", text.lower())
    return [_normalize(w) for w in words if w not in _STOPWORDS and len(w) > 1]


def _build_idf(all_chunk_tokens: list[list[str]]) -> dict[str, float]:
    """Inverse document frequency across all chunks: rarer words score higher."""
    n_chunks = len(all_chunk_tokens)
    doc_freq: Counter = Counter()
    for tokens in all_chunk_tokens:
        for token in set(tokens):
            doc_freq[token] += 1

    idf = {}
    for token, freq in doc_freq.items():
        # +1 smoothing avoids divide-by-zero and keeps scores finite for
        # words that appear in every chunk.
        idf[token] = math.log((n_chunks + 1) / (freq + 1)) + 1
    return idf


def score_chunks(query: str, chunks: list[dict]) -> list[tuple[dict, float]]:
    """Score each chunk against the query using weighted keyword overlap.

    `chunks` is a list of dicts with at least a "text" key. Returns a list
    of (chunk, score) tuples sorted by score descending. Score is
    normalized to roughly 0-1 by dividing by the query's own token weight,
    so it lines up with the same RETRIEVAL_MIN_SCORE threshold used by the
    real embedding path.
    """
    query_tokens = _tokenize(query)
    if not query_tokens:
        return [(chunk, 0.0) for chunk in chunks]

    all_chunk_tokens = [_tokenize(chunk["text"]) for chunk in chunks]
    idf = _build_idf(all_chunk_tokens)

    query_weight = sum(idf.get(t, 1.0) for t in set(query_tokens))
    if query_weight == 0:
        query_weight = 1.0

    results = []
    for chunk, tokens in zip(chunks, all_chunk_tokens):
        token_set = set(tokens)
        overlap_weight = sum(idf.get(t, 1.0) for t in set(query_tokens) if t in token_set)
        score = overlap_weight / query_weight
        results.append((chunk, score))

    results.sort(key=lambda pair: pair[1], reverse=True)
    return results
