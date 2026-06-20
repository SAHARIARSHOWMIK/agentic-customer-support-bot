"""
Real retrieval: local sentence-transformer embeddings + cosine similarity.

Used when DEMO_MODE=false. Requires `pip install sentence-transformers`
(downloads the model the first time it's used - no API key needed, runs
fully offline once downloaded).

Embeddings are computed once per chunk and cached on KnowledgeChunk.embedding
(a JSON list of floats) so re-running retrieval doesn't recompute them -
only chunks with embedding=None are re-embedded.
"""

from functools import lru_cache

from sqlalchemy.orm import Session

from app.config import settings
from app.models import KnowledgeChunk


@lru_cache(maxsize=1)
def _get_model():
    """Load the sentence-transformer model once per process."""
    from sentence_transformers import SentenceTransformer

    return SentenceTransformer(settings.embedding_model)


def ensure_embeddings(db: Session) -> int:
    """Compute and store embeddings for any chunk that doesn't have one yet.

    Returns the number of chunks newly embedded.
    """
    chunks = db.query(KnowledgeChunk).filter(KnowledgeChunk.embedding.is_(None)).all()
    if not chunks:
        return 0

    model = _get_model()
    texts = [chunk.text for chunk in chunks]
    vectors = model.encode(texts, normalize_embeddings=True)

    for chunk, vector in zip(chunks, vectors):
        chunk.embedding = vector.tolist()

    db.commit()
    return len(chunks)


def embed_query(query: str) -> list[float]:
    model = _get_model()
    vector = model.encode([query], normalize_embeddings=True)[0]
    return vector.tolist()


def cosine_similarity(vec_a: list[float], vec_b: list[float]) -> float:
    """Cosine similarity. Since both vectors are pre-normalized
    (normalize_embeddings=True), this reduces to a dot product, but we
    compute it generally in case a caller passes in non-normalized vectors.
    """
    dot = sum(a * b for a, b in zip(vec_a, vec_b))
    norm_a = sum(a * a for a in vec_a) ** 0.5
    norm_b = sum(b * b for b in vec_b) ** 0.5
    if norm_a == 0 or norm_b == 0:
        return 0.0
    return dot / (norm_a * norm_b)


def score_chunks_real(db: Session, query: str, chunks: list[KnowledgeChunk]) -> list[tuple[KnowledgeChunk, float]]:
    """Score chunks against a query using real embeddings + cosine similarity.

    Ensures all chunks have embeddings first (computing any missing ones),
    then embeds the query and ranks every chunk by similarity.
    """
    ensure_embeddings(db)

    query_vector = embed_query(query)

    results = []
    for chunk in chunks:
        if not chunk.embedding:
            continue  # shouldn't happen after ensure_embeddings, but stay safe
        score = cosine_similarity(query_vector, chunk.embedding)
        results.append((chunk, score))

    results.sort(key=lambda pair: pair[1], reverse=True)
    return results
