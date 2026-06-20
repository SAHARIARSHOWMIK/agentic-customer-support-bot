"""
Knowledge base seeding service.

Seeds the 6 policy documents from knowledge_documents.py as
KnowledgeDocument rows, splitting each into paragraph-level chunks stored
as KnowledgeChunk rows. Chunking is paragraph-based (split on blank lines)
because each document was written with one topic per paragraph - this
keeps each chunk focused on a single sub-topic, which is exactly what
both retrieval paths (real embeddings and mock keyword overlap) need to
return precise, relevant results instead of whole-document dumps.
"""

from sqlalchemy.orm import Session

from app.models import KnowledgeChunk, KnowledgeDocument
from app.services.knowledge_documents import KNOWLEDGE_DOCUMENTS


def chunk_text(content: str) -> list[str]:
    """Split document content into paragraph-level chunks.

    Paragraphs are separated by a blank line. Each paragraph keeps its
    heading line attached (e.g. "Damaged Item Rule\\nIf an item arrives...")
    so the chunk is self-contained and identifiable on its own.
    """
    raw_paragraphs = content.strip().split("\n\n")
    return [p.strip() for p in raw_paragraphs if p.strip()]


def seed_knowledge_base(db: Session) -> dict[str, int]:
    """Seed all 6 policy documents and their chunks.

    Skips documents that already exist (matched by title), so this is
    safe to call multiple times without creating duplicates. Embeddings
    are NOT computed here - that happens in the retrieval service
    (app/services/retrieval.py), lazily, the first time real-mode
    retrieval is used (or eagerly via POST /knowledge/reindex).
    """
    documents_created = 0
    chunks_created = 0

    for doc_data in KNOWLEDGE_DOCUMENTS:
        existing = db.query(KnowledgeDocument).filter(KnowledgeDocument.title == doc_data["title"]).first()
        if existing:
            continue

        document = KnowledgeDocument(
            title=doc_data["title"],
            category=doc_data["category"],
            content=doc_data["content"],
            version=1,
        )
        db.add(document)
        db.flush()  # assign document.id without a full commit yet

        for index, chunk_str in enumerate(chunk_text(doc_data["content"])):
            db.add(KnowledgeChunk(document_id=document.id, chunk_index=index, text=chunk_str))
            chunks_created += 1

        documents_created += 1

    db.commit()
    return {"documents_created": documents_created, "chunks_created": chunks_created}
