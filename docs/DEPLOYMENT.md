# Deployment Guide

This project can run three ways:

1. **Local, no Docker** - `uvicorn` + `streamlit run`, SQLite (see main README).
2. **Local, Docker Compose** - full stack with PostgreSQL (this doc, section 1).
3. **Cloud demo** - backend + dashboard deployed separately (this doc, section 2).

---

## 1. Local stack with Docker Compose

```bash
docker compose up --build
```

- Dashboard: http://localhost:8501
- API docs (Swagger): http://localhost:8000/docs
- Health check: http://localhost:8000/health

By default `DEMO_MODE=true`, so the stack works immediately with **no
credentials**: intent classification, RAG retrieval, and tool decisions
all use deterministic rule-based mocks (no embedding model download, no
Anthropic API key). Open the dashboard's **Home** page and click
**Load Demo Data Now** to seed mock customers/orders/payments, the
knowledge base, and run the 6 demo conversation scenarios.

### Running against real AI / real RAG embeddings

Create a `.env` file in the project root (docker compose loads it
automatically):

```env
DEMO_MODE=false
ANTHROPIC_API_KEY=sk-ant-...
```

With `DEMO_MODE=false`:
- Intent classification, tool decisions, and response generation call the
  Anthropic API with forced structured output.
- RAG retrieval switches from keyword overlap to real sentence-transformer
  embeddings (`all-MiniLM-L6-v2` by default) with cosine similarity. This
  model is downloaded automatically on first use (no API key required for
  this part - it's a local model) and cached in the `model_cache` Docker
  volume so it persists across container restarts instead of re-downloading
  every time. The first request after switching to real mode will be
  slower while the model downloads (roughly 80MB).
- You can call `POST /knowledge/reindex` to pre-compute embeddings for all
  knowledge chunks ahead of time, rather than waiting for the first
  customer query to trigger it lazily.

---

## 2. Cloud demo deployment

The cloud demo deploys the backend and dashboard as **separate services**.
Running in `DEMO_MODE=true` is strongly recommended for the public demo -
it's faster, avoids AI API costs for visitors, and avoids the embedding
model download entirely.

### 2.1 Database

Use any managed PostgreSQL provider (Render, Railway, Supabase, Neon, etc.).
Copy the connection string:

```text
postgresql://user:password@host:5432/dbname
```

### 2.2 Backend (FastAPI)

Deploy the root `Dockerfile` to a container platform with these
environment variables:

| Variable | Value |
| --- | --- |
| `ENV` | `production` |
| `DEMO_MODE` | `true` (recommended) or `false` |
| `DATABASE_URL` | your managed Postgres connection string |
| `ANTHROPIC_API_KEY` | only needed if `DEMO_MODE=false` |

The container listens on port `8000` and exposes:
- `GET /health` - use this as the platform's health check
- `GET /docs` - interactive API documentation
- `POST /seed/mock-data`, `POST /knowledge/seed` - can be called directly,
  or via the dashboard's one-click **Load Demo Data Now** button (which
  calls `POST /demo/seed`, doing both plus running the 6 demo conversations)

**Note on conversation data:** unlike Projects 1/2, this system never
writes to local disk for user-facing content - everything (conversations,
tickets, tool calls, knowledge chunks) lives in the database, so there's
no ephemeral-filesystem concern for a cloud deployment. The only
filesystem write is the optional sentence-transformers model cache when
`DEMO_MODE=false`, which simply re-downloads on restart if not backed by
a persistent volume - it doesn't affect correctness, only cold-start speed.

### 2.3 Dashboard (Streamlit)

Deploy `dashboard/Dockerfile` (build context = project root) with:

| Variable | Value |
| --- | --- |
| `API_BASE_URL` | the public URL of the backend deployed in 2.2 |

The container listens on port `8501`.

### 2.4 Seeding the demo

After both services are live, open the dashboard's **Home** page and
click **Load Demo Data Now** (or call `POST /demo/seed` on the backend
directly). This seeds mock business data + the knowledge base and runs
the 6 demo conversation scenarios end to end, so a visitor immediately
sees populated Conversations, Tickets, Tool Call Logs, and Analytics pages.

### 2.5 Add the links to the README

```markdown
## Live demo
- Dashboard: https://your-dashboard-url
- API docs: https://your-backend-url/docs
```

---

## Summary of safety guarantees in any deployment

- The AI never approves a high-value refund automatically - it always
  escalates for orders above the configured threshold (`app/services/agent.py`
  + `app/services/escalation.py`).
- Duplicate charges and payment disputes are never resolved by AI
  judgment alone - they always create a ticket and escalate
  (`app/services/mock_tool_decision.py` / `app/services/ai_tool_decision.py`).
- The escalation rule engine (`app/services/escalation.py`) is a
  deterministic safety net independent of AI output, so a failed or
  degraded AI call still results in correct escalation behavior.
- Every tool call, AI decision, and escalation is logged to the audit
  trail (`app/services/audit.py`), visible in full on the dashboard's
  Conversation Detail and Tool Call Logs pages.
