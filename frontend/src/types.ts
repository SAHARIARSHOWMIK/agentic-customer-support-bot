export interface Health {
  status: string
  app_name: string
  env: string
  demo_mode: boolean
  database_connected: boolean
}

export interface DashboardMetrics {
  total_conversations: number
  resolved_by_ai: number
  escalated_cases: number
  tickets_created: number
  average_confidence?: number | null
  tool_calls: number
  failed_tool_calls: number
  top_issue_type?: string | null
}

export interface Conversation {
  id: number
  customer_id?: number | null
  channel: string
  status: string
  final_intent?: string | null
  escalated: boolean
  linked_ticket_id?: number | null
  started_at: string
  ended_at?: string | null
}

export interface Message {
  id: number
  conversation_id: number
  sender: 'customer' | 'ai' | 'system'
  text: string
  intent?: string | null
  intent_confidence?: number | null
  risk_level?: string | null
  created_at: string
}

export interface Ticket {
  id: number
  ticket_code: string
  customer_id?: number | null
  conversation_id?: number | null
  category: string
  priority: string
  status: string
  summary: string
  original_message?: string | null
  ai_analysis?: Record<string, unknown> | null
  tool_results?: Record<string, unknown> | null
  escalation_reason?: string | null
  admin_notes?: string | null
  created_at: string
  updated_at: string
}

export interface AuditLog {
  id: number
  conversation_id?: number | null
  event_type: string
  message: string
  details?: Record<string, unknown> | null
  actor: string
  created_at: string
}

export interface ToolCall {
  id: number
  conversation_id: number
  tool_name: string
  tool_input?: Record<string, unknown> | null
  tool_output?: Record<string, unknown> | null
  status: string
  error_message?: string | null
  created_at: string
}

export interface Retrieval {
  id: number
  conversation_id: number
  query: string
  retrieved_document_id?: number | null
  retrieved_chunk_text?: string | null
  retrieval_score?: number | null
  missing_info: boolean
  created_at: string
}

export interface ConversationTrace {
  conversation: Conversation
  messages: Message[]
  retrievals: Retrieval[]
  tool_calls: ToolCall[]
  audit_logs: AuditLog[]
  ticket?: Ticket | null
}

export interface KnowledgeDocument {
  id: number
  title: string
  category: string
  content: string
  version: number
  last_updated: string
}

export interface Customer {
  id: number
  customer_code: string
  name: string
  email: string
  customer_type: string
  account_status: string
  created_at: string
}

export interface DashboardOverview {
  metrics: DashboardMetrics
  resolution_rate: number
  escalation_rate: number
  tool_success_rate: number
  open_tickets: number
  urgent_tickets: number
  intent_distribution: Record<string, number>
  risk_distribution: Record<string, number>
  ticket_status_distribution: Record<string, number>
  tool_distribution: Record<string, number>
  recent_activity: AuditLog[]
  recent_conversations: Conversation[]
  recent_tickets: Ticket[]
}

export interface ChatResult {
  conversation: Conversation
  ai_message: Message
  response_text: string
  action_taken: string
  next_step: string
  policy_basis?: string | null
  escalation_notice?: string | null
}

export interface DemoBootstrapResult {
  message: string
  seed: Record<string, unknown>
  overview: DashboardOverview
}
