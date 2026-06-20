"""
Chat endpoints:
  POST /chat/message              - send a customer message, run the full
                                     workflow, get back the AI's response
  GET  /conversations             - list conversations
  GET  /conversations/{id}        - full conversation detail (messages, status)
"""

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Conversation, ConversationStatus
from app.schemas import ConversationDetail, ConversationOut, MessageOut, SendMessageRequest
from app.services.chat_orchestration import process_customer_message

router = APIRouter(tags=["chat"])


class ChatResponse(BaseModel):
    conversation: ConversationOut
    ai_message: MessageOut
    response_text: str
    action_taken: str
    next_step: str
    policy_basis: str | None
    escalation_notice: str | None


@router.post("/chat/message", response_model=ChatResponse)
def send_message(body: SendMessageRequest, db: Session = Depends(get_db)):
    """Send a customer message and run the full support workflow:
    intent detection -> knowledge retrieval -> tool decisions/execution
    -> escalation check -> response generation -> ticket/audit logging.

    Pass `conversation_id` to continue an existing conversation, or
    `customer_code` (optional) to start a new one linked to a mock
    customer. Omit both to start an anonymous conversation.
    """
    try:
        conversation, ai_message, final_response = process_customer_message(
            db, body.conversation_id, body.customer_code, body.text
        )
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc))

    return ChatResponse(
        conversation=conversation,
        ai_message=ai_message,
        response_text=final_response.response_text,
        action_taken=final_response.action_taken,
        next_step=final_response.next_step,
        policy_basis=final_response.policy_basis,
        escalation_notice=final_response.escalation_notice,
    )


@router.get("/conversations", response_model=list[ConversationOut])
def list_conversations(
    status: ConversationStatus | None = Query(None),
    escalated: bool | None = Query(None),
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
    db: Session = Depends(get_db),
):
    """List conversations, most recent first."""
    query = db.query(Conversation)
    if status is not None:
        query = query.filter(Conversation.status == status)
    if escalated is not None:
        query = query.filter(Conversation.escalated == escalated)
    return query.order_by(Conversation.started_at.desc()).offset(offset).limit(limit).all()


@router.get("/conversations/{conversation_id}", response_model=ConversationDetail)
def get_conversation(conversation_id: int, db: Session = Depends(get_db)):
    """Get full conversation detail, including all messages in order."""
    conversation = db.query(Conversation).filter(Conversation.id == conversation_id).first()
    if not conversation:
        raise HTTPException(status_code=404, detail="Conversation not found")
    return conversation
