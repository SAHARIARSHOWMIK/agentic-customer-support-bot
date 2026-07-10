"""Integration coverage for the upgraded React operations console APIs."""

from tests.conftest import chat


def test_dashboard_overview_empty(client):
    response = client.get("/dashboard/overview")
    assert response.status_code == 200
    body = response.json()
    assert body["metrics"]["total_conversations"] == 0
    assert body["resolution_rate"] == 0
    assert body["tool_success_rate"] == 0


def test_demo_bootstrap_populates_showcase(client):
    response = client.post("/demo/bootstrap")
    assert response.status_code == 200
    body = response.json()
    assert body["seed"]["demo_conversations_created"] == 6
    assert body["overview"]["metrics"]["total_conversations"] == 6
    assert body["overview"]["metrics"]["tool_calls"] > 0
    assert body["overview"]["recent_activity"]


def test_conversation_trace_contains_messages_retrievals_and_tools(seeded_client):
    result = chat(seeded_client, "Where is order ORD-1002?", customer_code="CUST-1002")
    conversation_id = result["conversation"]["id"]
    response = seeded_client.get(f"/conversations/{conversation_id}/trace")
    assert response.status_code == 200
    trace = response.json()
    assert len(trace["messages"]) == 2
    assert trace["tool_calls"]
    assert trace["audit_logs"]


def test_conversation_trace_missing_returns_404(client):
    response = client.get("/conversations/99999/trace")
    assert response.status_code == 404


def test_ticket_human_review_is_visible_in_audit_log(client):
    client.post("/demo/bootstrap")
    ticket = client.get("/tickets").json()[0]
    response = client.patch(
        f"/tickets/{ticket['id']}",
        json={"status": "in_review", "admin_notes": "Assigned to payments specialist."},
    )
    assert response.status_code == 200
    logs = client.get("/audit-logs?event_type=HUMAN_REVIEWED").json()
    assert logs
    assert logs[0]["actor"] == "user"
