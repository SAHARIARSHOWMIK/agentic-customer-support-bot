# Changelog

## 2.0.0 — React Operations Console Upgrade

### Added
- React and TypeScript support-operations console with route-level code splitting.
- Operations overview with intent, risk, ticket, and tool-call analytics.
- Interactive live-support workspace showing AI response rationale and escalation notices.
- Conversation trace workspace for messages, RAG evidence, tools, and audit events.
- Human ticket queue with notes, review states, and resolution controls.
- Knowledge-base library and retrieval diagnostics.
- Agent tool-call observability and searchable audit analytics.
- `GET /dashboard/overview`, `GET /conversations/{id}/trace`, and `POST /demo/bootstrap`.
- Separate backend, frontend, and container-build CI jobs.
- React/Nginx production container and updated Docker Compose stack.
- Nine refreshed screenshots captured from the running application.

### Changed
- Replaced the previous Streamlit dashboard with a responsive React console.
- Expanded backend analytics, CORS configuration, and integration coverage.
- Updated Windows setup and launch scripts.
- Refreshed repository documentation for same-repository upgrades.

### Preserved
- Deterministic demo mode.
- Structured intent classification and tool-decision contracts.
- RAG retrieval, mock CRM/order/payment tools, ticketing, escalation logic, and audit logs.
- Optional Anthropic and sentence-transformer live paths.
