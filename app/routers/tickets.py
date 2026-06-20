"""
Ticket endpoints:
  GET   /tickets         - list tickets (filter by status/category/priority)
  GET   /tickets/{id}    - get a single ticket
  PATCH /tickets/{id}    - update status / add admin notes (human review)
"""

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Ticket, TicketCategory, TicketPriority, TicketStatus
from app.schemas import TicketOut, TicketUpdateRequest
from app.services.audit import log_event

router = APIRouter(prefix="/tickets", tags=["tickets"])


@router.get("", response_model=list[TicketOut])
def list_tickets(
    status: TicketStatus | None = Query(None),
    category: TicketCategory | None = Query(None),
    priority: TicketPriority | None = Query(None),
    customer_id: int | None = Query(None),
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
    db: Session = Depends(get_db),
):
    """List support tickets, most recent first."""
    query = db.query(Ticket)
    if status is not None:
        query = query.filter(Ticket.status == status)
    if category is not None:
        query = query.filter(Ticket.category == category)
    if priority is not None:
        query = query.filter(Ticket.priority == priority)
    if customer_id is not None:
        query = query.filter(Ticket.customer_id == customer_id)
    return query.order_by(Ticket.created_at.desc()).offset(offset).limit(limit).all()


@router.get("/{ticket_id}", response_model=TicketOut)
def get_ticket(ticket_id: int, db: Session = Depends(get_db)):
    """Get a single ticket by ID."""
    ticket = db.query(Ticket).filter(Ticket.id == ticket_id).first()
    if not ticket:
        raise HTTPException(status_code=404, detail="Ticket not found")
    return ticket


@router.patch("/{ticket_id}", response_model=TicketOut)
def update_ticket(ticket_id: int, body: TicketUpdateRequest, db: Session = Depends(get_db)):
    """Update a ticket's status and/or admin notes - this is the
    human-in-the-loop review action (Stage: HUMAN_REVIEWED in the audit log).
    """
    ticket = db.query(Ticket).filter(Ticket.id == ticket_id).first()
    if not ticket:
        raise HTTPException(status_code=404, detail="Ticket not found")

    changes = []
    if body.status is not None and body.status != ticket.status:
        changes.append(f"status: {ticket.status.value} -> {body.status.value}")
        ticket.status = body.status
    if body.admin_notes is not None:
        changes.append("admin_notes updated")
        ticket.admin_notes = body.admin_notes

    db.commit()
    db.refresh(ticket)

    if changes:
        log_event(
            db,
            event_type="HUMAN_REVIEWED",
            message=f"Ticket {ticket.ticket_code} updated by admin: {', '.join(changes)}.",
            conversation_id=ticket.conversation_id,
            details={"ticket_code": ticket.ticket_code, "changes": changes},
            actor="user",
        )

    return ticket
