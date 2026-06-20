"""
AI intent classification service (Task 1 from the spec).

Classifies a customer message into one of the 10 intents, with confidence,
required_data, risk_level, needs_tool, and needs_escalation - via forced
tool-use (never free text), validated against the IntentClassification
schema. Any failure (API error, missing tool_use, schema validation
error) falls back to a safe low-confidence "unknown" result rather than
crashing, mirroring the pattern in Projects 1 and 2's ai_analysis.py /
ai_document.py.

Confidence routing rules (enforced by the caller, not here):
  >= 0.80          -> continue workflow automatically
  0.60 - 0.79      -> continue but flag for review
  < 0.60           -> ask for clarification or escalate
  intent "unknown" -> escalate or create a ticket
"""

import logging

from app.config import settings
from app.models import IntentType
from app.schemas import IntentClassification

logger = logging.getLogger("support_bot.ai_intent")


INTENT_SYSTEM_PROMPT = """You are the intent classification stage of a customer support AI agent.
Read the customer's message and classify it into exactly one of these intents:

  order_status      - asking where an order is, tracking, delivery status
  refund_request     - asking for money back
  return_request      - asking how to send an item back / exchange
  account_issue       - login, password, locked account, email change, suspicious login
  payment_issue       - failed/declined payment, duplicate charge, billing dispute, receipt request
  cancellation         - wants to cancel an order
  complaint            - angry, frustrated, wants a manager, legal threats, general dissatisfaction
  product_question     - asking about a product's features/specs/compatibility
  general_faq          - shipping times, warranty terms, contact info, company policy questions
  unknown               - doesn't fit any of the above, or is too vague to classify

Also determine:
  - confidence: 0.0-1.0, how sure you are. Be conservative - reserve 0.80+
    for genuinely unambiguous messages.
  - required_data: what information (e.g. "order_id", "email_or_customer_id")
    is needed to act on this request but is missing from the message.
  - risk_level: "low", "medium", or "high". High risk includes: angry/legal
    language, payment disputes, duplicate charges, account security issues,
    high-value refund requests.
  - needs_tool: true if answering this will require looking up business
    data (order/customer/payment) rather than just policy knowledge.
  - needs_escalation: true if this should go to a human rather than being
    fully handled by the AI (e.g. legal threats, angry customers,
    duplicate charges, suspicious account activity).

Always respond by calling the submit_intent_classification tool. Never
respond with plain text.
"""

INTENT_TOOL = {
    "name": "submit_intent_classification",
    "description": "Submit the intent classification for a customer support message.",
    "input_schema": {
        "type": "object",
        "properties": {
            "intent": {
                "type": "string",
                "enum": [t.value for t in IntentType],
            },
            "confidence": {"type": "number", "description": "0.0 to 1.0"},
            "required_data": {
                "type": "array",
                "items": {"type": "string"},
                "description": "Missing information needed to act on this request, e.g. ['order_id']",
            },
            "risk_level": {"type": "string", "enum": ["low", "medium", "high"]},
            "needs_tool": {"type": "boolean"},
            "needs_escalation": {"type": "boolean"},
        },
        "required": ["intent", "confidence", "required_data", "risk_level", "needs_tool", "needs_escalation"],
    },
}


def _fallback(reason: str) -> IntentClassification:
    return IntentClassification(
        intent=IntentType.UNKNOWN,
        confidence=0.0,
        required_data=[],
        risk_level="medium",
        needs_tool=False,
        needs_escalation=True,
    )


def classify_with_claude(message: str) -> tuple[IntentClassification, dict]:
    """Call Claude to classify intent. Returns (result, raw_response)."""
    import anthropic

    client = anthropic.Anthropic(api_key=settings.anthropic_api_key)

    try:
        response = client.messages.create(
            model=settings.anthropic_model,
            max_tokens=512,
            system=INTENT_SYSTEM_PROMPT,
            tools=[INTENT_TOOL],
            tool_choice={"type": "tool", "name": "submit_intent_classification"},
            messages=[{"role": "user", "content": message}],
        )
    except Exception as exc:
        logger.error("Anthropic intent classification call failed: %s", exc)
        return _fallback(f"API call failed: {exc}"), {"error": str(exc), "mode": "claude"}

    tool_use = next((b for b in response.content if getattr(b, "type", None) == "tool_use"), None)
    if tool_use is None:
        return _fallback("model did not return structured output"), {"error": "no tool_use block", "mode": "claude"}

    try:
        result = IntentClassification.model_validate(tool_use.input)
    except Exception as exc:
        logger.error("Intent classification output failed schema validation: %s", exc)
        return _fallback(f"schema validation failed: {exc}"), {
            "error": str(exc),
            "mode": "claude",
            "raw_input": tool_use.input,
        }

    return result, {"mode": "claude", "raw_input": tool_use.input}


def classify_intent(message: str) -> tuple[IntentClassification, dict]:
    """Main entrypoint. Uses the mock classifier when DEMO_MODE=true or no
    API key is configured."""
    if settings.demo_mode or not settings.anthropic_api_key:
        from app.services.mock_intent import mock_classify_intent

        return mock_classify_intent(message), {"mode": "mock"}

    return classify_with_claude(message)
