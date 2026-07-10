"""
Pydantic schemas used for API request/response bodies and for validating
AI structured output.

Kept separate from SQLAlchemy models (app/models.py) so the database layer
and the API contract can evolve independently.
"""

from datetime import datetime
from typing import Optional, Any

from pydantic import BaseModel, ConfigDict, Field

from app.models import (
    AccountStatus,
    ConversationStatus,
    CustomerType,
    IntentType,
    OrderStatus,
    PaymentStatus,
    RiskLevel,
    SenderType,
    TicketCategory,
    TicketPriority,
    TicketStatus,
    ToolCallStatus,
    ToolName,
)


# ---------------------------------------------------------------------------
# Customers
# ---------------------------------------------------------------------------

class CustomerOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    customer_code: str
    name: str
    email: str
    customer_type: CustomerType
    account_status: AccountStatus
    created_at: datetime


# ---------------------------------------------------------------------------
# Orders / Payments
# ---------------------------------------------------------------------------

class OrderOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    order_code: str
    customer_id: int
    status: OrderStatus
    tracking_number: Optional[str] = None
    carrier: Optional[str] = None
    delivery_estimate: Optional[str] = None
    total_amount: float
    currency: str


class PaymentOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    payment_code: str
    order_id: int
    status: PaymentStatus
    amount: float
    currency: str
    payment_method: str
    refund_status: Optional[str] = None


# ---------------------------------------------------------------------------
# Messages / Conversations
# ---------------------------------------------------------------------------

class MessageOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    conversation_id: int
    sender: SenderType
    text: str
    intent: Optional[IntentType] = None
    intent_confidence: Optional[float] = None
    risk_level: Optional[RiskLevel] = None
    created_at: datetime


class SendMessageRequest(BaseModel):
    conversation_id: Optional[int] = None
    customer_code: Optional[str] = None
    text: str


class ConversationOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    customer_id: Optional[int] = None
    channel: str
    status: ConversationStatus
    final_intent: Optional[IntentType] = None
    escalated: bool
    linked_ticket_id: Optional[int] = None
    started_at: datetime
    ended_at: Optional[datetime] = None


class ConversationDetail(ConversationOut):
    messages: list[MessageOut] = Field(default_factory=list)


# ---------------------------------------------------------------------------
# AI structured output contracts
# ---------------------------------------------------------------------------

class IntentClassification(BaseModel):
    """Task 1 output: intent classification."""

    intent: IntentType
    confidence: float = Field(ge=0.0, le=1.0)
    required_data: list[str] = Field(default_factory=list)
    risk_level: RiskLevel = RiskLevel.LOW
    needs_tool: bool = False
    needs_escalation: bool = False


class ToolDecision(BaseModel):
    """Task 3 output: which tool(s) to call next, one at a time.

    The agent loop calls this repeatedly (collecting tool results into
    context) until tool_name is null, signaling the agent is ready to
    generate the final response.
    """

    tool_name: Optional[ToolName] = None
    tool_reason: str = ""
    tool_input: dict[str, Any] = Field(default_factory=dict)
    needs_escalation: bool = False


class FinalResponse(BaseModel):
    """Task 4 output: the final grounded customer-facing response."""

    response_text: str
    action_taken: str = ""
    next_step: str = ""
    policy_basis: Optional[str] = None
    escalation_notice: Optional[str] = None


# ---------------------------------------------------------------------------
# Knowledge base / retrieval
# ---------------------------------------------------------------------------

class KnowledgeDocumentOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    title: str
    category: str
    content: str
    version: int
    last_updated: datetime


class RetrievalLogOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    conversation_id: int
    query: str
    retrieved_document_id: Optional[int] = None
    retrieved_chunk_text: Optional[str] = None
    retrieval_score: Optional[float] = None
    missing_info: bool
    created_at: datetime


# ---------------------------------------------------------------------------
# Tool calls
# ---------------------------------------------------------------------------

class ToolCallOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    conversation_id: int
    tool_name: ToolName
    tool_input: Optional[Any] = None
    tool_output: Optional[Any] = None
    status: ToolCallStatus
    error_message: Optional[str] = None
    created_at: datetime


# ---------------------------------------------------------------------------
# Tickets
# ---------------------------------------------------------------------------

class TicketOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    ticket_code: str
    customer_id: Optional[int] = None
    conversation_id: Optional[int] = None
    category: TicketCategory
    priority: TicketPriority
    status: TicketStatus
    summary: str
    original_message: Optional[str] = None
    ai_analysis: Optional[Any] = None
    tool_results: Optional[Any] = None
    escalation_reason: Optional[str] = None
    admin_notes: Optional[str] = None
    created_at: datetime
    updated_at: datetime


class TicketUpdateRequest(BaseModel):
    status: Optional[TicketStatus] = None
    admin_notes: Optional[str] = None


# ---------------------------------------------------------------------------
# Audit log
# ---------------------------------------------------------------------------

class AuditLogOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    conversation_id: Optional[int] = None
    event_type: str
    message: str
    details: Optional[Any] = None
    actor: str
    created_at: datetime


# ---------------------------------------------------------------------------
# Dashboard / analytics
# ---------------------------------------------------------------------------

class DashboardMetrics(BaseModel):
    total_conversations: int
    resolved_by_ai: int
    escalated_cases: int
    tickets_created: int
    average_confidence: Optional[float] = None
    tool_calls: int
    failed_tool_calls: int
    top_issue_type: Optional[str] = None


# ---------------------------------------------------------------------------
# Health
# ---------------------------------------------------------------------------



class DashboardOverview(BaseModel):
    metrics: DashboardMetrics
    resolution_rate: float
    escalation_rate: float
    tool_success_rate: float
    open_tickets: int
    urgent_tickets: int
    intent_distribution: dict[str, int] = Field(default_factory=dict)
    risk_distribution: dict[str, int] = Field(default_factory=dict)
    ticket_status_distribution: dict[str, int] = Field(default_factory=dict)
    tool_distribution: dict[str, int] = Field(default_factory=dict)
    recent_activity: list[AuditLogOut] = Field(default_factory=list)
    recent_conversations: list[ConversationOut] = Field(default_factory=list)
    recent_tickets: list[TicketOut] = Field(default_factory=list)


class ConversationTrace(BaseModel):
    conversation: ConversationOut
    messages: list[MessageOut] = Field(default_factory=list)
    retrievals: list[RetrievalLogOut] = Field(default_factory=list)
    tool_calls: list[ToolCallOut] = Field(default_factory=list)
    audit_logs: list[AuditLogOut] = Field(default_factory=list)
    ticket: Optional[TicketOut] = None

class HealthResponse(BaseModel):
    status: str
    app_name: str
    env: str
    demo_mode: bool
    database_connected: bool
