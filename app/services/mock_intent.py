"""
Mock intent classifier: keyword/regex rule-based.

Used when DEMO_MODE=true (or no ANTHROPIC_API_KEY is set), so the full
workflow - classify -> retrieve -> tool-decide -> respond -> escalate -
works without any AI credentials. Tuned against the example customer
phrases in the project spec for each of the 10 intents.

This is NOT a replacement for the real classifier in ai_intent.py - it
exists only to produce plausible, schema-valid structured output for
demos and tests.
"""

import re

from app.models import IntentType, RiskLevel
from app.schemas import IntentClassification

# Each rule is (regex pattern, IntentType, base_confidence, risk_level,
# needs_tool, needs_escalation). Order matters - more specific/high-risk
# patterns are checked first so e.g. "angry + refund" reads as a complaint,
# not a plain refund_request.
_RULES: list[tuple[str, IntentType, float, RiskLevel, bool, bool]] = [
    # --- Complaint / escalation-triggering language (checked first) ---
    (
        r"\b(unacceptable|ridiculous|furious|speak to (a )?manager|talk to (a )?manager|"
        r"this is (terrible|awful|disgusting)|worst (service|experience)|lawsuit|sue you|legal action|"
        r"my lawyer|file a complaint)\b",
        IntentType.COMPLAINT,
        0.93,
        RiskLevel.HIGH,
        False,
        True,
    ),
    # --- Payment issues (checked before refund, since "charged twice" is
    #     a payment issue, not a refund request) ---
    (
        r"\b(charged twice|double charged|duplicate charge|charged me twice)\b",
        IntentType.PAYMENT_ISSUE,
        0.95,
        RiskLevel.HIGH,
        True,
        True,
    ),
    (
        r"\b(payment (failed|declined)|card (was )?declined|card (was )?rejected|"
        r"payment (issue|problem)|billing (issue|problem)|payment receipt|charged incorrectly)\b",
        IntentType.PAYMENT_ISSUE,
        0.88,
        RiskLevel.MEDIUM,
        True,
        False,
    ),
    # --- Account issues ---
    (
        r"\b(suspicious login|account (was )?hacked|someone (logged|signed) (in|into)|"
        r"didn'?t (log ?in|authorize)|unauthorized (login|access)|without my permission)\b",
        IntentType.ACCOUNT_ISSUE,
        0.9,
        RiskLevel.HIGH,
        True,
        True,
    ),
    (
        r"\b(can'?t log ?in|cannot log ?in|forgot (my )?password|reset (my )?password|"
        r"account (is )?locked|locked out|change (my )?email|account (is )?suspended)\b",
        IntentType.ACCOUNT_ISSUE,
        0.9,
        RiskLevel.MEDIUM,
        True,
        False,
    ),
    # --- Cancellation ---
    (
        r"\b(cancel (my )?order|want to cancel|cancel (and|&) refund|cancellation)\b",
        IntentType.CANCELLATION,
        0.87,
        RiskLevel.MEDIUM,
        True,
        False,
    ),
    # --- Refund / return ---
    (
        r"\b(refunds?|money back|reimburse)\b",
        IntentType.REFUND_REQUEST,
        0.88,
        RiskLevel.MEDIUM,
        True,
        False,
    ),
    (
        r"\b(return\b.*\bitem|how do i return|return policy|send (this|it) back|"
        r"arrived damaged|item (was )?damaged|wrong item)\b",
        IntentType.RETURN_REQUEST,
        0.87,
        RiskLevel.MEDIUM,
        True,
        False,
    ),
    # --- Order status ---
    (
        r"\b(where is my order|track(ing)? (my )?(order|package)?|has my order shipped|"
        r"delivery (status|is late)|order (status|hasn'?t arrived)|tracking number)\b",
        IntentType.ORDER_STATUS,
        0.92,
        RiskLevel.LOW,
        True,
        False,
    ),
    # --- Product question ---
    (
        r"\b(product (question|details|specs?)|how (do|does) (this|it) work|"
        r"is (this|it) compatible|what (size|color|material))\b",
        IntentType.PRODUCT_QUESTION,
        0.8,
        RiskLevel.LOW,
        False,
        False,
    ),
    # --- General FAQ ---
    (
        r"\b(delivery times?|warranty policy|contact support|ship internationally|"
        r"business hours|how (do i|can i) contact|what is your policy)\b",
        IntentType.GENERAL_FAQ,
        0.85,
        RiskLevel.LOW,
        True,
        False,
    ),
]


def mock_classify_intent(message: str) -> IntentClassification:
    """Classify a customer message into one of the 10 intents using
    ordered regex rules. Falls back to UNKNOWN with low confidence if
    nothing matches, per the spec's "Unknown -> escalate or create ticket"
    rule.
    """
    lowered = message.lower()

    for pattern, intent, confidence, risk, needs_tool, needs_escalation in _RULES:
        if re.search(pattern, lowered):
            required_data = _infer_required_data(intent, message)
            return IntentClassification(
                intent=intent,
                confidence=confidence,
                required_data=required_data,
                risk_level=risk,
                needs_tool=needs_tool,
                needs_escalation=needs_escalation,
            )

    return IntentClassification(
        intent=IntentType.UNKNOWN,
        confidence=0.35,
        required_data=[],
        risk_level=RiskLevel.MEDIUM,
        needs_tool=False,
        needs_escalation=True,
    )


_ORDER_CODE_RE = re.compile(r"\bORD-\d{4,}\b", re.IGNORECASE)
_CUSTOMER_CODE_RE = re.compile(r"\bCUST-\d{4,}\b", re.IGNORECASE)
_EMAIL_RE = re.compile(r"\b[\w.+-]+@[\w-]+\.[\w.-]+\b")


def _infer_required_data(intent: IntentType, message: str) -> list[str]:
    """Best-effort guess at what data this request will need, based on
    intent type and whether identifiers are already present in the message.
    """
    required = []

    has_order_code = bool(_ORDER_CODE_RE.search(message))
    has_customer_code = bool(_CUSTOMER_CODE_RE.search(message))
    has_email = bool(_EMAIL_RE.search(message))

    if intent in (IntentType.ORDER_STATUS, IntentType.REFUND_REQUEST, IntentType.RETURN_REQUEST, IntentType.CANCELLATION):
        if not has_order_code:
            required.append("order_id")
    if intent == IntentType.PAYMENT_ISSUE:
        if not has_order_code:
            required.append("order_id")
    if intent == IntentType.ACCOUNT_ISSUE:
        if not has_email and not has_customer_code:
            required.append("email_or_customer_id")

    return required
