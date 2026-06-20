"""
Unified retrieval service.

This is what the rest of the system calls - app/services/mock_retrieval.py
and app/services/real_retrieval.py are the two interchangeable scoring
backends underneath it. The single important rule this service enforces:

    The AI should not answer policy questions from memory. It should
    answer using the knowledge base.

So the agent (Phase 5) and response generator (Phase 6) only ever see
chunks that came through retrieve(), never raw document dumps, and always
get told explicitly when retrieval came up empty (missing_info=True) so
they can escalate instead of guessing.
"""

from typing import Optional

from sqlalchemy.orm import Session

from app.config import settings
from app.models import KnowledgeChunk, RetrievalLog
from app.services.mock_retrieval import score_chunks


class RetrievedChunk:
    """A single retrieval result, normalized across both backends."""

    def __init__(self, document_id: int, document_title: str, document_category: str, chunk_text: str, score: float):
        self.document_id = document_id
        self.document_title = document_title
        self.document_category = document_category
        self.chunk_text = chunk_text
        self.score = score


def _score_with_mock(query: str, chunks: list[KnowledgeChunk]) -> list[tuple[KnowledgeChunk, float]]:
    """Score chunks with the mock keyword-overlap backend, preserving each
    chunk's identity (score_chunks operates on plain dicts and returns them
    re-sorted, so we tag each dict with its source chunk up front rather
    than trying to recover the mapping afterward by position).
    """
    tagged = [{"text": c.text, "_chunk": c} for c in chunks]
    scored = score_chunks(query, tagged)
    return [(scored_dict["_chunk"], score) for scored_dict, score in scored]


def retrieve(db: Session, query: str, top_k: Optional[int] = None) -> list[RetrievedChunk]:
    """Retrieve the top-k most relevant knowledge chunks for a query.

    Uses real embeddings when DEMO_MODE=false (and sentence-transformers
    is available), otherwise falls back to mock keyword-overlap scoring.
    Chunks scoring below settings.retrieval_min_score are excluded
    entirely - callers should treat an empty result as "no relevant
    policy found" (missing_info), not as "policy says nothing applies".
    """
    top_k = top_k or settings.retrieval_top_k

    chunks = db.query(KnowledgeChunk).all()
    if not chunks:
        return []

    if settings.demo_mode:
        scored_chunks = _score_with_mock(query, chunks)
    else:
        try:
            from app.services.real_retrieval import score_chunks_real

            scored_chunks = score_chunks_real(db, query, chunks)
        except ImportError:
            # sentence-transformers not installed - fall back to mock path
            # rather than crashing the whole request.
            scored_chunks = _score_with_mock(query, chunks)

    results = []
    for chunk, score in scored_chunks[:top_k]:
        if score < settings.retrieval_min_score:
            continue
        document = chunk.document
        results.append(
            RetrievedChunk(
                document_id=document.id,
                document_title=document.title,
                document_category=document.category,
                chunk_text=chunk.text,
                score=round(score, 4),
            )
        )

    return results


def retrieve_and_log(db: Session, conversation_id: int, query: str, top_k: Optional[int] = None) -> list[RetrievedChunk]:
    """Same as retrieve(), but also writes a RetrievalLog row per result
    (or a single missing_info=True row if nothing cleared the threshold).
    """
    results = retrieve(db, query, top_k=top_k)

    if not results:
        db.add(
            RetrievalLog(
                conversation_id=conversation_id,
                query=query,
                retrieved_document_id=None,
                retrieved_chunk_text=None,
                retrieval_score=None,
                missing_info=True,
            )
        )
    else:
        for result in results:
            db.add(
                RetrievalLog(
                    conversation_id=conversation_id,
                    query=query,
                    retrieved_document_id=result.document_id,
                    retrieved_chunk_text=result.chunk_text,
                    retrieval_score=result.score,
                    missing_info=False,
                )
            )

    db.commit()
    return results
