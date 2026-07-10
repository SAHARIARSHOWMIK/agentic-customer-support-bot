import type {
  AuditLog,
  ChatResult,
  Conversation,
  ConversationTrace,
  Customer,
  DashboardOverview,
  DemoBootstrapResult,
  Health,
  KnowledgeDocument,
  Ticket,
  ToolCall,
} from './types'

const API_BASE_URL = import.meta.env.VITE_API_BASE_URL || '/api'

async function request<T>(path: string, options: RequestInit = {}): Promise<T> {
  const response = await fetch(`${API_BASE_URL}${path}`, {
    headers: { 'Content-Type': 'application/json', ...(options.headers || {}) },
    ...options,
  })
  if (!response.ok) {
    let message = `${response.status} ${response.statusText}`
    try {
      const body = await response.json()
      message = body.detail || body.message || message
    } catch {
      // Keep the HTTP fallback.
    }
    throw new Error(message)
  }
  return response.json() as Promise<T>
}

export const api = {
  health: () => request<Health>('/health'),
  overview: () => request<DashboardOverview>('/dashboard/overview'),
  bootstrapDemo: () => request<DemoBootstrapResult>('/demo/bootstrap', { method: 'POST' }),

  conversations: () => request<Conversation[]>('/conversations?limit=200'),
  conversationTrace: (id: number) => request<ConversationTrace>(`/conversations/${id}/trace`),
  sendMessage: (payload: { text: string; customer_code?: string | null; conversation_id?: number | null }) =>
    request<ChatResult>('/chat/message', { method: 'POST', body: JSON.stringify(payload) }),

  customers: () => request<Customer[]>('/customers'),
  tickets: () => request<Ticket[]>('/tickets?limit=200'),
  updateTicket: (id: number, payload: { status?: string; admin_notes?: string }) =>
    request<Ticket>(`/tickets/${id}`, { method: 'PATCH', body: JSON.stringify(payload) }),

  knowledge: () => request<KnowledgeDocument[]>('/knowledge'),
  searchKnowledge: (query: string) => request<{ query: string; results: Array<Record<string, unknown>>; missing_info: boolean }>(`/knowledge/search?query=${encodeURIComponent(query)}&top_k=5`),

  tools: () => request<ToolCall[]>('/tool-call-logs?limit=400'),
  audits: () => request<AuditLog[]>('/audit-logs?limit=500'),
}
