"""
Audit / tool-call log endpoints:
  GET /audit-logs            - full workflow audit trail
  GET /tool-call-logs         - all agent tool activity
"""

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import AuditLog, ToolCall, ToolCallStatus, ToolName
from app.schemas import AuditLogOut, ToolCallOut

router = APIRouter(tags=["audit"])


@router.get("/audit-logs", response_model=list[AuditLogOut])
def list_audit_logs(
    conversation_id: int | None = Query(None),
    event_type: str | None = Query(None),
    limit: int = Query(200, ge=1, le=1000),
    offset: int = Query(0, ge=0),
    db: Session = Depends(get_db),
):
    """Full audit trail, most recent first. Answers: what did the AI
    decide, what tool did it call, what happened, and why?
    """
    query = db.query(AuditLog)
    if conversation_id is not None:
        query = query.filter(AuditLog.conversation_id == conversation_id)
    if event_type is not None:
        query = query.filter(AuditLog.event_type == event_type)
    return query.order_by(AuditLog.created_at.desc()).offset(offset).limit(limit).all()


@router.get("/tool-call-logs", response_model=list[ToolCallOut])
def list_tool_call_logs(
    conversation_id: int | None = Query(None),
    tool_name: ToolName | None = Query(None),
    status: ToolCallStatus | None = Query(None),
    limit: int = Query(200, ge=1, le=1000),
    offset: int = Query(0, ge=0),
    db: Session = Depends(get_db),
):
    """All agent tool-call activity, most recent first."""
    query = db.query(ToolCall)
    if conversation_id is not None:
        query = query.filter(ToolCall.conversation_id == conversation_id)
    if tool_name is not None:
        query = query.filter(ToolCall.tool_name == tool_name)
    if status is not None:
        query = query.filter(ToolCall.status == status)
    return query.order_by(ToolCall.created_at.desc()).offset(offset).limit(limit).all()
