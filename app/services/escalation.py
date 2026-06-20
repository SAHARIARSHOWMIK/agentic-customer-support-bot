"""
Escalation rule engine.

Phase 5's mock/real tool-decision logic already escalates in a few
specific cases (angry complaint, duplicate charge, high-value refund,
lost order, security-sensitive account issue). This module is the
single, centralized place that evaluates *all* escalation conditions from
the spec - including ones that aren't naturally tool-decision-shaped, like
"AI confidence is low" or "knowledge base retrieval came up empty" - and
is the last checkpoint before a response is finalized (Stage 7 in the
spec: "Escalation check").

Why a separate engine instead of relying solely on the tool-decision
loop: the tool-decision AI can fail, be wrong, or be running in a degraded
mock mode - this is the safety net that catches anything it missed, using
plain deterministic rules that don't depend on AI judgment at all.
"""

from dataclasses import dataclass, field

from app.config import settings
from app.models import IntentType, RiskLevel, ToolCallStatus


@dataclass
class EscalationCheckResult:
    should_escalate: bool
    reasons: list[str] = field(default_factory=list)

    def add(self, reason: str) -> None:
        self.should_escalate = True
        self.reasons.append(reason)


def check_escalation(
    *,
    intent: IntentType,
    intent_confidence: float,
    risk_level: RiskLevel,
    message: str,
    retrieved_chunks: list[dict],
    tool_results: dict,
    tool_statuses: list[ToolCallStatus],
    already_escalated: bool,
    refund_amount: float | None = None,
) -> EscalationCheckResult:
    """Evaluate every escalation condition from the spec's section 12/7
    rule tables. Returns should_escalate=True if ANY condition is met,
    with every matching reason listed (not just the first).

    This function is intentionally cheap and deterministic - it never
    calls an AI model - so it can act as a reliable final safety check
    regardless of whether upstream AI calls succeeded, failed, or were
    running in mock mode.
    """
    result = EscalationCheckResult(should_escalate=already_escalated)
    if already_escalated:
        result.reasons.append("already_escalated_by_tool_decision")

    lowered = message.lower()

    # 1. Low AI confidence
    if intent_confidence < settings.intent_review_threshold:
        result.add(f"low_confidence (confidence={intent_confidence:.2f} < {settings.intent_review_threshold})")

    # 2. Unknown intent
    if intent == IntentType.UNKNOWN:
        result.add("unknown_intent")

    # 3. Angry customer / legal complaint
    if _matches_any(lowered, ["unacceptable", "ridiculous", "furious", "lawsuit", "sue you", "legal action", "my lawyer"]):
        result.add("angry_or_legal_language")

    # 4. Customer explicitly asks for a manager/human
    if _matches_any(lowered, ["speak to a manager", "talk to a manager", "speak to a human", "real person", "human agent"]):
        result.add("customer_requested_human")

    # 5. Payment dispute / duplicate charge
    if _matches_any(lowered, ["charged twice", "double charged", "duplicate charge"]):
        result.add("payment_dispute_or_duplicate_charge")
    for tool_name, tool_output in tool_results.items():
        if isinstance(tool_output, dict) and tool_output.get("status") == "duplicate_charge":
            result.add("duplicate_charge_confirmed_by_tool")
        if isinstance(tool_output, dict) and tool_output.get("status") == "chargeback":
            result.add("chargeback_confirmed_by_tool")

    # 6. High-value refund
    if refund_amount is not None and refund_amount > settings.high_value_refund_threshold:
        result.add(f"high_value_refund (amount={refund_amount} > {settings.high_value_refund_threshold})")

    # 7. Missing/lost order data, or order in a risky state
    for tool_name, tool_output in tool_results.items():
        if isinstance(tool_output, dict) and tool_output.get("status") in ("lost", "delayed"):
            result.add(f"order_status_{tool_output['status']}")

    # 8. Account identity / security issue
    if _matches_any(
        lowered,
        [
            "suspicious login",
            "account hacked",
            "someone logged in",
            "someone logged into",
            "someone signed in",
            "someone signed into",
            "without my permission",
            "didn't log in",
            "didn't authorize",
            "unauthorized access",
        ],
    ):
        result.add("account_security_issue")

    # 9. Knowledge base retrieval found nothing relevant (policy not found)
    intent_needs_policy = intent in (
        IntentType.REFUND_REQUEST,
        IntentType.RETURN_REQUEST,
        IntentType.ACCOUNT_ISSUE,
        IntentType.PAYMENT_ISSUE,
        IntentType.GENERAL_FAQ,
        IntentType.PRODUCT_QUESTION,
    )
    if intent_needs_policy and not retrieved_chunks:
        result.add("policy_not_found")

    # 10. Any tool call failed this turn
    if ToolCallStatus.FAILED in tool_statuses:
        result.add("tool_call_failed")

    return result


def _matches_any(text: str, phrases: list[str]) -> bool:
    return any(phrase in text for phrase in phrases)
