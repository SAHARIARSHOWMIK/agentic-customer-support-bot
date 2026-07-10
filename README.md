# Agentic Customer Support Workflow Bot

![Python](https://img.shields.io/badge/Python-3.12-3776AB?logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-0.115-009688?logo=fastapi&logoColor=white)
![React](https://img.shields.io/badge/React-TypeScript-61DAFB?logo=react&logoColor=06111f)
![PostgreSQL](https://img.shields.io/badge/PostgreSQL-16-336791?logo=postgresql&logoColor=white)
![RAG](https://img.shields.io/badge/RAG-Grounded_Retrieval-7C5CFF)
![Agentic AI](https://img.shields.io/badge/Agentic_AI-Tool_Calling-16C7A2)
![Docker](https://img.shields.io/badge/Docker-Compose-2496ED?logo=docker&logoColor=white)
![Tests](https://github.com/SAHARIARSHOWMIK/agentic-customer-support-bot/actions/workflows/tests.yml/badge.svg)
![License](https://img.shields.io/badge/License-MIT-yellow.svg)

> A full-stack, human-in-the-loop customer-support automation platform that combines structured intent classification, RAG policy retrieval, agent tool calling, mock CRM/order/payment systems, deterministic escalation rules, human ticketing, analytics, and an append-only audit trail.

This is not a generic chatbot. Each message moves through an observable workflow:

```text
Message received
  -> structured intent and risk classification
  -> grounded knowledge retrieval
  -> iterative agent tool decisions
  -> controlled business-tool execution
  -> independent escalation safety check
  -> customer response or human ticket
  -> metrics and audit evidence
```

## Why this project matters

Support teams repeatedly switch between policy documents, order systems, payment records, CRM data, and ticket queues. Generic chatbots can answer fluently but may invent business data or miss risky cases. This platform separates responsibilities:

- the AI classifies, retrieves, reasons, and proposes actions;
- approved tools provide business data;
- deterministic rules independently check safety;
- humans own sensitive or uncertain outcomes;
- every stage is recorded for review.

## Platform capabilities

| Capability | Implementation |
| --- | --- |
| Multi-turn support | Conversations can remain anonymous or link to controlled customer records |
| Structured intent analysis | 10 support intents with confidence, risk, data requirements, and escalation flags |
| RAG | Six policy documents, paragraph-level chunks, similarity scores, and explicit missing-information behavior |
| Agent loop | Repeated tool decisions until the agent has sufficient grounded context or reaches its safety limit |
| Business tools | Knowledge search, customer profile, order status, payment status, ticket creation, refunds, and escalation |
| Deterministic safety | Independent rules for disputes, angry/legal language, security issues, high-value refunds, low confidence, missing policy, and tool failures |
| Human workflow | Priority tickets, review state, reviewer notes, resolution controls, and audit events |
| Operations console | React dashboard, live support, traces, tickets, RAG explorer, tools, analytics, and integrations |
| Demo mode | Complete reproducible showcase without external credentials |
| Live mode | Optional Anthropic structured outputs and sentence-transformer embeddings |
| Deployment | FastAPI, React/Nginx, PostgreSQL, Docker Compose, and GitHub Actions |

## Screenshots

All screenshots were captured from the running React application connected to the running FastAPI backend with seeded workflow data.

### Operations overview

![Operations overview](docs/screenshots/01_operations_overview.png)

### Live support and agent decision trace

![Live support](docs/screenshots/02_live_support_agent_trace.png)

### Conversation evidence and tool path

![Conversation trace](docs/screenshots/03_conversation_trace.png)

### Human ticket queue

![Ticket queue](docs/screenshots/04_human_ticket_queue.png)

### Knowledge base and RAG explorer

![Knowledge explorer](docs/screenshots/05_knowledge_rag_explorer.png)

### Ranked retrieval evidence

![Retrieval results](docs/screenshots/06_retrieval_results.png)

### Agent tool-call observability

![Tool calls](docs/screenshots/07_tool_call_observability.png)

### Audit trail and analytics

![Audit analytics](docs/screenshots/08_audit_analytics.png)

### Safety and integrations

![Safety and integrations](docs/screenshots/09_safety_integrations.png)

## Architecture

```mermaid
flowchart LR
    UI[React operations console] --> API[FastAPI API]
    API --> INTENT[Intent + risk classification]
    INTENT --> RAG[Policy retrieval]
    RAG --> LOOP[Agent tool-decision loop]
    LOOP --> TOOLS[CRM / orders / payments / tickets]
    TOOLS --> SAFETY[Deterministic escalation engine]
    SAFETY --> RESPONSE[Grounded response]
    SAFETY --> HUMAN[Human ticket workflow]
    API --> DB[(PostgreSQL / SQLite)]
    INTENT --> AUDIT[Append-only audit trail]
    RAG --> AUDIT
    LOOP --> AUDIT
    SAFETY --> AUDIT
    HUMAN --> AUDIT
```

### Backend modules

- `chat_orchestration.py` coordinates the end-to-end turn.
- `ai_intent.py`, `ai_tool_decision.py`, and `ai_response.py` implement validated live AI paths.
- deterministic mock services make the entire workflow reproducible in demo mode.
- `retrieval.py` switches between keyword-overlap demo retrieval and real embeddings.
- `agent.py` executes only approved tools and enforces a maximum-loop safety limit.
- `escalation.py` applies independent risk rules after the agent loop.
- `ticket_service.py` creates human handoffs with lifecycle data.
- `audit.py` records every meaningful workflow event.

## Supported scenarios

- order status, delay, cancellation, and lost-package cases;
- refund and return-policy questions;
- high-value refund escalation;
- failed payments, duplicate charges, and chargebacks;
- account lockout, suspicious login, and identity-sensitive cases;
- angry, legal, or explicit human-request language;
- product and general policy questions;
- retrieval misses and tool failures.

## Local setup on Windows

### Prerequisites

- Python 3.12
- Node.js 22 or newer
- Git

### First-time setup

Double-click:

```text
setup_windows.bat
```

Or run manually:

```powershell
py -3.12 -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
copy .env.example .env
cd frontend
npm install
```

### Run the platform

Start the backend:

```text
start_backend.bat
```

Load the controlled showcase data:

```text
seed_demo.bat
```

Start the React console in a second window:

```text
start_frontend.bat
```

Open:

```text
Operations console: http://localhost:5173
API documentation:  http://localhost:8000/docs
Health endpoint:     http://localhost:8000/health
```

The **Load complete demo workflow** button on the overview page can also seed and execute the controlled scenarios.

## Docker

```bash
docker compose up --build
```

Open:

```text
Operations console: http://localhost:8080
API documentation:  http://localhost:8000/docs
```

## Live AI and real embeddings

Demo mode is the default. For live mode, update `.env`:

```env
DEMO_MODE=false
ANTHROPIC_API_KEY=your_key
ANTHROPIC_MODEL=claude-sonnet-4-6
EMBEDDING_MODEL=all-MiniLM-L6-v2
```

The mock CRM, order, and payment services intentionally remain controlled sample systems. Their service boundaries can be replaced with authenticated production adapters.

## API highlights

| Method | Endpoint | Purpose |
| --- | --- | --- |
| `GET` | `/health` | Runtime and database status |
| `POST` | `/demo/bootstrap` | Seed business data, policies, and complete support scenarios |
| `GET` | `/dashboard/overview` | Operations KPIs and distributions |
| `POST` | `/chat/message` | Run a customer message through the full agent workflow |
| `GET` | `/conversations` | List conversations |
| `GET` | `/conversations/{id}/trace` | Messages, retrievals, tools, audit events, and linked ticket |
| `GET/PATCH` | `/tickets` | Human ticket queue and reviewer decisions |
| `GET` | `/knowledge/search` | Direct retrieval diagnostics |
| `GET` | `/tool-call-logs` | Agent tool observability |
| `GET` | `/audit-logs` | Append-only workflow evidence |

## Testing

Run all backend and frontend checks:

```text
run_tests.bat
```

Or manually:

```bash
pytest -q
cd frontend
npm run lint
npm run build
```

Current verified result:

```text
57 backend tests passed
TypeScript validation passed
React production build passed
```

The GitHub Actions workflow also builds both Docker images.

## Security and reliability controls

- environment-driven credentials and database configuration;
- no real customer data in the public demo;
- cross-customer order lookup protection;
- approved tool allow-list and loop-call limit;
- structured AI output validation;
- explicit no-policy-found behavior;
- deterministic escalation independent from AI judgment;
- human ownership of disputes, high-risk refunds, security issues, and uncertain cases;
- append-only audit events for AI, system, and human actors;
- `.gitignore` and `.dockerignore` rules for credentials, databases, caches, dependencies, and builds.

## Repository structure

```text
app/                        FastAPI API, models, routers, services, schemas
frontend/                   React + TypeScript operations console
frontend/src/pages/         Overview, support, conversations, tickets, RAG, tools, audit
frontend/Dockerfile         Production React/Nginx image
tests/                      57 backend and integration tests
docs/screenshots/           Real application screenshots
docs/DEPLOYMENT.md          Deployment and hardening guide
docker-compose.yml          PostgreSQL + backend + frontend
.github/workflows/tests.yml Backend, frontend, and container CI
```

## Limitations

- Authentication and tenant isolation must be added before real multi-organization deployment.
- CRM, orders, and payment systems are controlled mock adapters rather than external production APIs.
- Live model quality and operating cost depend on the selected provider/model.
- SQLite is intended for local development; PostgreSQL is the deployment target.
- Customer privacy, retention, regulatory review, and observability integrations require organization-specific policies.

## Resume highlights

**Agentic Customer Support Workflow Bot | Python, FastAPI, React, PostgreSQL, RAG, LLMs, Docker**

- Built an agentic customer-support automation platform that classifies intent, retrieves grounded policy evidence, calls approved CRM/order/payment tools, and produces traceable customer responses.
- Developed an independent escalation engine and human ticket workflow for payment disputes, account-security issues, high-value refunds, low-confidence answers, angry customers, and tool failures.
- Implemented a React operations console, conversation-level evidence traces, RAG diagnostics, tool observability, analytics, audit logs, Docker deployment, and 57 automated backend tests.

## License

MIT License. See [LICENSE](LICENSE).
