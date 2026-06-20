"""
Intent classification tests.

Covers every intent from the spec's testing plan section:
  1. Order question classified as order_status
  2. Refund question classified as refund_request
  3. Login problem classified as account_issue
  4. Duplicate charge classified as payment_issue
  5. Unknown question classified as unknown
"""


def classify(client, message: str) -> dict:
    r = client.post("/intent/classify", json={"message": message})
    assert r.status_code == 200
    return r.json()["classification"]


def test_order_question_classified_as_order_status(client):
    result = classify(client, "Where is my order ORD-1001?")
    assert result["intent"] == "order_status"
    assert result["confidence"] >= 0.80


def test_refund_question_classified_as_refund_request(client):
    result = classify(client, "Can I get a refund for my order?")
    assert result["intent"] == "refund_request"


def test_login_problem_classified_as_account_issue(client):
    result = classify(client, "I cannot log in to my account.")
    assert result["intent"] == "account_issue"


def test_duplicate_charge_classified_as_payment_issue(client):
    result = classify(client, "I was charged twice for my order.")
    assert result["intent"] == "payment_issue"
    assert result["risk_level"] == "high"
    assert result["needs_escalation"] is True


def test_unknown_question_classified_as_unknown(client):
    result = classify(client, "aslkdjaskldjaslkdj random gibberish")
    assert result["intent"] == "unknown"
    assert result["needs_escalation"] is True


def test_angry_complaint_classified_correctly(client):
    result = classify(client, "This is unacceptable. I want to speak to a manager.")
    assert result["intent"] == "complaint"
    assert result["risk_level"] == "high"
    assert result["needs_escalation"] is True


def test_return_request_classified_correctly(client):
    result = classify(client, "How do I return this item?")
    assert result["intent"] == "return_request"


def test_account_issue_high_risk_for_security(client):
    result = classify(client, "Someone logged into my account without my permission.")
    assert result["intent"] == "account_issue"
    assert result["risk_level"] == "high"
    assert result["needs_escalation"] is True


def test_order_id_present_means_no_required_data(client):
    result = classify(client, "Where is my order ORD-1001?")
    assert "order_id" not in result["required_data"]


def test_order_id_absent_means_required_data_flagged(client):
    result = classify(client, "Where is my order?")
    assert "order_id" in result["required_data"]


def test_general_faq_classified_correctly(client):
    result = classify(client, "What are your delivery times?")
    assert result["intent"] == "general_faq"
    assert result["risk_level"] == "low"
