"""
Mock final response generator (Task 4 from the spec).

Used when DEMO_MODE=true (or no ANTHROPIC_API_KEY is set). Composes a
grounded customer-facing response from the same inputs the real Claude
path uses: the message, intent, retrieved policy chunks, tool results,
and the escalation decision. Deliberately template-based rather than
freeform, so its behavior is fully deterministic and testable:

  - Never invents order/payment data: only states facts that came from a
    tool result dict, quoting the literal fields.
  - Never promises a refund unless a create_refund_request tool result is
    present in tool_results.
  - Always includes an escalation_notice when escalated=True.
  - Falls back to a generic "let me connect you with a specialist"
    response if no policy and no tool result is available at all.
"""

from app.models import IntentType
from app.schemas import FinalResponse


def mock_generate_response(
    message: str,
    intent: IntentType,
    retrieved_chunks: list[dict],
    tool_results: dict,
    escalated: bool,
    escalation_reasons: list[str],
    created_ticket_code: str | None,
    created_refund_request: dict | None,
) -> FinalResponse:
    policy_basis = None
    if retrieved_chunks:
        top = retrieved_chunks[0]
        policy_basis = f"{top['document_title']}: {top['chunk_text'][:160]}"

    escalation_notice = None
    if escalated:
        escalation_notice = (
            "I've flagged this for a member of our human support team to review"
            + (f" (ticket {created_ticket_code})" if created_ticket_code else "")
            + ". They'll follow up with you directly."
        )

    if intent == IntentType.ORDER_STATUS:
        return _order_status_response(tool_results, escalated, escalation_notice, policy_basis)

    if intent == IntentType.REFUND_REQUEST:
        return _refund_response(
            retrieved_chunks, tool_results, created_refund_request, escalated, escalation_notice, policy_basis
        )

    if intent == IntentType.RETURN_REQUEST:
        return _policy_grounded_response(
            "return",
            retrieved_chunks,
            escalated,
            escalation_notice,
            policy_basis,
            action_taken="Looked up the return policy." if retrieved_chunks else "",
        )

    if intent == IntentType.PAYMENT_ISSUE:
        return _payment_response(tool_results, created_ticket_code, escalated, escalation_notice, policy_basis)

    if intent == IntentType.ACCOUNT_ISSUE:
        return _policy_grounded_response(
            "account",
            retrieved_chunks,
            escalated,
            escalation_notice,
            policy_basis,
            action_taken="Looked up the account help policy." if retrieved_chunks else "",
            ticket_code=created_ticket_code,
        )

    if intent == IntentType.CANCELLATION:
        return FinalResponse(
            response_text=(
                "I've noted your cancellation request"
                + (f" and opened ticket {created_ticket_code} so our fulfillment team can process it." if created_ticket_code else ".")
            ),
            action_taken=f"Created ticket {created_ticket_code}." if created_ticket_code else "Logged the request.",
            next_step="Our team will confirm the cancellation by email.",
            policy_basis=policy_basis,
            escalation_notice=escalation_notice,
        )

    if intent == IntentType.COMPLAINT:
        return FinalResponse(
            response_text=(
                "I'm sorry to hear about your experience. I've escalated this to our support team "
                "so a human agent can address it directly."
            ),
            action_taken="Escalated to human support.",
            next_step="A support team member will reach out as soon as possible.",
            policy_basis=None,
            escalation_notice=escalation_notice or "This has been escalated to a human agent.",
        )

    if intent in (IntentType.GENERAL_FAQ, IntentType.PRODUCT_QUESTION):
        return _policy_grounded_response(
            "general", retrieved_chunks, escalated, escalation_notice, policy_basis, action_taken=""
        )

    # unknown intent
    return FinalResponse(
        response_text=(
            "I want to make sure I get this right for you, so I'm connecting you with a member of "
            "our support team who can help further."
        ),
        action_taken="Escalated due to unclear intent.",
        next_step="A support specialist will follow up with you shortly.",
        policy_basis=None,
        escalation_notice=escalation_notice or "This has been escalated because I couldn't confidently understand the request.",
    )


def _order_status_response(tool_results, escalated, escalation_notice, policy_basis) -> FinalResponse:
    order = tool_results.get("get_order_status")
    if not order or order.get("error"):
        return FinalResponse(
            response_text="Could you share your order number (e.g. ORD-1001) so I can look up its status?",
            action_taken="No order ID was provided or found.",
            next_step="Reply with your order number to continue.",
            policy_basis=policy_basis,
            escalation_notice=escalation_notice,
        )

    text = (
        f"Your order ({order['order_code']}) is currently '{order['status']}'."
    )
    if order.get("tracking_number"):
        text += f" Tracking number: {order['tracking_number']} via {order.get('carrier', 'our carrier')}."
    if order.get("delivery_estimate"):
        text += f" Estimated delivery: {order['delivery_estimate']}."

    return FinalResponse(
        response_text=text,
        action_taken=f"Checked order status for {order['order_code']}.",
        next_step="Let me know if you need anything else with this order.",
        policy_basis=policy_basis,
        escalation_notice=escalation_notice,
    )


def _refund_response(retrieved_chunks, tool_results, created_refund_request, escalated, escalation_notice, policy_basis) -> FinalResponse:
    order = tool_results.get("get_order_status")

    if created_refund_request:
        text = (
            f"I've started a refund request for your order ({created_refund_request['refund_request_id']}). "
            f"It's pending review and typically takes {created_refund_request['estimated_processing_days']} business days."
        )
        return FinalResponse(
            response_text=text,
            action_taken=f"Created refund request {created_refund_request['refund_request_id']}.",
            next_step="You'll receive a confirmation email once the refund is processed.",
            policy_basis=policy_basis,
            escalation_notice=escalation_notice,
        )

    if escalated:
        text = (
            "Based on the order details, this refund needs a closer look from our team before it can be approved."
        )
        return FinalResponse(
            response_text=text,
            action_taken="Escalated for manual refund review.",
            next_step="Our team will follow up with a decision.",
            policy_basis=policy_basis,
            escalation_notice=escalation_notice,
        )

    if order and order.get("error"):
        return FinalResponse(
            response_text="Could you share your order number so I can check refund eligibility?",
            action_taken="No valid order found.",
            next_step="Reply with your order number to continue.",
            policy_basis=policy_basis,
            escalation_notice=escalation_notice,
        )

    if retrieved_chunks:
        return FinalResponse(
            response_text=f"Here's our refund policy: {retrieved_chunks[0]['chunk_text']}",
            action_taken="Answered from the refund policy.",
            next_step="Let me know your order number if you'd like me to check eligibility.",
            policy_basis=policy_basis,
            escalation_notice=escalation_notice,
        )

    return FinalResponse(
        response_text="Let me connect you with a specialist to help with your refund.",
        action_taken="No policy or order data available.",
        next_step="A team member will follow up.",
        policy_basis=None,
        escalation_notice=escalation_notice,
    )


def _payment_response(tool_results, created_ticket_code, escalated, escalation_notice, policy_basis) -> FinalResponse:
    payment = tool_results.get("get_payment_status")

    if payment and payment.get("status") == "duplicate_charge":
        text = (
            "I can see a duplicate charge on this order. I've opened a ticket"
            + (f" ({created_ticket_code})" if created_ticket_code else "")
            + " for our billing team to verify and refund the extra charge."
        )
        return FinalResponse(
            response_text=text,
            action_taken=f"Created ticket {created_ticket_code} and escalated to billing." if created_ticket_code else "Escalated to billing.",
            next_step="Our billing team will confirm by email once resolved.",
            policy_basis=policy_basis,
            escalation_notice=escalation_notice,
        )

    if payment and not payment.get("error"):
        text = f"Your payment status is currently '{payment['status']}' for {payment.get('amount')} {payment.get('currency', '')}.".strip()
        return FinalResponse(
            response_text=text,
            action_taken="Checked payment status.",
            next_step="Let me know if you'd like more detail.",
            policy_basis=policy_basis,
            escalation_notice=escalation_notice,
        )

    if policy_basis:
        return FinalResponse(
            response_text=f"Here's what our payment policy says: {policy_basis.split(': ', 1)[-1]}",
            action_taken="Answered from the payment FAQ.",
            next_step="Let me know your order number if you'd like me to check a specific payment.",
            policy_basis=policy_basis,
            escalation_notice=escalation_notice,
        )

    return FinalResponse(
        response_text="Let me connect you with a specialist to help with this payment issue.",
        action_taken="No payment data or policy available.",
        next_step="A team member will follow up.",
        policy_basis=None,
        escalation_notice=escalation_notice,
    )


def _policy_grounded_response(
    topic: str,
    retrieved_chunks,
    escalated,
    escalation_notice,
    policy_basis,
    action_taken: str,
    ticket_code: str | None = None,
) -> FinalResponse:
    if not retrieved_chunks:
        return FinalResponse(
            response_text="I couldn't find specific policy information for that - let me connect you with a specialist.",
            action_taken="No relevant policy found.",
            next_step="A team member will follow up.",
            policy_basis=None,
            escalation_notice=escalation_notice or "Escalated because no matching policy was found.",
        )

    top = retrieved_chunks[0]
    text = top["chunk_text"]
    if ticket_code:
        text += f" I've also opened ticket {ticket_code} so our team can follow up if needed."

    return FinalResponse(
        response_text=text,
        action_taken=action_taken or f"Answered using {top['document_title']}.",
        next_step="Let me know if you have any other questions.",
        policy_basis=policy_basis,
        escalation_notice=escalation_notice,
    )
