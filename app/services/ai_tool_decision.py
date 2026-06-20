"""
AI tool-decision service (Task 3 from the spec).

Given the conversation context (message, intent, retrieved knowledge, and
tool results already collected this turn), decides the next tool to call -
or signals "ready to respond" via tool_name=None. Forced tool-use, never
free text, validated against the ToolDecision schema. Falls back to a
safe "stop and escalate" decision on any failure.

This is called repeatedly by the agent loop (app/services/agent.py) until
tool_name comes back None - that loop, not this function, is what makes
the system agentic rather than a single-shot classifier.
"""

import logging

from app.config import settings
from app.models import IntentType, ToolName
from app.schemas import ToolDecision

logger = logging.getLogger("support_bot.ai_tool_decision")


TOOL_DECISION_SYSTEM_PROMPT = """You are the tool-decision stage of a customer support AI agent.
You decide ONE next action at a time. You will be called repeatedly with
an updated context (including results of tools already called this turn)
until you decide no more tools are needed.

Available tools:
  search_knowledge_base   - retrieve company policy (refund/return/shipping/payment/account/warranty)
  get_order_status         - look up a mock order by its code (e.g. ORD-1001)
  get_customer_profile      - look up a mock customer profile and risk flags
  get_payment_status         - look up a mock payment's status for an order
  create_support_ticket       - open a ticket for human follow-up
  create_refund_request        - start a refund request (only for eligible, non-high-value cases)
  escalate_to_human              - flag this case for a human agent

Rules you must follow:
  1. Always search_knowledge_base before answering a policy question (refund, return, shipping, payment, account, warranty). Never answer policy from memory.
  2. Always look up real data (get_order_status / get_customer_profile / get_payment_status) before answering anything order/account/payment-specific. Never invent order or payment status.
  3. Duplicate charges must always be escalated to a human - never resolved by your own judgment.
  4. Never approve a refund automatically for a high-value order (over 300 in the order's currency) - escalate instead.
  5. Angry customers, legal threats, or requests for a manager should escalate immediately.
  6. If you have already gathered what you need, return tool_name=null to signal you're ready to generate the final response.
  7. Do not call the same tool with the same input twice in one turn.

Always respond by calling the submit_tool_decision tool. Never respond with plain text.
"""

TOOL_DECISION_TOOL = {
    "name": "submit_tool_decision",
    "description": "Submit the next tool-call decision, or null to finish.",
    "input_schema": {
        "type": "object",
        "properties": {
            "tool_name": {
                "type": ["string", "null"],
                "enum": [t.value for t in ToolName] + [None],
            },
            "tool_reason": {"type": "string"},
            "tool_input": {"type": "object"},
            "needs_escalation": {"type": "boolean"},
        },
        "required": ["tool_name", "tool_reason", "tool_input", "needs_escalation"],
    },
}


def _fallback_escalate(reason: str) -> ToolDecision:
    return ToolDecision(
        tool_name=ToolName.ESCALATE_TO_HUMAN,
        tool_reason=f"Tool-decision AI call failed ({reason}) - escalating defensively rather than guessing.",
        tool_input={"reason": "tool_decision_failure"},
        needs_escalation=True,
    )


def _build_context_message(
    message: str,
    intent: IntentType,
    retrieved_chunks: list[dict],
    already_called: list[ToolName],
    tool_results: dict,
) -> str:
    lines = [f"Customer message: {message}", f"Detected intent: {intent.value}"]

    if retrieved_chunks:
        lines.append("\nRetrieved knowledge so far:")
        for chunk in retrieved_chunks:
            lines.append(f"- [{chunk['document_title']}] {chunk['chunk_text']}")

    if already_called:
        lines.append("\nTools already called this turn:")
        for tool_name in already_called:
            result = tool_results.get(tool_name.value, {})
            lines.append(f"- {tool_name.value} -> {result}")
    else:
        lines.append("\nNo tools called yet this turn.")

    return "\n".join(lines)


def decide_with_claude(
    message: str,
    intent: IntentType,
    retrieved_chunks: list[dict],
    already_called: list[ToolName],
    tool_results: dict,
) -> tuple[ToolDecision, dict]:
    import anthropic

    client = anthropic.Anthropic(api_key=settings.anthropic_api_key)
    context_message = _build_context_message(message, intent, retrieved_chunks, already_called, tool_results)

    try:
        response = client.messages.create(
            model=settings.anthropic_model,
            max_tokens=512,
            system=TOOL_DECISION_SYSTEM_PROMPT,
            tools=[TOOL_DECISION_TOOL],
            tool_choice={"type": "tool", "name": "submit_tool_decision"},
            messages=[{"role": "user", "content": context_message}],
        )
    except Exception as exc:
        logger.error("Anthropic tool decision call failed: %s", exc)
        return _fallback_escalate(f"API call failed: {exc}"), {"error": str(exc), "mode": "claude"}

    tool_use = next((b for b in response.content if getattr(b, "type", None) == "tool_use"), None)
    if tool_use is None:
        return _fallback_escalate("model did not return structured output"), {
            "error": "no tool_use block",
            "mode": "claude",
        }

    try:
        result = ToolDecision.model_validate(tool_use.input)
    except Exception as exc:
        logger.error("Tool decision output failed schema validation: %s", exc)
        return _fallback_escalate(f"schema validation failed: {exc}"), {
            "error": str(exc),
            "mode": "claude",
            "raw_input": tool_use.input,
        }

    return result, {"mode": "claude", "raw_input": tool_use.input}


def decide_next_tool(
    message: str,
    intent: IntentType,
    needs_escalation: bool,
    risk_level: str,
    retrieved_chunks: list[dict],
    already_called: list[ToolName],
    tool_results: dict,
) -> tuple[ToolDecision, dict]:
    """Main entrypoint. Uses the mock decision logic when DEMO_MODE=true or
    no API key is configured."""
    if settings.demo_mode or not settings.anthropic_api_key:
        from app.services.mock_tool_decision import mock_decide_next_tool

        result = mock_decide_next_tool(message, intent, needs_escalation, risk_level, already_called, tool_results)
        return result, {"mode": "mock"}

    return decide_with_claude(message, intent, retrieved_chunks, already_called, tool_results)
