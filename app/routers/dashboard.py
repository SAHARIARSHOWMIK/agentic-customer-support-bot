"""
Dashboard support endpoints:
  GET  /dashboard/metrics - summary counts for the dashboard home page
  POST /demo/seed         - seed mock business data + knowledge base, and
                             run the 6 demo conversation scenarios
"""

from fastapi import APIRouter, Depends
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Conversation, Message, SenderType, Ticket, ToolCall, ToolCallStatus
from app.schemas import DashboardMetrics
from app.services.demo_seed import seed_demo_data

router = APIRouter(tags=["dashboard"])


@router.get("/dashboard/metrics", response_model=DashboardMetrics)
def get_metrics(db: Session = Depends(get_db)):
    """Summary counts used by the dashboard home page."""
    total_conversations = db.query(Conversation).count()
    escalated_cases = db.query(Conversation).filter(Conversation.escalated.is_(True)).count()
    resolved_by_ai = total_conversations - escalated_cases
    tickets_created = db.query(Ticket).count()

    tool_calls = db.query(ToolCall).count()
    failed_tool_calls = db.query(ToolCall).filter(ToolCall.status == ToolCallStatus.FAILED).count()

    avg_confidence = (
        db.query(func.avg(Message.intent_confidence)).filter(Message.sender == SenderType.AI).scalar()
    )

    intent_counts = (
        db.query(Conversation.final_intent, func.count(Conversation.id))
        .filter(Conversation.final_intent.isnot(None))
        .group_by(Conversation.final_intent)
        .all()
    )
    top_issue_type = None
    if intent_counts:
        top_issue_type = max(intent_counts, key=lambda pair: pair[1])[0].value

    return DashboardMetrics(
        total_conversations=total_conversations,
        resolved_by_ai=resolved_by_ai,
        escalated_cases=escalated_cases,
        tickets_created=tickets_created,
        average_confidence=round(avg_confidence, 2) if avg_confidence is not None else None,
        tool_calls=tool_calls,
        failed_tool_calls=failed_tool_calls,
        top_issue_type=top_issue_type,
    )


@router.post("/demo/seed")
def seed_demo(db: Session = Depends(get_db)):
    """Seed mock customers/orders/payments, the knowledge base, and run
    the 6 demo conversation scenarios end to end (simple FAQ, order
    status, refund, duplicate charge, angry complaint, unknown policy).

    Business data and knowledge base seeding are idempotent (safe to call
    repeatedly). The 6 demo conversations are created fresh each call,
    since a conversation is inherently a new event - so calling this
    multiple times will add more demo conversations each time.
    """
    counts = seed_demo_data(db)
    return {"message": "Demo data seeded and demo conversations run.", **counts}
