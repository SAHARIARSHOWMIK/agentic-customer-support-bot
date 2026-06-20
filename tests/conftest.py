"""
Shared pytest fixtures.

Tests run with:
  - DEMO_MODE=true (no Anthropic API key or sentence-transformers needed)
  - Isolated in-memory SQLite per test (never touches app.db)
  - Business data and knowledge base are seeded lazily per test as needed
    via the `seeded_client` fixture
"""

import os

os.environ["DEMO_MODE"] = "true"
os.environ["DATABASE_URL"] = "sqlite:///:memory:"

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.database import Base, get_db
from app.main import app


@pytest.fixture()
def client():
    """TestClient wired to a fresh in-memory SQLite database."""
    engine = create_engine(
        "sqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Session = sessionmaker(bind=engine, autocommit=False, autoflush=False)
    Base.metadata.create_all(bind=engine)

    def override_get_db():
        db = Session()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_get_db

    with TestClient(app) as c:
        yield c

    app.dependency_overrides.clear()
    engine.dispose()


@pytest.fixture()
def seeded_client(client):
    """A client with mock business data + knowledge base pre-seeded."""
    r = client.post("/seed/mock-data")
    assert r.status_code == 200
    r = client.post("/knowledge/seed")
    assert r.status_code == 200
    return client


def chat(client, text: str, customer_code: str = None, conversation_id: int = None) -> dict:
    """Helper: send one message through the full workflow."""
    body = {"text": text}
    if customer_code:
        body["customer_code"] = customer_code
    if conversation_id:
        body["conversation_id"] = conversation_id
    r = client.post("/chat/message", json=body)
    assert r.status_code == 200, r.text
    return r.json()
