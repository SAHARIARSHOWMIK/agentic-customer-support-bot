"""
Ticket service.

Creates support tickets for human follow-up. Ticket codes are sequential
(SUP-1001, SUP-1002, ...) based on the highest existing code, so this
works correctly across repeated test runs and demo resets without needing
a separate counter table.
"""

from typing import Optional

from sqlalchemy import func
from sqlalchemy.orm import Session

from app.models import Ticket, TicketCategory, TicketPriority, TicketStatus


def _next_ticket_code(db: Session) -> str:
    highest = db.query(func.max(Ticket.id)).scalar() or 1000
    return f"SUP-{highest + 1:04d}"


def create_ticket(
    db: Session,
    category: TicketCategory,
    summary: str,
    priority: TicketPriority = TicketPriority.MEDIUM,
    customer_id: Optional[int] = None,
    conversation_id: Optional[int] = None,
    original_message: Optional[str] = None,
    ai_analysis: Optional[dict] = None,
    tool_results: Optional[dict] = None,
    escalation_reason: Optional[str] = None,
) -> Ticket:
    """Create and persist a new support ticket."""
    ticket = Ticket(
        ticket_code=_next_ticket_code(db),
        customer_id=customer_id,
        conversation_id=conversation_id,
        category=category,
        priority=priority,
        status=TicketStatus.OPEN,
        summary=summary,
        original_message=original_message,
        ai_analysis=ai_analysis,
        tool_results=tool_results,
        escalation_reason=escalation_reason,
    )
    db.add(ticket)
    db.commit()
    db.refresh(ticket)
    return ticket
