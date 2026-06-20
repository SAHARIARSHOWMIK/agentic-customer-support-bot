"""
Audit logging helper.

Every meaningful event in the support workflow should be written here, so
the audit log can always answer: what did the AI decide, what tool did it
call, what happened, and why?
"""

from typing import Optional, Any

from sqlalchemy.orm import Session

from app.models import AuditLog


def log_event(
    db: Session,
    event_type: str,
    message: str,
    conversation_id: Optional[int] = None,
    details: Optional[Any] = None,
    actor: str = "system",
    commit: bool = True,
) -> AuditLog:
    """Create and persist a single audit log entry.

    event_type examples: "MESSAGE_RECEIVED", "INTENT_CLASSIFIED",
    "KNOWLEDGE_RETRIEVED", "TOOL_CALLED", "TOOL_FAILED",
    "RESPONSE_GENERATED", "ESCALATION_TRIGGERED", "TICKET_CREATED",
    "HUMAN_REVIEWED".
    """
    entry = AuditLog(
        conversation_id=conversation_id,
        event_type=event_type,
        message=message,
        details=details,
        actor=actor,
    )
    db.add(entry)
    if commit:
        db.commit()
        db.refresh(entry)
    return entry
