"""
Mock tool-decision logic: rule-based, one decision per call.

Used when DEMO_MODE=true (or no ANTHROPIC_API_KEY is set). Mirrors the
real agent's contract exactly: given the conversation so far (message,
intent, retrieved knowledge, and any tool results already collected this
turn), decide the next tool to call, or return tool_name=None to signal
"ready to generate the final response."

This is deliberately a pure function of (message, intent, already_called)
rather than freeform reasoning, so the same input always produces the
same decision - that determinism is what makes it testable.
"""

import re

from app.models import IntentType, ToolName
from app.schemas import ToolDecision

_ORDER_CODE_RE = re.compile(r"\bORD-\d{4,}\b", re.IGNORECASE)
_CUSTOMER_CODE_RE = re.compile(r"\bCUST-\d{4,}\b", re.IGNORECASE)

# Intents that should always end in a ticket if nothing else creates one
# (refund_request creates a refund request instead - see below).
_TICKET_WORTHY_INTENTS = {
    IntentType.ACCOUNT_ISSUE,
    IntentType.PAYMENT_ISSUE,
    IntentType.COMPLAINT,
    IntentType.CANCELLATION,
}


def mock_decide_next_tool(
    message: str,
    intent: IntentType,
    needs_escalation: bool,
    risk_level: str,
    already_called: list[ToolName],
    tool_results: dict,
) -> ToolDecision:
    """Decide the next tool to call, given what's already been called this turn.

    `already_called` is the ordered list of ToolName values called so far
    in this turn. `tool_results` maps ToolName.value -> last result dict
    (or {"error": ...} on failure) for any tool already called.
    """
    order_code = _extract_order_code(message)
    customer_code = _extract_customer_code(message)

    # Rule: explicit complaint/legal/manager language always escalates,
    # with no other tool calls needed first.
    if needs_escalation and intent == IntentType.COMPLAINT:
        if ToolName.ESCALATE_TO_HUMAN not in already_called:
            return ToolDecision(
                tool_name=ToolName.ESCALATE_TO_HUMAN,
                tool_reason="Customer is angry/using legal language - escalate immediately rather than attempting automated resolution.",
                tool_input={"reason": "angry_or_legal_complaint", "priority": "urgent"},
                needs_escalation=True,
            )
        return _done()

    # Rule: order_status - look up the order (and verify ownership if we
    # know the customer), then we're done; lost/delayed orders escalate.
    if intent == IntentType.ORDER_STATUS:
        if ToolName.GET_ORDER_STATUS not in already_called:
            if not order_code:
                return _done()  # nothing to look up; let response generation ask for the order ID
            return ToolDecision(
                tool_name=ToolName.GET_ORDER_STATUS,
                tool_reason=f"Customer is asking about order {order_code} - check its status before responding.",
                tool_input={"order_code": order_code, "customer_code": customer_code},
            )
        order_result = tool_results.get(ToolName.GET_ORDER_STATUS.value, {})
        if order_result.get("status") in ("lost", "delayed") and ToolName.ESCALATE_TO_HUMAN not in already_called:
            return ToolDecision(
                tool_name=ToolName.ESCALATE_TO_HUMAN,
                tool_reason=f"Order status is '{order_result.get('status')}' - this needs human follow-up.",
                tool_input={"reason": f"order_{order_result.get('status')}", "priority": "high"},
                needs_escalation=True,
            )
        return _done()

    # Rule: refund_request - search policy, then check order status (to
    # determine eligibility), then create a refund request; high-value or
    # disputed refunds escalate instead of auto-creating the request.
    if intent == IntentType.REFUND_REQUEST:
        if ToolName.SEARCH_KNOWLEDGE_BASE not in already_called:
            return ToolDecision(
                tool_name=ToolName.SEARCH_KNOWLEDGE_BASE,
                tool_reason="Ground the refund eligibility answer in the refund policy before doing anything else.",
                tool_input={"query": message},
            )
        if order_code and ToolName.GET_ORDER_STATUS not in already_called:
            return ToolDecision(
                tool_name=ToolName.GET_ORDER_STATUS,
                tool_reason=f"Need order {order_code}'s status and amount to determine refund eligibility.",
                tool_input={"order_code": order_code, "customer_code": customer_code},
            )
        order_result = tool_results.get(ToolName.GET_ORDER_STATUS.value, {})
        high_value = order_result.get("total_amount", 0) and order_result["total_amount"] > 300
        if high_value and ToolName.ESCALATE_TO_HUMAN not in already_called:
            return ToolDecision(
                tool_name=ToolName.ESCALATE_TO_HUMAN,
                tool_reason=f"Refund amount {order_result.get('total_amount')} exceeds the auto-approval threshold - needs manager approval.",
                tool_input={"reason": "high_value_refund", "priority": "high"},
                needs_escalation=True,
            )
        if (
            not high_value
            and ToolName.CREATE_REFUND_REQUEST not in already_called
            and ToolName.ESCALATE_TO_HUMAN not in already_called
        ):
            return ToolDecision(
                tool_name=ToolName.CREATE_REFUND_REQUEST,
                tool_reason="Order is eligible and below the high-value threshold - create the refund request.",
                tool_input={"order_code": order_code, "reason": message},
            )
        return _done()

    # Rule: return_request - search return policy, then create a ticket
    # if the order/eligibility is unclear (e.g. "custom-made item after
    # 90 days" - policy retrieval alone can't resolve this).
    if intent == IntentType.RETURN_REQUEST:
        if ToolName.SEARCH_KNOWLEDGE_BASE not in already_called:
            return ToolDecision(
                tool_name=ToolName.SEARCH_KNOWLEDGE_BASE,
                tool_reason="Ground the return eligibility answer in the return policy before responding.",
                tool_input={"query": message},
            )
        return _done()

    # Rule: payment_issue - duplicate charges always go through
    # get_payment_status + create_support_ticket + escalate (never
    # resolved by AI judgment alone, per the Payment FAQ policy).
    if intent == IntentType.PAYMENT_ISSUE:
        if order_code and ToolName.GET_PAYMENT_STATUS not in already_called:
            return ToolDecision(
                tool_name=ToolName.GET_PAYMENT_STATUS,
                tool_reason=f"Check the payment status for order {order_code} before responding.",
                tool_input={"order_code": order_code},
            )
        payment_result = tool_results.get(ToolName.GET_PAYMENT_STATUS.value, {})
        is_duplicate = payment_result.get("status") == "duplicate_charge" or "charged twice" in message.lower() or "double charged" in message.lower()
        if is_duplicate and ToolName.CREATE_SUPPORT_TICKET not in already_called:
            return ToolDecision(
                tool_name=ToolName.CREATE_SUPPORT_TICKET,
                tool_reason="Duplicate charges are never resolved by AI judgment alone - open a ticket for the billing team.",
                tool_input={"category": "payment_issue", "priority": "urgent", "summary": message},
            )
        if is_duplicate and ToolName.ESCALATE_TO_HUMAN not in already_called:
            return ToolDecision(
                tool_name=ToolName.ESCALATE_TO_HUMAN,
                tool_reason="Duplicate charge confirmed - escalate to the billing team for manual verification.",
                tool_input={"reason": "duplicate_charge", "priority": "urgent"},
                needs_escalation=True,
            )
        if not is_duplicate and ToolName.SEARCH_KNOWLEDGE_BASE not in already_called:
            return ToolDecision(
                tool_name=ToolName.SEARCH_KNOWLEDGE_BASE,
                tool_reason="Ground the answer in the payment FAQ policy.",
                tool_input={"query": message},
            )
        return _done()

    # Rule: account_issue - search account help policy; suspicious
    # login/security issues always escalate rather than self-service.
    if intent == IntentType.ACCOUNT_ISSUE:
        is_security_sensitive = bool(
            re.search(
                r"suspicious|hacked|someone (logged|signed) (in|into)|without my permission|"
                r"didn'?t (log ?in|authorize)|unauthorized",
                message.lower(),
            )
        )
        if ToolName.SEARCH_KNOWLEDGE_BASE not in already_called:
            return ToolDecision(
                tool_name=ToolName.SEARCH_KNOWLEDGE_BASE,
                tool_reason="Ground the answer in the account help policy.",
                tool_input={"query": message},
            )
        if is_security_sensitive and ToolName.ESCALATE_TO_HUMAN not in already_called:
            return ToolDecision(
                tool_name=ToolName.ESCALATE_TO_HUMAN,
                tool_reason="Security-sensitive account issue - escalate rather than handling automatically.",
                tool_input={"reason": "account_security", "priority": "high"},
                needs_escalation=True,
            )
        if not is_security_sensitive and ToolName.CREATE_SUPPORT_TICKET not in already_called and re.search(r"locked|suspended", message.lower()):
            return ToolDecision(
                tool_name=ToolName.CREATE_SUPPORT_TICKET,
                tool_reason="Locked/suspended account needs a ticket for the account team to action.",
                tool_input={"category": "account_issue", "priority": "medium", "summary": message},
            )
        return _done()

    # Rule: cancellation - check order status, then create a ticket.
    if intent == IntentType.CANCELLATION:
        if order_code and ToolName.GET_ORDER_STATUS not in already_called:
            return ToolDecision(
                tool_name=ToolName.GET_ORDER_STATUS,
                tool_reason=f"Check whether order {order_code} can still be cancelled based on its current status.",
                tool_input={"order_code": order_code, "customer_code": customer_code},
            )
        if ToolName.CREATE_SUPPORT_TICKET not in already_called:
            return ToolDecision(
                tool_name=ToolName.CREATE_SUPPORT_TICKET,
                tool_reason="Open a ticket so the fulfillment team can process the cancellation.",
                tool_input={"category": "refund", "priority": "medium", "summary": message},
            )
        return _done()

    # Rule: general_faq / product_question - just ground in the
    # knowledge base; no business-data tool needed.
    if intent in (IntentType.GENERAL_FAQ, IntentType.PRODUCT_QUESTION):
        if ToolName.SEARCH_KNOWLEDGE_BASE not in already_called:
            return ToolDecision(
                tool_name=ToolName.SEARCH_KNOWLEDGE_BASE,
                tool_reason="Answer using the knowledge base rather than from memory.",
                tool_input={"query": message},
            )
        return _done()

    # Rule: unknown intent - escalate rather than guess.
    if intent == IntentType.UNKNOWN:
        if ToolName.ESCALATE_TO_HUMAN not in already_called:
            return ToolDecision(
                tool_name=ToolName.ESCALATE_TO_HUMAN,
                tool_reason="Could not classify this request with confidence - escalate rather than guess.",
                tool_input={"reason": "unclassified_intent", "priority": "medium"},
                needs_escalation=True,
            )
        return _done()

    return _done()


def _done() -> ToolDecision:
    return ToolDecision(tool_name=None, tool_reason="Ready to generate the final response.", tool_input={})


def _extract_order_code(message: str) -> str | None:
    match = _ORDER_CODE_RE.search(message)
    return match.group(0).upper() if match else None


def _extract_customer_code(message: str) -> str | None:
    match = _CUSTOMER_CODE_RE.search(message)
    return match.group(0).upper() if match else None
