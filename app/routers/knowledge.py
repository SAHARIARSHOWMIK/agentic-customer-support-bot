"""
Knowledge base endpoints:
  POST /knowledge/seed     - seed the 6 policy documents + chunks
  GET  /knowledge          - list all documents
  GET  /knowledge/{id}     - get a single document (with its chunks)
  POST /knowledge/reindex  - (re)compute embeddings for any un-embedded chunks
  GET  /knowledge/search   - run retrieval directly (for testing/admin use)
"""

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.config import settings
from app.database import get_db
from app.models import KnowledgeDocument
from app.schemas import KnowledgeDocumentOut
from app.services.knowledge_seed import seed_knowledge_base
from app.services.retrieval import retrieve

router = APIRouter(prefix="/knowledge", tags=["knowledge-base"])


@router.post("/seed")
def seed(db: Session = Depends(get_db)):
    """Seed the 6 support policy documents (refund, return, shipping,
    payment, account, warranty) and their chunks.

    Safe to call multiple times - documents already present (matched by
    title) are skipped, so this never creates duplicates.
    """
    counts = seed_knowledge_base(db)
    return {"message": "Knowledge base seeded.", **counts}


@router.get("", response_model=list[KnowledgeDocumentOut])
def list_documents(db: Session = Depends(get_db)):
    """List all knowledge base documents."""
    return db.query(KnowledgeDocument).order_by(KnowledgeDocument.id).all()


@router.post("/reindex")
def reindex(db: Session = Depends(get_db)):
    """(Re)compute embeddings for any chunk that doesn't have one yet.

    Only meaningful when DEMO_MODE=false - in demo mode, retrieval uses
    keyword overlap and ignores embeddings entirely. Requires
    sentence-transformers to be installed.
    """
    if settings.demo_mode:
        return {
            "message": "DEMO_MODE is true - retrieval uses keyword overlap and does not need embeddings.",
            "embedded_count": 0,
        }

    try:
        from app.services.real_retrieval import ensure_embeddings
    except ImportError:
        raise HTTPException(
            status_code=500,
            detail="sentence-transformers is not installed. Run: pip install sentence-transformers",
        )

    count = ensure_embeddings(db)
    return {"message": f"Embedded {count} new chunk(s).", "embedded_count": count}


@router.get("/search")
def search(
    query: str = Query(..., description="The search query to test retrieval with"),
    top_k: int = Query(3, ge=1, le=10),
    db: Session = Depends(get_db),
):
    """Run retrieval directly against the knowledge base, without going
    through a conversation. Useful for testing/tuning retrieval quality
    and for the admin dashboard's Knowledge Base page.
    """
    results = retrieve(db, query, top_k=top_k)
    return {
        "query": query,
        "results": [
            {
                "document_id": r.document_id,
                "document_title": r.document_title,
                "document_category": r.document_category,
                "chunk_text": r.chunk_text,
                "score": r.score,
            }
            for r in results
        ],
        "missing_info": len(results) == 0,
    }


@router.get("/{document_id}", response_model=KnowledgeDocumentOut)
def get_document(document_id: int, db: Session = Depends(get_db)):
    """Get a single knowledge document by ID.

    This route is intentionally declared after fixed paths such as
    /knowledge/search and /knowledge/reindex so those endpoints are not
    accidentally interpreted as document IDs by FastAPI.
    """
    document = db.query(KnowledgeDocument).filter(KnowledgeDocument.id == document_id).first()
    if not document:
        raise HTTPException(status_code=404, detail="Knowledge document not found")
    return document
