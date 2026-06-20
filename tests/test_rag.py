"""
RAG retrieval tests from the spec's testing plan:
  1. Refund question retrieves refund policy
  2. Shipping question retrieves shipping policy
  3. Payment question retrieves payment FAQ
  4. Account question retrieves account help
  5. Unknown/unrelated question returns low-confidence / missing_info
"""


def search(client, query: str, top_k: int = 3) -> dict:
    r = client.get("/knowledge/search", params={"query": query, "top_k": top_k})
    assert r.status_code == 200
    return r.json()


def test_refund_question_retrieves_refund_policy(seeded_client):
    result = search(seeded_client, "Can I get a refund?")
    assert not result["missing_info"]
    assert result["results"][0]["document_category"] == "refund"


def test_shipping_question_retrieves_shipping_policy(seeded_client):
    result = search(seeded_client, "What are your delivery times?")
    assert not result["missing_info"]
    assert result["results"][0]["document_category"] == "shipping"


def test_payment_question_retrieves_payment_faq(seeded_client):
    result = search(seeded_client, "I was charged twice for my order.")
    assert not result["missing_info"]
    assert result["results"][0]["document_category"] == "payment"


def test_account_question_retrieves_account_help(seeded_client):
    result = search(seeded_client, "I cannot log in to my account.")
    assert not result["missing_info"]
    assert result["results"][0]["document_category"] == "account"


def test_unrelated_question_returns_missing_info(seeded_client):
    result = search(seeded_client, "What is the meaning of life?")
    assert result["missing_info"] is True
    assert result["results"] == []


def test_warranty_question_retrieves_warranty_policy(seeded_client):
    result = search(seeded_client, "What is your warranty period?")
    assert not result["missing_info"]
    assert result["results"][0]["document_category"] == "warranty"


def test_return_question_retrieves_return_policy(seeded_client):
    result = search(seeded_client, "How do I return an item?")
    assert not result["missing_info"]
    assert result["results"][0]["document_category"] == "return"


def test_retrieval_results_have_required_fields(seeded_client):
    result = search(seeded_client, "refund policy")
    for r in result["results"]:
        assert "document_id" in r
        assert "document_title" in r
        assert "document_category" in r
        assert "chunk_text" in r
        assert "score" in r
        assert 0 <= r["score"] <= 1


def test_knowledge_base_has_six_documents(seeded_client):
    r = seeded_client.get("/knowledge")
    assert r.status_code == 200
    docs = r.json()
    assert len(docs) == 6
    categories = {d["category"] for d in docs}
    assert categories == {"refund", "return", "shipping", "payment", "account", "warranty"}
