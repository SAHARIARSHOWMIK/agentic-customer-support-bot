"""
Tool / mock API tests from the spec's testing plan:
  1. Order status tool returns correct order
  2. Payment tool returns payment data
  3. Customer profile tool returns customer data
  4. Ticket tool creates ticket
  5. Refund request tool creates refund record
  6. Tool failure is handled correctly
"""


def test_order_status_tool_returns_correct_data(seeded_client):
    r = seeded_client.get("/orders/ORD-1001")
    assert r.status_code == 200
    order = r.json()
    assert order["order_code"] == "ORD-1001"
    assert order["status"] == "shipped"
    assert order["tracking_number"] is not None
    assert order["total_amount"] == 89.99


def test_payment_tool_returns_payment_data(seeded_client):
    r = seeded_client.get("/payments/ORD-1001")
    assert r.status_code == 200
    payment = r.json()
    assert payment["order_code"] == "ORD-1001"
    assert payment["status"] == "paid"
    assert payment["amount"] == 89.99


def test_customer_profile_tool_returns_data(seeded_client):
    r = seeded_client.get("/customers/CUST-1001")
    assert r.status_code == 200
    profile = r.json()
    assert profile["customer_code"] == "CUST-1001"
    assert profile["customer_type"] == "normal"
    assert profile["account_status"] == "active"
    assert "risk_flags" in profile
    assert "past_tickets" in profile


def test_customer_profile_vip_has_no_risk_flags(seeded_client):
    r = seeded_client.get("/customers/CUST-1002")
    assert r.status_code == 200
    profile = r.json()
    assert profile["customer_type"] == "vip"
    assert profile["risk_flags"] == []


def test_customer_profile_suspended_has_risk_flags(seeded_client):
    r = seeded_client.get("/customers/CUST-1003")
    assert r.status_code == 200
    profile = r.json()
    assert profile["account_status"] == "suspended"
    assert len(profile["risk_flags"]) > 0


def test_unknown_order_returns_404(seeded_client):
    r = seeded_client.get("/orders/ORD-9999")
    assert r.status_code == 404


def test_unknown_customer_returns_404(seeded_client):
    r = seeded_client.get("/customers/CUST-9999")
    assert r.status_code == 404


def test_cross_customer_order_lookup_is_blocked(seeded_client):
    r = seeded_client.get("/orders/ORD-1001", params={"customer_code": "CUST-1002"})
    assert r.status_code == 404


def test_duplicate_charge_payment_shows_correct_status(seeded_client):
    r = seeded_client.get("/payments/ORD-1006")
    assert r.status_code == 200
    payment = r.json()
    assert payment["status"] == "duplicate_charge"
    assert payment["refund_status"] == "requested"


def test_ticket_creation_via_chat_workflow(seeded_client):
    result = seeded_client.post("/chat/message", json={
        "text": "This is unacceptable. I want to speak to a manager.",
        "customer_code": "CUST-1005",
    }).json()
    assert result["conversation"]["escalated"] is True

    tickets = seeded_client.get("/tickets").json()
    assert len(tickets) >= 1
    assert any(t["category"] in ("delivery_complaint", "account_issue", "payment_issue") for t in tickets)


def test_tool_call_log_is_created_for_order_lookup(seeded_client):
    seeded_client.post("/chat/message", json={
        "text": "Where is my order ORD-1001?",
        "customer_code": "CUST-1001",
    })
    tool_calls = seeded_client.get("/tool-call-logs", params={"tool_name": "get_order_status"}).json()
    assert len(tool_calls) >= 1
    assert tool_calls[0]["status"] == "success"


def test_tool_failure_is_handled_gracefully(seeded_client):
    result = seeded_client.post("/chat/message", json={
        "text": "Where is my order ORD-9999?",
    }).json()
    assert result["conversation"] is not None
    assert result["response_text"] is not None

    tool_calls = seeded_client.get("/tool-call-logs", params={"tool_name": "get_order_status"}).json()
    failed = [tc for tc in tool_calls if tc["status"] == "failed"]
    assert len(failed) >= 1
    assert "9999" in str(failed[0]["tool_input"])
