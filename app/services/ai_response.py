"""
AI final response generation service (Task 4 from the spec).

Generates the grounded customer-facing response from message + intent +
retrieved policy + tool results + escalation result. Forced tool-use,
validated against FinalResponse. Falls back to a safe generic
"connecting you with a specialist" response on any failure - never lets
a broken AI call surface as an empty or malformed reply to the customer.

Response quality rules from the spec, enforced via the system prompt:
  1. Be clear.
  2. Be polite.
  3. Do not invent order/payment data.
  4. Do not promise a refund unless eligible.
  5. Do not expose internal system details.
  6. Escalate sensitive/high-risk cases (the escalation decision is
     passed in already-made; this stage just has to communicate it).
"""

import logging

from app.config import settings
from app.models import IntentType
from app.schemas import FinalResponse

logger = logging.getLogger("support_bot.ai_response")


RESPONSE_SYSTEM_PROMPT = """You are the final response-generation stage of a customer support AI agent.
Write the customer-facing reply using ONLY the information provided to you
in this message - the customer's message, the detected intent, any
retrieved policy text, and any tool results. Do not use outside knowledge
about this fictional company.

Rules:
  1. Be clear and polite.
  2. Never invent order status, payment status, or any business data that
     wasn't given to you in a tool result.
  3. Never promise a refund unless a refund request result was provided.
  4. Never expose internal system details (tool names, database fields,
     internal IDs beyond customer-facing codes like order/ticket numbers).
  5. If this case was escalated, clearly tell the customer a human will
     follow up - do not hide that from them.
  6. If no policy or tool data is available to answer the question,
     say so honestly and explain a specialist will follow up, rather
     than guessing.

Always respond by calling the submit_final_response tool. Never respond
with plain text.
"""

RESPONSE_TOOL = {
    "name": "submit_final_response",
    "description": "Submit the final customer-facing support response.",
    "input_schema": {
        "type": "object",
        "properties": {
            "response_text": {"type": "string", "description": "The message shown to the customer."},
            "action_taken": {"type": "string", "description": "Brief internal note on what was done (ticket created, order checked, etc.)."},
            "next_step": {"type": "string", "description": "What happens next."},
            "policy_basis": {"type": ["string", "null"], "description": "Which policy/source this answer is grounded in, if any."},
            "escalation_notice": {"type": ["string", "null"], "description": "Customer-facing note if this was escalated to a human."},
        },
        "required": ["response_text", "action_taken", "next_step", "policy_basis", "escalation_notice"],
    },
}


def _fallback(reason: str) -> FinalResponse:
    return FinalResponse(
        response_text="I want to make sure you get accurate help, so I'm connecting you with a member of our support team.",
        action_taken="Response generation failed; escalated defensively.",
        next_step="A support specialist will follow up with you shortly.",
        policy_basis=None,
        escalation_notice="This has been escalated to a human agent.",
    )


def _build_prompt(
    message: str,
    intent: IntentType,
    retrieved_chunks: list[dict],
    tool_results: dict,
    escalated: bool,
    escalation_reasons: list[str],
) -> str:
    lines = [f"Customer message: {message}", f"Detected intent: {intent.value}"]

    if retrieved_chunks:
        lines.append("\nRetrieved policy:")
        for chunk in retrieved_chunks:
            lines.append(f"- [{chunk['document_title']}] {chunk['chunk_text']}")
    else:
        lines.append("\nNo relevant policy was found in the knowledge base.")

    if tool_results:
        lines.append("\nTool results:")
        for tool_name, output in tool_results.items():
            lines.append(f"- {tool_name}: {output}")

    lines.append(f"\nEscalated to human: {escalated}")
    if escalated:
        lines.append(f"Escalation reasons: {', '.join(escalation_reasons)}")

    return "\n".join(lines)


def generate_with_claude(
    message: str,
    intent: IntentType,
    retrieved_chunks: list[dict],
    tool_results: dict,
    escalated: bool,
    escalation_reasons: list[str],
) -> tuple[FinalResponse, dict]:
    import anthropic

    client = anthropic.Anthropic(api_key=settings.anthropic_api_key)
    prompt = _build_prompt(message, intent, retrieved_chunks, tool_results, escalated, escalation_reasons)

    try:
        response = client.messages.create(
            model=settings.anthropic_model,
            max_tokens=1024,
            system=RESPONSE_SYSTEM_PROMPT,
            tools=[RESPONSE_TOOL],
            tool_choice={"type": "tool", "name": "submit_final_response"},
            messages=[{"role": "user", "content": prompt}],
        )
    except Exception as exc:
        logger.error("Anthropic response generation call failed: %s", exc)
        return _fallback(f"API call failed: {exc}"), {"error": str(exc), "mode": "claude"}

    tool_use = next((b for b in response.content if getattr(b, "type", None) == "tool_use"), None)
    if tool_use is None:
        return _fallback("model did not return structured output"), {"error": "no tool_use block", "mode": "claude"}

    try:
        result = FinalResponse.model_validate(tool_use.input)
    except Exception as exc:
        logger.error("Final response output failed schema validation: %s", exc)
        return _fallback(f"schema validation failed: {exc}"), {
            "error": str(exc),
            "mode": "claude",
            "raw_input": tool_use.input,
        }

    return result, {"mode": "claude", "raw_input": tool_use.input}


def generate_response(
    message: str,
    intent: IntentType,
    retrieved_chunks: list[dict],
    tool_results: dict,
    escalated: bool,
    escalation_reasons: list[str],
    created_ticket_code: str | None = None,
    created_refund_request: dict | None = None,
) -> tuple[FinalResponse, dict]:
    """Main entrypoint. Uses the mock generator when DEMO_MODE=true or no
    API key is configured."""
    if settings.demo_mode or not settings.anthropic_api_key:
        from app.services.mock_response import mock_generate_response

        result = mock_generate_response(
            message,
            intent,
            retrieved_chunks,
            tool_results,
            escalated,
            escalation_reasons,
            created_ticket_code,
            created_refund_request,
        )
        return result, {"mode": "mock"}

    return generate_with_claude(message, intent, retrieved_chunks, tool_results, escalated, escalation_reasons)
