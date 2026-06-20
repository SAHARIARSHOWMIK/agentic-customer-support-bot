"""
Full workflow tests from the spec's testing plan:
  1. FAQ answered without ticket
  2. Order status answered with order tool
  3. Refund request uses policy and order tool
  4. Payment issue creates ticket
  5. Escalated case appears in ticket dashboard
  6. All steps are logged

These exercise the complete chain built in Phases 1-7: chat endpoint ->
intent classification -> agent tool loop -> escalation check -> response
generation -> ticket creation -> audit log, using the real seeded mock
business data and knowledge base (not isolated unit mocks).
"""

from tests.conftest import chat


def test_faq_answered_without_ticket(seeded_client):
    result = chat(seeded_client, "Do you offer refunds?", customer_code="CUST-1004")

    assert result["conversation"]["final_intent"] == "refund_request"
    assert result["conversation"]["escalated"] is False
    assert result["response_text"]

    tickets = seeded_client.get("/tickets", params={"customer_id": result["conversation"]["customer_id"]}).json()
    assert tickets == []


def test_order_status_answered_with_order_tool(seeded_client):
    result = chat(seeded_client, "Where is my order ORD-1001?", customer_code="CUST-1001")

    assert result["conversation"]["final_intent"] == "order_status"
    assert "shipped" in result["response_text"].lower()

    tool_calls = seeded_client.get(
        "/tool-call-logs", params={"conversation_id": result["conversation"]["id"], "tool_name": "get_order_status"}
    ).json()
    assert len(tool_calls) == 1
    assert tool_calls[0]["status"] == "success"
    assert tool_calls[0]["tool_output"]["order_code"] == "ORD-1001"


def test_refund_request_uses_policy_and_order_tool(seeded_client):
    # ORD-1001 is low-value (89.99), so this should auto-create a refund
    # request rather than escalate.
    result = chat(seeded_client, "I want a refund for order ORD-1001.", customer_code="CUST-1001")

    assert result["conversation"]["final_intent"] == "refund_request"

    tool_calls = seeded_client.get("/tool-call-logs", params={"conversation_id": result["conversation"]["id"]}).json()
    tools_used = {tc["tool_name"] for tc in tool_calls}
    assert "search_knowledge_base" in tools_used
    assert "get_order_status" in tools_used
    assert "create_refund_request" in tools_used
    assert result["conversation"]["escalated"] is False


def test_high_value_refund_escalates_instead_of_auto_approving(seeded_client):
    # ORD-1002 is high-value (450.00) - must escalate, not auto-create.
    result = chat(seeded_client, "I want a refund for order ORD-1002.", customer_code="CUST-1002")

    assert result["conversation"]["escalated"] is True
    tool_calls = seeded_client.get("/tool-call-logs", params={"conversation_id": result["conversation"]["id"]}).json()
    tools_used = {tc["tool_name"] for tc in tool_calls}
    assert "create_refund_request" not in tools_used
    assert "escalate_to_human" in tools_used


def test_payment_issue_creates_ticket(seeded_client):
    result = chat(seeded_client, "I was charged twice for order ORD-1006.", customer_code="CUST-1001")

    assert result["conversation"]["final_intent"] == "payment_issue"
    assert result["conversation"]["escalated"] is True

    tickets = seeded_client.get("/tickets", params={"category": "payment_issue"}).json()
    assert len(tickets) >= 1
    matching = [t for t in tickets if t["conversation_id"] == result["conversation"]["id"]]
    assert len(matching) == 1
    assert matching[0]["priority"] in ("high", "urgent")


def test_escalated_case_appears_in_ticket_dashboard(seeded_client):
    result = chat(seeded_client, "This is unacceptable. I want to speak to a manager.", customer_code="CUST-1005")

    assert result["conversation"]["escalated"] is True
    conversation_id = result["conversation"]["id"]

    tickets = seeded_client.get("/tickets").json()
    matching = [t for t in tickets if t["conversation_id"] == conversation_id]
    assert len(matching) == 1
    assert matching[0]["status"] == "open"


def test_all_steps_are_logged(seeded_client):
    result = chat(seeded_client, "Where is my order ORD-1001?", customer_code="CUST-1001")
    conversation_id = result["conversation"]["id"]

    logs = seeded_client.get("/audit-logs", params={"conversation_id": conversation_id, "limit": 100}).json()
    event_types = {log["event_type"] for log in logs}

    expected_stages = {
        "MESSAGE_RECEIVED",
        "INTENT_CLASSIFIED",
        "TOOL_DECISION_MADE",
        "TOOL_CALLED",
        "ESCALATION_CHECKED",
        "RESPONSE_GENERATED",
    }
    assert expected_stages.issubset(event_types)


def test_unknown_policy_scenario_does_not_invent_answer(seeded_client):
    """Scenario 6 from the spec: a return question outside normal policy
    bounds. The bot should ground in the return policy (or escalate if
    retrieval is weak) rather than inventing a confident yes/no answer
    about the 90-day custom-item edge case, which the policy doesn't
    explicitly cover.
    """
    result = chat(seeded_client, "Can I return a custom-made item after 90 days?", customer_code="CUST-1006")

    assert result["conversation"]["final_intent"] == "return_request"
    # Either grounded in policy or escalated - never silently invented.
    assert result["policy_basis"] is not None or result["conversation"]["escalated"] is True


def test_conversation_can_continue_across_multiple_messages(seeded_client):
    first = chat(seeded_client, "Hi there", customer_code="CUST-1001")
    conversation_id = first["conversation"]["id"]

    second = chat(seeded_client, "Where is my order ORD-1001?", conversation_id=conversation_id)
    assert second["conversation"]["id"] == conversation_id

    conv_detail = seeded_client.get(f"/conversations/{conversation_id}").json()
    assert len(conv_detail["messages"]) == 4  # 2 customer + 2 AI
