"""
Agent service: tool execution + the core agentic loop.

This is what makes the system agentic rather than a single-shot
classifier: run_agent_loop() repeatedly calls the tool-decision AI
(app/services/ai_tool_decision.py), executes whatever tool it picks,
feeds the result back in, and repeats - until the AI signals tool_name=None
(ready to respond) or a safety limit is hit.

Every tool call, success or failure, is persisted as a ToolCall row and an
audit log entry, regardless of which path (mock or real) decided to call
it - that traceability is the whole point of "what did the AI decide, what
tool did it call, what happened, and why?"
"""

import logging

from sqlalchemy.orm import Session

from app.models import (
    Conversation,
    IntentType,
    Ticket,
    TicketCategory,
    TicketPriority,
    ToolCall,
    ToolCallStatus,
    ToolName,
)
from app.schemas import ToolDecision
from app.services.audit import log_event
from app.services.ai_tool_decision import decide_next_tool
from app.services.mock_apis import MockAPIError, get_customer_profile, get_order_status, get_payment_status
from app.services.retrieval import retrieve_and_log
from app.services.ticket_service import create_ticket

logger = logging.getLogger("support_bot.agent")

MAX_TOOL_CALLS_PER_TURN = 6  # safety limit so a misbehaving decision loop can't run forever

_PRIORITY_MAP = {
    "low": TicketPriority.LOW,
    "medium": TicketPriority.MEDIUM,
    "high": TicketPriority.HIGH,
    "urgent": TicketPriority.URGENT,
}

_CATEGORY_MAP = {
    "refund": TicketCategory.REFUND,
    "delivery_complaint": TicketCategory.DELIVERY_COMPLAINT,
    "account_issue": TicketCategory.ACCOUNT_ISSUE,
    "payment_issue": TicketCategory.PAYMENT_ISSUE,
    "product_issue": TicketCategory.PRODUCT_ISSUE,
}

_INTENT_TO_TICKET_CATEGORY = {
    IntentType.REFUND_REQUEST: TicketCategory.REFUND,
    IntentType.RETURN_REQUEST: TicketCategory.REFUND,
    IntentType.CANCELLATION: TicketCategory.REFUND,
    IntentType.ACCOUNT_ISSUE: TicketCategory.ACCOUNT_ISSUE,
    IntentType.PAYMENT_ISSUE: TicketCategory.PAYMENT_ISSUE,
    IntentType.COMPLAINT: TicketCategory.DELIVERY_COMPLAINT,
    IntentType.PRODUCT_QUESTION: TicketCategory.PRODUCT_ISSUE,
}


class AgentTurnResult:
    """Everything the agent loop produced for one customer message."""

    def __init__(self):
        self.tool_calls: list[ToolCall] = []
        self.retrieved_chunks: list[dict] = []
        self.tool_results: dict[str, dict] = {}
        self.escalated: bool = False
        self.escalation_reason: str | None = None
        self.created_ticket: Ticket | None = None
        self.created_refund_request: dict | None = None


def _execute_tool(
    db: Session,
    conversation: Conversation,
    tool_name: ToolName,
    tool_input: dict,
    intent: IntentType,
    original_message: str,
) -> dict:
    """Execute a single tool and return its result dict.

    Never raises - failures are caught and returned as {"error": "..."},
    and the caller (run_agent_loop) is responsible for persisting the
    ToolCall row with the right status either way.
    """
    if tool_name == ToolName.SEARCH_KNOWLEDGE_BASE:
        query = tool_input.get("query", original_message)
        results = retrieve_and_log(db, conversation.id, query)
        return {
            "missing_info": len(results) == 0,
            "chunks": [
                {
                    "document_id": r.document_id,
                    "document_title": r.document_title,
                    "document_category": r.document_category,
                    "chunk_text": r.chunk_text,
                    "score": r.score,
                }
                for r in results
            ],
        }

    if tool_name == ToolName.GET_ORDER_STATUS:
        return get_order_status(db, tool_input["order_code"], customer_code=tool_input.get("customer_code"))

    if tool_name == ToolName.GET_CUSTOMER_PROFILE:
        return get_customer_profile(db, tool_input["customer_code"])

    if tool_name == ToolName.GET_PAYMENT_STATUS:
        return get_payment_status(db, tool_input["order_code"])

    if tool_name == ToolName.CREATE_SUPPORT_TICKET:
        category_key = tool_input.get("category")
        category = _CATEGORY_MAP.get(category_key) or _INTENT_TO_TICKET_CATEGORY.get(intent, TicketCategory.PRODUCT_ISSUE)
        priority = _PRIORITY_MAP.get(tool_input.get("priority", "medium"), TicketPriority.MEDIUM)
        ticket = create_ticket(
            db,
            category=category,
            summary=tool_input.get("summary", original_message),
            priority=priority,
            customer_id=conversation.customer_id,
            conversation_id=conversation.id,
            original_message=original_message,
        )
        return {
            "ticket_code": ticket.ticket_code,
            "status": ticket.status.value,
            "priority": ticket.priority.value,
            "category": ticket.category.value,
            "_ticket_id": ticket.id,
        }

    if tool_name == ToolName.CREATE_REFUND_REQUEST:
        order_code = tool_input.get("order_code")
        return {
            "refund_request_id": f"REF-{order_code or 'UNKNOWN'}",
            "status": "pending_review",
            "required_review": True,
            "estimated_processing_days": "5-7",
        }

    if tool_name == ToolName.ESCALATE_TO_HUMAN:
        return {
            "escalation_id": f"ESC-{conversation.id}",
            "reason": tool_input.get("reason", "unspecified"),
            "priority": tool_input.get("priority", "medium"),
            "assigned_team": "human_support",
        }

    return {"error": f"Unknown tool: {tool_name}"}


def run_agent_loop(db: Session, conversation: Conversation, message: str, intent: IntentType, needs_escalation: bool, risk_level: str) -> AgentTurnResult:
    """Run the agent's tool-decision loop for a single customer message.

    Repeatedly: ask the tool-decision AI what to do next -> execute it ->
    feed the result back in -> ask again, until tool_name comes back None
    or MAX_TOOL_CALLS_PER_TURN is hit (safety fallback: escalate).
    """
    result = AgentTurnResult()
    already_called: list[ToolName] = []

    for step in range(MAX_TOOL_CALLS_PER_TURN):
        decision, raw_response = decide_next_tool(
            message=message,
            intent=intent,
            needs_escalation=needs_escalation,
            risk_level=risk_level,
            retrieved_chunks=result.retrieved_chunks,
            already_called=already_called,
            tool_results=result.tool_results,
        )

        log_event(
            db,
            event_type="TOOL_DECISION_MADE",
            message=f"Step {step + 1}: {decision.tool_name.value if decision.tool_name else 'no further tool needed'} - {decision.tool_reason}",
            conversation_id=conversation.id,
            details={"mode": raw_response.get("mode"), "decision": decision.model_dump()},
            actor="ai",
        )

        if decision.tool_name is None:
            break

        tool_name = decision.tool_name
        try:
            output = _execute_tool(db, conversation, tool_name, decision.tool_input, intent, message)
            status = ToolCallStatus.SUCCESS
            error_message = None
        except MockAPIError as exc:
            output = {"error": str(exc)}
            status = ToolCallStatus.FAILED
            error_message = str(exc)
        except Exception as exc:  # never let a tool crash the conversation
            logger.exception("Unexpected error executing tool %s", tool_name)
            output = {"error": f"Unexpected error: {exc}"}
            status = ToolCallStatus.FAILED
            error_message = str(exc)

        tool_call = ToolCall(
            conversation_id=conversation.id,
            tool_name=tool_name,
            tool_input=decision.tool_input,
            tool_output=output,
            status=status,
            error_message=error_message,
        )
        db.add(tool_call)
        db.commit()
        db.refresh(tool_call)

        result.tool_calls.append(tool_call)
        result.tool_results[tool_name.value] = output
        already_called.append(tool_name)

        if tool_name == ToolName.SEARCH_KNOWLEDGE_BASE:
            result.retrieved_chunks.extend(output.get("chunks", []))

        if status == ToolCallStatus.SUCCESS:
            log_event(
                db,
                event_type="TOOL_CALLED",
                message=f"{tool_name.value} succeeded.",
                conversation_id=conversation.id,
                details={"input": decision.tool_input, "output": output},
            )
        else:
            log_event(
                db,
                event_type="TOOL_FAILED",
                message=f"{tool_name.value} failed: {error_message}",
                conversation_id=conversation.id,
                details={"input": decision.tool_input, "error": error_message},
            )

        if tool_name == ToolName.ESCALATE_TO_HUMAN:
            result.escalated = True
            result.escalation_reason = decision.tool_input.get("reason", "unspecified")
            log_event(
                db,
                event_type="ESCALATION_TRIGGERED",
                message=f"Escalated: {result.escalation_reason}",
                conversation_id=conversation.id,
                details=output,
            )

        if tool_name == ToolName.CREATE_SUPPORT_TICKET and output.get("ticket_code"):
            ticket = db.query(Ticket).filter(Ticket.id == output["_ticket_id"]).first()
            result.created_ticket = ticket
            log_event(
                db,
                event_type="TICKET_CREATED",
                message=f"Ticket {output['ticket_code']} created.",
                conversation_id=conversation.id,
                details=output,
            )

        if tool_name == ToolName.CREATE_REFUND_REQUEST:
            result.created_refund_request = output

    else:
        # Loop exhausted MAX_TOOL_CALLS_PER_TURN without tool_name=None -
        # treat as a safety escalation rather than looping forever.
        if not result.escalated:
            result.escalated = True
            result.escalation_reason = "max_tool_calls_exceeded"
            log_event(
                db,
                event_type="ESCALATION_TRIGGERED",
                message=f"Tool-decision loop exceeded {MAX_TOOL_CALLS_PER_TURN} steps without resolving - escalating defensively.",
                conversation_id=conversation.id,
            )

    return result
