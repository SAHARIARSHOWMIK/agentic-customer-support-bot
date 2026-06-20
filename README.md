# 🤖 Agentic Customer Support Workflow Bot

![Python](https://img.shields.io/badge/Python-3.12-blue?logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-0.115-009688?logo=fastapi&logoColor=white)
![PostgreSQL](https://img.shields.io/badge/PostgreSQL-16-336791?logo=postgresql&logoColor=white)
![RAG](https://img.shields.io/badge/RAG-Knowledge_Retrieval-8A2BE2)
![Agentic AI](https://img.shields.io/badge/Agentic_AI-Tool_Calling-orange)
![Docker](https://img.shields.io/badge/Docker-Compose-2496ED?logo=docker&logoColor=white)
![Streamlit](https://img.shields.io/badge/Streamlit-Dashboard-FF4B4B?logo=streamlit&logoColor=white)
![Tests](https://github.com/SAHARIARSHOWMIK/agentic-customer-support-bot/actions/workflows/tests.yml/badge.svg)
![License](https://img.shields.io/badge/License-MIT-yellow.svg)

> **AI-powered customer support automation system with RAG, tool-calling, mock CRM/order/payment APIs, ticket creation, escalation logic, and human-in-the-loop support workflow.**

This is not a customer support chatbot. This is an **agentic customer support workflow automation system**: a customer message goes through intent detection, knowledge-base retrieval, a multi-step agent loop that decides which business tools to call, an escalation safety check, and finally a grounded response — with every decision, tool call, and escalation written to an audit trail.

> **AI answers simple cases, uses tools for business data, and escalates risky cases to humans.**

---

## Table of contents

- [Problem](#problem)
- [Solution](#solution)
- [Key features](#key-features)
- [Supported support domains](#supported-support-domains)
- [System workflow](#system-workflow)
- [Architecture](#architecture)
- [Agent design](#agent-design)
- [Knowledge base design](#knowledge-base-design)
- [Tool-calling design](#tool-calling-design)
- [Escalation rules](#escalation-rules)
- [Mock business data](#mock-business-data)
- [Conversation lifecycle](#conversation-lifecycle)
- [Screenshots](#screenshots)
- [Demo video](#demo-video)
- [Local setup](#local-setup)
- [Docker / full stack](#docker--full-stack)
- [Cloud demo](#cloud-demo)
- [API endpoints](#api-endpoints)
- [Database schema](#database-schema)
- [Testing strategy](#testing-strategy)
- [Resume highlights](#resume-highlights)
- [License](#license)

---

## Problem

Customer support teams handle a constant stream of repetitive questions —
refund requests, order status, account problems, payment issues, delivery
complaints, cancellations — each of which requires checking a policy
document, an order system, a payment system, or a customer record before
a correct answer can even be given.

| Problem | Why it matters |
| --- | --- |
| Repetitive questions | Support teams waste time on the same handful of issues |
| Slow response | Customers get frustrated waiting for a human |
| Wrong answers | Agents may not remember the exact policy |
| Missing context | Staff have to manually check CRM/order/payment systems |
| No escalation rule | Serious cases (fraud, disputes, angry customers) can be missed |
| No audit trail | Hard to review what happened and why |

## Solution

This system combines **RAG + agent tool-calling + workflow automation +
escalation**. A customer message is classified into one of 10 support
intents, the agent decides which (if any) of 7 business tools it needs —
searching company policy, looking up a mock order/customer/payment, or
opening a ticket/escalation — executes them, and only then generates a
response grounded in what it actually retrieved. A second, independent,
rule-based escalation engine acts as a safety net on top of whatever the
agent already decided, so low-confidence answers, payment disputes,
angry customers, and security-sensitive account issues are never silently
mishandled.

## Key features

| Module | Feature |
| --- | --- |
| Chat | Multi-turn conversations, optionally linked to a mock customer |
| Intent classification | 10 intents, confidence/risk-aware, Claude structured output or rule-based mock |
| RAG knowledge base | 6 policy documents, paragraph-level chunking, real embeddings (sentence-transformers) or mock keyword-overlap retrieval |
| Agentic tool-calling | The AI repeatedly decides which of 7 tools to call until ready to respond — not a fixed pipeline |
| Mock business APIs | CRM (customer profile + risk flags), Orders, Payments — never invents data for unknown codes |
| Escalation engine | 10 independent, deterministic escalation rules as a safety net on top of agent decisions |
| Ticket system | Sequential ticket codes, category/priority/status, admin review workflow |
| Audit log | Every stage of every conversation — intent, retrieval, tool calls, escalation, response — is logged |
| Dashboard | Streamlit: home, live chat, conversations, tickets, knowledge base, tool logs, analytics |
| Demo mode | Full pipeline runs with zero AI credentials; 6 demo conversations seed realistic data |
| Deployment | Dockerized backend + dashboard + Postgres via docker-compose |
| CI | GitHub Actions runs the full pytest suite (52 tests) on every push |

## Supported support domains

| Domain | Example customer message | What the system does |
| --- | --- | --- |
| **Order status** | "Where is my order?" | Looks up the order, escalates if lost/delayed |
| **Refund & return** | "Can I get a refund?" | Checks policy + order, creates a refund request, escalates high-value refunds |
| **Account support** | "I forgot my password" | Answers from account policy, escalates security-sensitive issues |
| **Payment issue** | "I was charged twice" | Checks payment status, always escalates duplicate charges — never resolved by AI judgment alone |
| **General/product FAQ** | "What are your delivery times?" | Answers from the knowledge base, escalates if policy isn't found |

## System workflow

```text
Customer message -> Intent detection -> Knowledge-base retrieval (RAG)
                  -> Agent tool decision (repeats until ready)
                  -> Tool/API execution -> Escalation check
                  -> Response generation -> Ticket/audit logging
```

### Intent confidence rules

| Confidence | Action |
| --- | --- |
| >= 0.80 | Continue automatically |
| 0.60-0.79 | Continue, but flagged for review |
| < 0.60, or intent `unknown` | Escalated to a human |

## Architecture

```mermaid
flowchart TD
    A[Customer Chat] --> B[Backend API]
    B --> C[Intent Classification<br/>Claude structured output / mock]
    C --> D[RAG Knowledge Retrieval<br/>sentence-transformers / keyword overlap]
    D --> E[Agent Tool-Decision Loop]
    E -->|repeats| E
    E --> F[Mock CRM / Orders / Payments]
    E --> G[Create Ticket / Refund Request]
    E --> H[Escalate to Human]
    F --> I[Escalation Rule Engine]
    G --> I
    H --> I
    I --> J[Response Generation]
    J --> K[Audit Log]
    I --> K
    E --> K
    B --> L[(PostgreSQL / SQLite)]
    M[Admin Dashboard] --> B
```

| Layer | Responsibility |
| --- | --- |
| **Chat orchestration** | Wires every stage together end to end for a single customer message |
| **Intent service** | Classifies the message into 1 of 10 intents with confidence/risk |
| **RAG service** | Chunked retrieval over 6 policy documents, real or mock embeddings |
| **Agent service** | The tool-decision loop - repeatedly decides and executes tools until ready to respond |
| **Mock business APIs** | Simulated CRM/Orders/Payments - never fabricate data for unknown codes |
| **Escalation engine** | Independent, deterministic safety net checking 10 escalation conditions |
| **Response service** | Generates the grounded, customer-facing reply |
| **Ticket service** | Sequential ticket creation for human follow-up |
| **Audit service** | Append-only log answering what happened, when, and why |
| **Dashboard** | Streamlit UI covering the full pipeline |

## Agent design

Four AI tasks, each forced to respond via structured tool-use (never free
text), each with a deterministic rule-based mock for demo mode:

1. **Intent classification** - message -> intent, confidence, required data, risk level, needs_tool, needs_escalation.
2. **Knowledge-grounded retrieval** - the agent's own `search_knowledge_base` tool call, never answered from memory.
3. **Tool decision** - given the conversation so far (including results of tools already called this turn), decide the next tool to call, or signal `tool_name=null` to finish. **Called repeatedly** - this loop, not a single classification, is what makes the system agentic.
4. **Final response generation** - message + retrieved policy + tool results + escalation decision -> a grounded, honest customer-facing reply.

Safety rules enforced at the agent level:
- Always search the knowledge base before answering a policy question.
- Always call the relevant data tool before answering anything order/account/payment-specific - never invent business data.
- Duplicate charges always escalate to a human, never resolved by AI judgment alone.
- Refunds above the high-value threshold (default $300) always escalate instead of auto-approving.
- A 6-call safety limit prevents the tool-decision loop from running forever; if hit, the turn escalates defensively.

## Knowledge base design

Six policy documents, each chunked into focused, single-topic paragraphs:

| Document | Sub-topics |
| --- | --- |
| Refund Policy | Eligibility, time limits, non-refundable items, damaged-item rule, processing time |
| Return Policy | Return window, condition, packaging, return shipping |
| Shipping Policy | Standard/express delivery, international shipping, tracking, lost packages |
| Payment FAQ | Failed payment, duplicate charge, card decline, receipts, refund method |
| Account Help | Password reset, locked account, email change, suspicious login, account deletion |
| Warranty Policy | Warranty period, covered items, exclusions, claim process |

Retrieval never lets the AI answer a policy question from memory - every
policy answer is grounded in an actual retrieved chunk, with a similarity
score and source document attached. Below the configured minimum score,
retrieval explicitly reports "no relevant policy found" rather than
returning a weak match, which is itself one of the escalation triggers.

## Tool-calling design

| Tool | Used when |
| --- | --- |
| `search_knowledge_base` | Any policy question (refund/return/shipping/payment/account/warranty) |
| `get_order_status` | Order-specific questions; cross-customer lookups are blocked |
| `get_customer_profile` | Customer-specific context, risk flags (suspended/locked/frequent-tickets) |
| `get_payment_status` | Payment/billing questions |
| `create_support_ticket` | Anything needing human follow-up |
| `create_refund_request` | Eligible, non-high-value refunds only |
| `escalate_to_human` | Angry/legal language, duplicate charges, high-value refunds, security issues, low confidence |

## Escalation rules

A **second, independent, deterministic rule engine** (not dependent on AI
output) checks every conversation for:

1. Low AI confidence
2. Unknown intent
3. Angry customer / legal language
4. Explicit request for a human/manager
5. Payment dispute / duplicate charge (from message text or confirmed tool data)
6. High-value refund (over the configured threshold)
7. Lost or delayed order
8. Account security/identity issue
9. Knowledge base retrieval found nothing relevant
10. Any tool call failed this turn

This acts as a safety net on top of the agent's own tool decisions - even
if the tool-decision AI fails, is wrong, or is running in a degraded mock
mode, this engine catches what it missed.

## Mock business data

| Entity | Coverage |
| --- | --- |
| Customers | One of each type: normal, VIP, suspended, new, frequent-tickets |
| Orders | One of each status: processing, shipped, delivered, delayed, cancelled, lost, return-requested |
| Payments | One of each status: paid, failed, refunded, pending, duplicate-charge, chargeback |

`ORD-1006` / `PAY-2006` is a deliberately rich scenario combining a
high-value **lost** order with a **duplicate charge** - useful for testing
multiple escalation paths against the same record.

## Conversation lifecycle

```text
message_received -> intent_classified -> knowledge_retrieved
                  -> tool_decision_made -> tool_executed
                  -> escalation_checked -> response_generated
                  -> resolved | ticket_created | escalated | needs_clarification
```

## Screenshots

The screenshots below were captured from the running demo workflow after seeding mock customers, orders, payments, policy documents, and example conversations.

### Dashboard overview
![Dashboard overview](docs/screenshots/01_dashboard_home.png)

### Live chat
![Live chat](docs/screenshots/02_live_chat.png)

### AI response with tool-driven workflow
![Live chat response](docs/screenshots/03_live_chat_response.png)

### Conversation list
![Conversation list](docs/screenshots/04_conversations_table.png)

### Conversation detail trace
![Conversation detail trace](docs/screenshots/05_conversation_detail_trace.png)

### Human support tickets
![Tickets queue](docs/screenshots/06_tickets_queue.png)

### Knowledge base and retrieval
![Knowledge base](docs/screenshots/07_knowledge_base_search.png)

### Tool call logs
![Tool call logs](docs/screenshots/08_tool_call_logs.png)

### Analytics
![Analytics](docs/screenshots/09_analytics.png)

### FastAPI Swagger docs
![FastAPI Swagger docs](docs/screenshots/10_fastapi_swagger_docs.png)

## Demo video

> _Add a 2-3 minute walkthrough video/GIF here. Suggested script:_
>
> "This is an Agentic Customer Support Workflow Bot. A customer asks a
> question, the system classifies the intent, retrieves the relevant
> policy from a knowledge base, and the agent decides which business
> tools it needs - checking a mock order, customer, or payment record -
> before generating a response. Duplicate charges and high-value refunds
> are never resolved automatically; they're escalated to a human, with a
> ticket created and the full reasoning logged. The dashboard shows every
> conversation, every tool call, and every escalation decision end to end."

## Local setup

Requires Python 3.12+.

```bash
git clone https://github.com/SAHARIARSHOWMIK/agentic-customer-support-bot.git
cd agentic-customer-support-bot

python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate

pip install -r requirements.txt
cp .env.example .env              # defaults to DEMO_MODE=true, SQLite

# Terminal 1 - backend
uvicorn app.main:app --reload

# Terminal 2 - dashboard
pip install -r dashboard/requirements.txt
streamlit run dashboard/app.py
```

Open the dashboard at **http://localhost:8501** and the API docs at
**http://localhost:8000/docs**. On the **Home** page, click **Load Demo
Data Now** to seed mock customers/orders/payments, the knowledge base,
and run the 6 demo conversation scenarios - no credentials required.

### Connecting real AI / real RAG embeddings

Set in `.env`:

```env
DEMO_MODE=false
ANTHROPIC_API_KEY=...
```

The embedding model (`all-MiniLM-L6-v2`) downloads automatically on first
use - no API key needed for that part, it runs locally. See
[`docs/DEPLOYMENT.md`](docs/DEPLOYMENT.md) for details.

## Docker / full stack

```bash
docker compose up --build
```

Brings up PostgreSQL, the FastAPI backend (`:8000`), and the Streamlit
dashboard (`:8501`) together, in demo mode by default. See
[`docs/DEPLOYMENT.md`](docs/DEPLOYMENT.md) for the cloud deployment plan.

## Cloud demo

> _Add links once deployed:_
> - Dashboard: `https://your-dashboard-url`
> - API docs: `https://your-backend-url/docs`
>
> The cloud demo uses mock business data only - no real customer/order/
> payment systems are ever connected.

## API endpoints

| Method | Path | Description |
| --- | --- | --- |
| POST | `/chat/message` | Send a customer message, run the full workflow |
| GET | `/conversations` | List conversations (filter by status/escalation) |
| GET | `/conversations/{id}` | Full conversation detail with messages |
| POST | `/intent/classify` | Classify a raw message (testing/tuning) |
| GET | `/knowledge` | List knowledge base documents |
| GET | `/knowledge/search` | Test retrieval directly |
| POST | `/knowledge/reindex` | (Re)compute embeddings (real-mode only) |
| GET | `/customers`, `/customers/{code}` | Mock CRM |
| GET | `/orders/{code}` | Mock Orders API |
| GET | `/payments/{order_code}` | Mock Payments API |
| GET | `/tickets`, `/tickets/{id}` | List/get support tickets |
| PATCH | `/tickets/{id}` | Update status/admin notes (human review) |
| GET | `/tool-call-logs` | All agent tool activity |
| GET | `/audit-logs` | Full workflow audit trail |
| GET | `/dashboard/metrics` | Summary counts |
| POST | `/demo/seed` | Seed mock data + knowledge base + run 6 demo conversations |

Full interactive documentation is available at `/docs` (Swagger) and `/redoc`.

## Database schema

```mermaid
erDiagram
    CUSTOMERS ||--o{ CONVERSATIONS : has
    CUSTOMERS ||--o{ ORDERS : places
    CUSTOMERS ||--o{ TICKETS : owns
    ORDERS ||--o| PAYMENTS : has
    CONVERSATIONS ||--o{ MESSAGES : contains
    CONVERSATIONS ||--o{ RETRIEVAL_LOGS : has
    CONVERSATIONS ||--o{ TOOL_CALLS : has
    CONVERSATIONS ||--o{ AUDIT_LOGS : has
    CONVERSATIONS |o--o| TICKETS : may_link
    KNOWLEDGE_DOCUMENTS ||--o{ KNOWLEDGE_CHUNKS : split_into

    CUSTOMERS {
        int id
        string customer_code
        string customer_type
        string account_status
    }
    CONVERSATIONS {
        int id
        int customer_id
        string status
        string final_intent
        bool escalated
    }
    MESSAGES {
        int id
        int conversation_id
        string sender
        text text
        string intent
        float intent_confidence
    }
    KNOWLEDGE_CHUNKS {
        int id
        int document_id
        text text
        json embedding
    }
    TOOL_CALLS {
        int id
        int conversation_id
        string tool_name
        json tool_input
        json tool_output
        string status
    }
    TICKETS {
        int id
        string ticket_code
        string category
        string priority
        string status
    }
```

Every conversation is traceable end to end:

```text
Message received -> intent classified -> knowledge retrieved
-> tool(s) called -> escalation checked -> response generated
-> resolved / ticket created / escalated -> logged at every step
```

## Testing strategy

```bash
pytest -v
```

52 tests covering: intent classification (all 10 intents + status routing),
RAG retrieval (every policy category + missing-info handling), mock
business API tools (correct data, 404 on unknown codes, cross-customer
lookup blocking), full end-to-end workflows (all 6 demo scenarios run
through the real `/chat/message` endpoint), and dedicated **safety tests**:
the AI never invents order status, never auto-approves a high-value
refund, never answers confidently when no policy is found, never hides a
tool failure, and never skips escalation for angry customers, duplicate
charges, suspicious logins, or low-confidence intents. CI runs the full
suite on every push via GitHub Actions.

## Resume highlights

```text
Built an agentic AI customer support automation system using RAG,
tool-calling, mock CRM/order/payment APIs, and structured workflow logic
to answer customer queries, retrieve policy knowledge, check business
data, and create support tickets.

Designed an escalation and human-in-the-loop workflow that detects
low-confidence answers, payment disputes, angry customers, missing policy
information, high-risk refund cases, and account-sensitive issues before
routing them to human support.

Implemented a full support operations dashboard with conversation
history, retrieved knowledge, tool-call logs, ticket management,
escalation tracking, audit logs, demo scenarios, Docker deployment, CI
testing, and recruiter-friendly analytics.
```

## License

MIT - see [LICENSE](LICENSE).
