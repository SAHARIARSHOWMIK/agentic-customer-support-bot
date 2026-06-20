"""
Demo seeding service.

Combines mock business data (Phase 2) and the knowledge base (Phase 3)
into one call, then runs the 6 demo scenarios from the spec through the
full chat workflow (Phase 7) so the dashboard has realistic conversations,
tickets, tool calls, and audit logs to display immediately.

Safe to call multiple times for the business-data/knowledge-base seeding
(both are idempotent already). The 6 demo conversations ARE created fresh
each time this runs (since a conversation is inherently a new event), but
this is only ever triggered explicitly via POST /demo/seed, never on
startup, so repeated clicks in the dashboard are an explicit user choice.
"""

from sqlalchemy.orm import Session

from app.services.chat_orchestration import process_customer_message
from app.services.knowledge_seed import seed_knowledge_base
from app.services.seed import seed_mock_business_data

DEMO_SCENARIOS = [
    {"customer_code": "CUST-1004", "text": "Do you offer refunds?"},
    {"customer_code": "CUST-1001", "text": "Where is my order ORD-1001?"},
    {"customer_code": "CUST-1002", "text": "I want a refund for order ORD-1002."},
    {"customer_code": "CUST-1001", "text": "I was charged twice for order ORD-1006."},
    {"customer_code": "CUST-1005", "text": "This is unacceptable. I want to speak to a manager."},
    {"customer_code": "CUST-1006", "text": "Can I return a custom-made item after 90 days?"},
]


def seed_demo_data(db: Session) -> dict:
    """Seed mock business data + knowledge base, then run the 6 demo
    conversation scenarios end to end through the real chat workflow.
    """
    business_counts = seed_mock_business_data(db)
    knowledge_counts = seed_knowledge_base(db)

    conversation_ids = []
    for scenario in DEMO_SCENARIOS:
        conversation, _, _ = process_customer_message(
            db, conversation_id=None, customer_code=scenario["customer_code"], text=scenario["text"]
        )
        conversation_ids.append(conversation.id)

    return {
        **business_counts,
        **knowledge_counts,
        "demo_conversations_created": len(conversation_ids),
        "conversation_ids": conversation_ids,
    }
