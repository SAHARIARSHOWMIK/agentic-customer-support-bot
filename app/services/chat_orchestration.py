"""
Chat orchestration service.

This is the missing connective tissue: nothing before this phase actually
calls run_agent_loop(). This module wires together every stage from the
spec's full system workflow into one function, process_customer_message():

    Stage 1: Message received               -> create Message(sender=customer)
    Stage 2: Intent detection                -> ai_intent.classify_intent()
    Stage 3: Knowledge-base retrieval         -> (folded into stage 5, since
                                                   retrieval happens inside
                                                   the agent loop as a tool call)
    Stage 4: Tool/action decision             -> agent.run_agent_loop()
    Stage 5: Tool/API execution               -> (same call, agent.py)
    Stage 6: Response generation              -> ai_response.generate_response()
    Stage 7: Escalation check                 -> escalation.check_escalation()
                                                   (final safety-net check,
                                                   on top of whatever the
                                                   agent loop already decided)
    Stage 8: Ticket creation                  -> escalation triggers a
                                                   ticket if the agent loop
                                                   didn't already create one
    Stage 9: Audit logging                    -> every stage above logs via
                                                   app.services.audit.log_event

Conversation.status is advanced through the full ConversationStatus
lifecycle as each stage completes, so the dashboard (Phase 8) can show
exactly where a conversation is/was at any point.
"""

from sqlalchemy.orm import Session

from app.models import (
    Conversation,
    ConversationStatus,
    Customer,
    IntentType,
    Message,
    SenderType,
    Ticket,
    TicketCategory,
    TicketPriority,
)
from app.schemas import FinalResponse
from app.services.agent import run_agent_loop
from app.services.ai_intent import classify_intent
from app.services.ai_response import generate_response
from app.services.audit import log_event
from app.services.escalation import check_escalation
from app.services.ticket_service import create_ticket

_INTENT_TO_TICKET_CATEGORY = {
    IntentType.REFUND_REQUEST: TicketCategory.REFUND,
    IntentType.RETURN_REQUEST: TicketCategory.REFUND,
    IntentType.CANCELLATION: TicketCategory.REFUND,
    IntentType.ACCOUNT_ISSUE: TicketCategory.ACCOUNT_ISSUE,
    IntentType.PAYMENT_ISSUE: TicketCategory.PAYMENT_ISSUE,
    IntentType.COMPLAINT: TicketCategory.DELIVERY_COMPLAINT,
    IntentType.PRODUCT_QUESTION: TicketCategory.PRODUCT_ISSUE,
}


def get_or_create_conversation(db: Session, conversation_id: int | None, customer_code: str | None) -> Conversation:
    if conversation_id is not None:
        conversation = db.query(Conversation).filter(Conversation.id == conversation_id).first()
        if not conversation:
            raise ValueError(f"Conversation {conversation_id} not found.")
        return conversation

    customer = None
    if customer_code:
        customer = db.query(Customer).filter(Customer.customer_code == customer_code).first()
        if not customer:
            raise ValueError(f"Customer '{customer_code}' not found.")

    conversation = Conversation(customer_id=customer.id if customer else None)
    db.add(conversation)
    db.commit()
    db.refresh(conversation)

    log_event(
        db,
        event_type="MESSAGE_RECEIVED",
        message="New conversation started.",
        conversation_id=conversation.id,
        details={"customer_code": customer_code},
    )

    return conversation


def process_customer_message(
    db: Session, conversation_id: int | None, customer_code: str | None, text: str
) -> tuple[Conversation, Message, FinalResponse]:
    """Run one full turn of the support workflow for a single customer
    message. Returns (conversation, ai_message, final_response).
    """
    conversation = get_or_create_conversation(db, conversation_id, customer_code)

    # --- Stage 1: message received ---
    customer_message = Message(conversation_id=conversation.id, sender=SenderType.CUSTOMER, text=text)
    db.add(customer_message)
    conversation.status = ConversationStatus.MESSAGE_RECEIVED
    db.commit()

    log_event(
        db,
        event_type="MESSAGE_RECEIVED",
        message=f"Customer message: {text}",
        conversation_id=conversation.id,
    )

    # --- Stage 2: intent detection ---
    intent_result, intent_raw = classify_intent(text)
    conversation.status = ConversationStatus.INTENT_CLASSIFIED
    conversation.final_intent = intent_result.intent
    db.commit()

    log_event(
        db,
        event_type="INTENT_CLASSIFIED",
        message=f"Intent classified as {intent_result.intent.value} (confidence={intent_result.confidence:.2f}).",
        conversation_id=conversation.id,
        details={"mode": intent_raw.get("mode"), **intent_result.model_dump()},
        actor="ai",
    )

    # --- Stages 3-5: knowledge retrieval + tool decision + tool execution
    #     (the agent loop handles all three, since retrieval is itself one
    #     of the seven tools the agent can choose to call) ---
    conversation.status = ConversationStatus.TOOL_DECISION_MADE
    db.commit()

    agent_result = run_agent_loop(
        db,
        conversation,
        message=text,
        intent=intent_result.intent,
        needs_escalation=intent_result.needs_escalation,
        risk_level=intent_result.risk_level.value,
    )

    conversation.status = ConversationStatus.TOOL_EXECUTED
    db.commit()

    if agent_result.retrieved_chunks:
        log_event(
            db,
            event_type="KNOWLEDGE_RETRIEVED",
            message=f"Retrieved {len(agent_result.retrieved_chunks)} knowledge chunk(s).",
            conversation_id=conversation.id,
            details={"chunks": agent_result.retrieved_chunks},
        )

    # --- Stage 7: escalation check (final safety-net, on top of whatever
    #     the agent loop already decided) ---
    refund_amount = None
    order_result = agent_result.tool_results.get("get_order_status")
    if order_result and not order_result.get("error"):
        refund_amount = order_result.get("total_amount")

    tool_statuses = [tc.status for tc in agent_result.tool_calls]

    escalation_check = check_escalation(
        intent=intent_result.intent,
        intent_confidence=intent_result.confidence,
        risk_level=intent_result.risk_level,
        message=text,
        retrieved_chunks=agent_result.retrieved_chunks,
        tool_results=agent_result.tool_results,
        tool_statuses=tool_statuses,
        already_escalated=agent_result.escalated,
        refund_amount=refund_amount,
    )

    conversation.status = ConversationStatus.ESCALATION_CHECKED
    db.commit()

    log_event(
        db,
        event_type="ESCALATION_CHECKED",
        message=f"should_escalate={escalation_check.should_escalate}, reasons={escalation_check.reasons}",
        conversation_id=conversation.id,
        details={"reasons": escalation_check.reasons},
    )

    # --- Stage 8: ticket creation, if escalation_check found something the
    #     agent loop didn't already act on, and no ticket exists yet ---
    created_ticket: Ticket | None = agent_result.created_ticket
    if escalation_check.should_escalate and not created_ticket:
        category = _INTENT_TO_TICKET_CATEGORY.get(intent_result.intent, TicketCategory.PRODUCT_ISSUE)
        created_ticket = create_ticket(
            db,
            category=category,
            summary=text,
            priority=TicketPriority.HIGH if intent_result.risk_level.value == "high" else TicketPriority.MEDIUM,
            customer_id=conversation.customer_id,
            conversation_id=conversation.id,
            original_message=text,
            ai_analysis=intent_result.model_dump(),
            tool_results=agent_result.tool_results,
            escalation_reason=", ".join(escalation_check.reasons),
        )
        log_event(
            db,
            event_type="TICKET_CREATED",
            message=f"Ticket {created_ticket.ticket_code} created by the escalation safety-net check.",
            conversation_id=conversation.id,
            details={"ticket_code": created_ticket.ticket_code, "reasons": escalation_check.reasons},
        )

    if escalation_check.should_escalate:
        conversation.escalated = True
        conversation.status = ConversationStatus.ESCALATED
    if created_ticket:
        conversation.linked_ticket_id = created_ticket.id
        if conversation.status != ConversationStatus.ESCALATED:
            conversation.status = ConversationStatus.TICKET_CREATED
    db.commit()

    # --- Stage 6: response generation (placed last here because the
    #     customer-facing escalation_notice needs the final escalation
    #     decision from stage 7, but logically the spec lists it before
    #     the escalation check - the response generator receives the
    #     *final* escalated flag either way) ---
    created_ticket_code = created_ticket.ticket_code if created_ticket else None
    final_response, response_raw = generate_response(
        message=text,
        intent=intent_result.intent,
        retrieved_chunks=agent_result.retrieved_chunks,
        tool_results=agent_result.tool_results,
        escalated=escalation_check.should_escalate,
        escalation_reasons=escalation_check.reasons,
        created_ticket_code=created_ticket_code,
        created_refund_request=agent_result.created_refund_request,
    )

    ai_message = Message(
        conversation_id=conversation.id,
        sender=SenderType.AI,
        text=final_response.response_text,
        intent=intent_result.intent,
        intent_confidence=intent_result.confidence,
        risk_level=intent_result.risk_level,
    )
    db.add(ai_message)

    conversation.status = (
        ConversationStatus.ESCALATED
        if escalation_check.should_escalate
        else (ConversationStatus.TICKET_CREATED if created_ticket else ConversationStatus.RESOLVED)
    )
    conversation.ended_at = None  # conversation may continue; only set when explicitly closed
    db.commit()
    db.refresh(ai_message)
    db.refresh(conversation)

    log_event(
        db,
        event_type="RESPONSE_GENERATED",
        message=final_response.response_text,
        conversation_id=conversation.id,
        details={"mode": response_raw.get("mode"), **final_response.model_dump()},
        actor="ai",
    )

    return conversation, ai_message, final_response
