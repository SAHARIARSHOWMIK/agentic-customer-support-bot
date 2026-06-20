# Verification report

Project: Agentic Customer Support Workflow Bot

## Checks performed

- Project structure inspected.
- Backend dependencies installed in the sandbox.
- Test suite executed in demo mode with in-memory SQLite.
- Backend started successfully with Uvicorn.
- `/health` endpoint returned `status=ok`.
- Demo seed endpoint created mock customers, orders, payments, policy documents, chunks, and demo conversations.
- Streamlit dashboard started successfully.
- Real dashboard/API screenshots captured from the running project.
- GitHub Actions workflow updated with `PYTHONPATH` and Python 3.12.
- `app/__init__.py` is present.
- `.gitattributes` added to reduce Windows/GitHub line-ending problems.
- Local/private files excluded from the final package.

## Test result

```text
52 passed
```

## Fixes applied

1. Fixed `/knowledge/search` route ordering so it is not captured by `/knowledge/{document_id}`.
2. Expanded account-security detection so messages like "Someone logged into my account without my permission" trigger escalation.
3. Updated README screenshots and GitHub links.
4. Added Windows setup/start scripts.
5. Added GitHub upload guide and verification report.
