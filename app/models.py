"""
Database models.

Traceability is the core requirement of this system, same as Projects 1
and 2:

    Message received -> intent classified -> knowledge retrieved
    -> tool(s) called -> response generated -> escalation checked
    -> resolved / ticket created -> logged at every step

Each table below maps onto one stage of that chain, plus an append-only
audit log that records every event across all stages.
"""

import enum
from datetime import datetime

from sqlalchemy import (
    Column,
    Integer,
    String,
    Text,
    Float,
    Boolean,
    DateTime,
    ForeignKey,
    Enum as SAEnum,
    JSON,
)
from sqlalchemy.orm import relationship

from app.database import Base


# ---------------------------------------------------------------------------
# Enums
# ---------------------------------------------------------------------------

class IntentType(str, enum.Enum):
    ORDER_STATUS = "order_status"
    REFUND_REQUEST = "refund_request"
    RETURN_REQUEST = "return_request"
    ACCOUNT_ISSUE = "account_issue"
    PAYMENT_ISSUE = "payment_issue"
    CANCELLATION = "cancellation"
    COMPLAINT = "complaint"
    PRODUCT_QUESTION = "product_question"
    GENERAL_FAQ = "general_faq"
    UNKNOWN = "unknown"


class RiskLevel(str, enum.Enum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"


class ConversationStatus(str, enum.Enum):
    MESSAGE_RECEIVED = "message_received"
    INTENT_CLASSIFIED = "intent_classified"
    KNOWLEDGE_RETRIEVED = "knowledge_retrieved"
    TOOL_DECISION_MADE = "tool_decision_made"
    TOOL_EXECUTED = "tool_executed"
    RESPONSE_GENERATED = "response_generated"
    ESCALATION_CHECKED = "escalation_checked"
    RESOLVED = "resolved"
    TICKET_CREATED = "ticket_created"
    ESCALATED = "escalated"
    NEEDS_CLARIFICATION = "needs_clarification"


class SenderType(str, enum.Enum):
    CUSTOMER = "customer"
    AI = "ai"
    SYSTEM = "system"


class ToolName(str, enum.Enum):
    SEARCH_KNOWLEDGE_BASE = "search_knowledge_base"
    GET_ORDER_STATUS = "get_order_status"
    GET_CUSTOMER_PROFILE = "get_customer_profile"
    GET_PAYMENT_STATUS = "get_payment_status"
    CREATE_SUPPORT_TICKET = "create_support_ticket"
    CREATE_REFUND_REQUEST = "create_refund_request"
    ESCALATE_TO_HUMAN = "escalate_to_human"


class ToolCallStatus(str, enum.Enum):
    SUCCESS = "success"
    FAILED = "failed"


class CustomerType(str, enum.Enum):
    NORMAL = "normal"
    VIP = "vip"
    NEW = "new"
    SUSPENDED = "suspended"
    FREQUENT_TICKETS = "frequent_tickets"


class AccountStatus(str, enum.Enum):
    ACTIVE = "active"
    LOCKED = "locked"
    SUSPENDED = "suspended"


class OrderStatus(str, enum.Enum):
    PROCESSING = "processing"
    SHIPPED = "shipped"
    DELIVERED = "delivered"
    DELAYED = "delayed"
    CANCELLED = "cancelled"
    LOST = "lost"
    RETURN_REQUESTED = "return_requested"


class PaymentStatus(str, enum.Enum):
    PAID = "paid"
    FAILED = "failed"
    REFUNDED = "refunded"
    PENDING = "pending"
    DUPLICATE_CHARGE = "duplicate_charge"
    CHARGEBACK = "chargeback"


class TicketCategory(str, enum.Enum):
    REFUND = "refund"
    DELIVERY_COMPLAINT = "delivery_complaint"
    ACCOUNT_ISSUE = "account_issue"
    PAYMENT_ISSUE = "payment_issue"
    PRODUCT_ISSUE = "product_issue"


class TicketPriority(str, enum.Enum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    URGENT = "urgent"


class TicketStatus(str, enum.Enum):
    OPEN = "open"
    IN_REVIEW = "in_review"
    WAITING_FOR_CUSTOMER = "waiting_for_customer"
    RESOLVED = "resolved"
    CLOSED = "closed"


# ---------------------------------------------------------------------------
# Models
# ---------------------------------------------------------------------------

class Customer(Base):
    """Mock customer record."""

    __tablename__ = "customers"

    id = Column(Integer, primary_key=True, index=True)
    customer_code = Column(String(32), unique=True, index=True, nullable=False)  # e.g. CUST-1001

    name = Column(String(255), nullable=False)
    email = Column(String(255), nullable=False)
    customer_type = Column(SAEnum(CustomerType), nullable=False, default=CustomerType.NORMAL)
    account_status = Column(SAEnum(AccountStatus), nullable=False, default=AccountStatus.ACTIVE)

    created_at = Column(DateTime, default=datetime.utcnow)

    orders = relationship("Order", back_populates="customer")
    conversations = relationship("Conversation", back_populates="customer")
    tickets = relationship("Ticket", back_populates="customer")


class Conversation(Base):
    """A chat session between a customer and the bot."""

    __tablename__ = "conversations"

    id = Column(Integer, primary_key=True, index=True)
    customer_id = Column(Integer, ForeignKey("customers.id"), nullable=True)

    channel = Column(String(32), default="web_chat")
    status = Column(SAEnum(ConversationStatus), nullable=False, default=ConversationStatus.MESSAGE_RECEIVED)

    final_intent = Column(SAEnum(IntentType), nullable=True)
    escalated = Column(Boolean, default=False)
    linked_ticket_id = Column(Integer, ForeignKey("tickets.id"), nullable=True)

    started_at = Column(DateTime, default=datetime.utcnow)
    ended_at = Column(DateTime, nullable=True)

    customer = relationship("Customer", back_populates="conversations")
    messages = relationship(
        "Message", back_populates="conversation", cascade="all, delete-orphan", order_by="Message.created_at"
    )
    retrieval_logs = relationship("RetrievalLog", back_populates="conversation", cascade="all, delete-orphan")
    tool_calls = relationship("ToolCall", back_populates="conversation", cascade="all, delete-orphan")
    audit_logs = relationship("AuditLog", back_populates="conversation", cascade="all, delete-orphan")
    linked_ticket = relationship("Ticket", foreign_keys=[linked_ticket_id], post_update=True)


class Message(Base):
    """A single message within a conversation (customer or AI)."""

    __tablename__ = "messages"

    id = Column(Integer, primary_key=True, index=True)
    conversation_id = Column(Integer, ForeignKey("conversations.id"), nullable=False)

    sender = Column(SAEnum(SenderType), nullable=False)
    text = Column(Text, nullable=False)

    # Set on AI messages: the structured analysis behind this response.
    intent = Column(SAEnum(IntentType), nullable=True)
    intent_confidence = Column(Float, nullable=True)
    risk_level = Column(SAEnum(RiskLevel), nullable=True)

    created_at = Column(DateTime, default=datetime.utcnow)

    conversation = relationship("Conversation", back_populates="messages")


class KnowledgeDocument(Base):
    """A support policy document used for RAG retrieval."""

    __tablename__ = "knowledge_documents"

    id = Column(Integer, primary_key=True, index=True)

    title = Column(String(255), nullable=False)
    category = Column(String(64), nullable=False)  # refund | return | shipping | payment | account | warranty
    content = Column(Text, nullable=False)
    version = Column(Integer, default=1)

    last_updated = Column(DateTime, default=datetime.utcnow)

    chunks = relationship("KnowledgeChunk", back_populates="document", cascade="all, delete-orphan")


class KnowledgeChunk(Base):
    """A chunk of a knowledge document, with its embedding vector (if computed)."""

    __tablename__ = "knowledge_chunks"

    id = Column(Integer, primary_key=True, index=True)
    document_id = Column(Integer, ForeignKey("knowledge_documents.id"), nullable=False)

    chunk_index = Column(Integer, nullable=False)
    text = Column(Text, nullable=False)

    # Stored as a JSON list of floats. Populated by the real embedding path;
    # left null in demo/mock mode (mock retrieval uses keyword overlap instead).
    embedding = Column(JSON, nullable=True)

    document = relationship("KnowledgeDocument", back_populates="chunks")


class RetrievalLog(Base):
    """A single RAG retrieval event within a conversation."""

    __tablename__ = "retrieval_logs"

    id = Column(Integer, primary_key=True, index=True)
    conversation_id = Column(Integer, ForeignKey("conversations.id"), nullable=False)

    query = Column(Text, nullable=False)
    retrieved_document_id = Column(Integer, ForeignKey("knowledge_documents.id"), nullable=True)
    retrieved_chunk_text = Column(Text, nullable=True)
    retrieval_score = Column(Float, nullable=True)
    missing_info = Column(Boolean, default=False)

    created_at = Column(DateTime, default=datetime.utcnow)

    conversation = relationship("Conversation", back_populates="retrieval_logs")


class ToolCall(Base):
    """A single agent tool invocation within a conversation."""

    __tablename__ = "tool_calls"

    id = Column(Integer, primary_key=True, index=True)
    conversation_id = Column(Integer, ForeignKey("conversations.id"), nullable=False)

    tool_name = Column(SAEnum(ToolName), nullable=False)
    tool_input = Column(JSON, nullable=True)
    tool_output = Column(JSON, nullable=True)
    status = Column(SAEnum(ToolCallStatus), nullable=False, default=ToolCallStatus.SUCCESS)
    error_message = Column(Text, nullable=True)

    created_at = Column(DateTime, default=datetime.utcnow)

    conversation = relationship("Conversation", back_populates="tool_calls")


class Order(Base):
    """Mock order data."""

    __tablename__ = "orders"

    id = Column(Integer, primary_key=True, index=True)
    order_code = Column(String(32), unique=True, index=True, nullable=False)  # e.g. ORD-1001
    customer_id = Column(Integer, ForeignKey("customers.id"), nullable=False)

    status = Column(SAEnum(OrderStatus), nullable=False, default=OrderStatus.PROCESSING)
    tracking_number = Column(String(64), nullable=True)
    carrier = Column(String(64), nullable=True)
    delivery_estimate = Column(String(64), nullable=True)
    total_amount = Column(Float, nullable=False, default=0.0)
    currency = Column(String(8), default="USD")

    created_at = Column(DateTime, default=datetime.utcnow)

    customer = relationship("Customer", back_populates="orders")
    payment = relationship("Payment", back_populates="order", uselist=False)


class Payment(Base):
    """Mock payment data, one per order."""

    __tablename__ = "payments"

    id = Column(Integer, primary_key=True, index=True)
    payment_code = Column(String(32), unique=True, index=True, nullable=False)  # e.g. PAY-2001
    order_id = Column(Integer, ForeignKey("orders.id"), nullable=False)

    status = Column(SAEnum(PaymentStatus), nullable=False, default=PaymentStatus.PAID)
    amount = Column(Float, nullable=False, default=0.0)
    currency = Column(String(8), default="USD")
    payment_method = Column(String(64), default="card")
    refund_status = Column(String(32), nullable=True)  # null | requested | processing | completed

    created_at = Column(DateTime, default=datetime.utcnow)

    order = relationship("Order", back_populates="payment")


class Ticket(Base):
    """A support ticket created by the agent for human follow-up."""

    __tablename__ = "tickets"

    id = Column(Integer, primary_key=True, index=True)
    ticket_code = Column(String(32), unique=True, index=True, nullable=False)  # e.g. SUP-1001
    customer_id = Column(Integer, ForeignKey("customers.id"), nullable=True)
    conversation_id = Column(Integer, ForeignKey("conversations.id"), nullable=True)

    category = Column(SAEnum(TicketCategory), nullable=False)
    priority = Column(SAEnum(TicketPriority), nullable=False, default=TicketPriority.MEDIUM)
    status = Column(SAEnum(TicketStatus), nullable=False, default=TicketStatus.OPEN)

    summary = Column(Text, nullable=False)
    original_message = Column(Text, nullable=True)
    ai_analysis = Column(JSON, nullable=True)
    tool_results = Column(JSON, nullable=True)
    escalation_reason = Column(Text, nullable=True)
    admin_notes = Column(Text, nullable=True)

    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    customer = relationship("Customer", back_populates="tickets")


class AuditLog(Base):
    """Append-only log of every meaningful workflow event.

    Answers: what did the AI decide, what tool did it call, what happened,
    and why?
    """

    __tablename__ = "audit_logs"

    id = Column(Integer, primary_key=True, index=True)
    conversation_id = Column(Integer, ForeignKey("conversations.id"), nullable=True)

    event_type = Column(String(64), nullable=False)
    # e.g. "MESSAGE_RECEIVED", "INTENT_CLASSIFIED", "KNOWLEDGE_RETRIEVED",
    #      "TOOL_CALLED", "TOOL_FAILED", "RESPONSE_GENERATED",
    #      "ESCALATION_TRIGGERED", "TICKET_CREATED", "HUMAN_REVIEWED"

    message = Column(Text, nullable=False, default="")
    details = Column(JSON, nullable=True)
    actor = Column(String(32), nullable=False, default="system")  # system | ai | user

    created_at = Column(DateTime, default=datetime.utcnow)

    conversation = relationship("Conversation", back_populates="audit_logs")
