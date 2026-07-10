"""Operations dashboard and showcase bootstrap endpoints."""

from collections import Counter

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import (
    AuditLog,
    Conversation,
    Message,
    RetrievalLog,
    RiskLevel,
    SenderType,
    Ticket,
    TicketPriority,
    TicketStatus,
    ToolCall,
    ToolCallStatus,
)
from app.schemas import (
    AuditLogOut,
    ConversationOut,
    ConversationTrace,
    DashboardMetrics,
    DashboardOverview,
    MessageOut,
    RetrievalLogOut,
    TicketOut,
    ToolCallOut,
)
from app.services.demo_seed import seed_demo_data

router = APIRouter(tags=["dashboard"])


def _metrics(db: Session) -> DashboardMetrics:
    total_conversations = db.query(Conversation).count()
    escalated_cases = db.query(Conversation).filter(Conversation.escalated.is_(True)).count()
    resolved_by_ai = max(total_conversations - escalated_cases, 0)
    tickets_created = db.query(Ticket).count()
    tool_calls = db.query(ToolCall).count()
    failed_tool_calls = db.query(ToolCall).filter(ToolCall.status == ToolCallStatus.FAILED).count()
    avg_confidence = db.query(func.avg(Message.intent_confidence)).filter(Message.sender == SenderType.AI).scalar()
    intent_counts = (
        db.query(Conversation.final_intent, func.count(Conversation.id))
        .filter(Conversation.final_intent.isnot(None))
        .group_by(Conversation.final_intent)
        .all()
    )
    top_issue_type = max(intent_counts, key=lambda pair: pair[1])[0].value if intent_counts else None
    return DashboardMetrics(
        total_conversations=total_conversations,
        resolved_by_ai=resolved_by_ai,
        escalated_cases=escalated_cases,
        tickets_created=tickets_created,
        average_confidence=round(float(avg_confidence), 2) if avg_confidence is not None else None,
        tool_calls=tool_calls,
        failed_tool_calls=failed_tool_calls,
        top_issue_type=top_issue_type,
    )


@router.get("/dashboard/metrics", response_model=DashboardMetrics)
def get_metrics(db: Session = Depends(get_db)):
    return _metrics(db)


@router.get("/dashboard/overview", response_model=DashboardOverview)
def get_overview(db: Session = Depends(get_db)):
    metrics = _metrics(db)
    total = metrics.total_conversations or 1
    tool_total = metrics.tool_calls or 1

    intent_distribution = Counter(
        item.value for (item,) in db.query(Conversation.final_intent).filter(Conversation.final_intent.isnot(None)).all()
    )
    risk_distribution = Counter(
        item.value for (item,) in db.query(Message.risk_level).filter(Message.sender == SenderType.AI, Message.risk_level.isnot(None)).all()
    )
    ticket_distribution = Counter(item.value for (item,) in db.query(Ticket.status).all())
    tool_distribution = Counter(item.value for (item,) in db.query(ToolCall.tool_name).all())

    recent_activity = db.query(AuditLog).order_by(AuditLog.created_at.desc()).limit(12).all()
    recent_conversations = db.query(Conversation).order_by(Conversation.started_at.desc()).limit(8).all()
    recent_tickets = db.query(Ticket).order_by(Ticket.updated_at.desc()).limit(6).all()

    open_ticket_statuses = [TicketStatus.OPEN, TicketStatus.IN_REVIEW, TicketStatus.WAITING_FOR_CUSTOMER]
    open_tickets = db.query(Ticket).filter(Ticket.status.in_(open_ticket_statuses)).count()
    urgent_tickets = db.query(Ticket).filter(Ticket.priority == TicketPriority.URGENT, Ticket.status.in_(open_ticket_statuses)).count()

    return DashboardOverview(
        metrics=metrics,
        resolution_rate=round(metrics.resolved_by_ai / total * 100, 1),
        escalation_rate=round(metrics.escalated_cases / total * 100, 1),
        tool_success_rate=round((metrics.tool_calls - metrics.failed_tool_calls) / tool_total * 100, 1),
        open_tickets=open_tickets,
        urgent_tickets=urgent_tickets,
        intent_distribution=dict(intent_distribution),
        risk_distribution=dict(risk_distribution),
        ticket_status_distribution=dict(ticket_distribution),
        tool_distribution=dict(tool_distribution),
        recent_activity=[AuditLogOut.model_validate(item) for item in recent_activity],
        recent_conversations=[ConversationOut.model_validate(item) for item in recent_conversations],
        recent_tickets=[TicketOut.model_validate(item) for item in recent_tickets],
    )


@router.get("/conversations/{conversation_id}/trace", response_model=ConversationTrace)
def get_conversation_trace(conversation_id: int, db: Session = Depends(get_db)):
    conversation = db.query(Conversation).filter(Conversation.id == conversation_id).first()
    if not conversation:
        raise HTTPException(status_code=404, detail="Conversation not found")
    retrievals = db.query(RetrievalLog).filter(RetrievalLog.conversation_id == conversation_id).order_by(RetrievalLog.created_at).all()
    tool_calls = db.query(ToolCall).filter(ToolCall.conversation_id == conversation_id).order_by(ToolCall.created_at).all()
    audit_logs = db.query(AuditLog).filter(AuditLog.conversation_id == conversation_id).order_by(AuditLog.created_at).all()
    ticket = db.query(Ticket).filter(Ticket.conversation_id == conversation_id).order_by(Ticket.created_at.desc()).first()
    return ConversationTrace(
        conversation=ConversationOut.model_validate(conversation),
        messages=[MessageOut.model_validate(item) for item in conversation.messages],
        retrievals=[RetrievalLogOut.model_validate(item) for item in retrievals],
        tool_calls=[ToolCallOut.model_validate(item) for item in tool_calls],
        audit_logs=[AuditLogOut.model_validate(item) for item in audit_logs],
        ticket=TicketOut.model_validate(ticket) if ticket else None,
    )


@router.post("/demo/seed")
def seed_demo(db: Session = Depends(get_db)):
    counts = seed_demo_data(db)
    return {"message": "Demo data seeded and support scenarios executed.", **counts}


@router.post("/demo/bootstrap")
def bootstrap_demo(db: Session = Depends(get_db)):
    counts = seed_demo_data(db)
    overview = get_overview(db)
    return {
        "message": "Complete support-operations showcase loaded.",
        "seed": counts,
        "overview": overview,
    }
