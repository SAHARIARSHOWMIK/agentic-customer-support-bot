# GitHub upload guide

Recommended repository name:

```text
agentic-customer-support-bot
```

Recommended GitHub description:

```text
Agentic AI customer support workflow bot with RAG, tool calling, mock CRM/order/payment APIs, escalation logic, human tickets, analytics, and audit logs.
```

Recommended topics:

```text
agentic-ai
ai-automation
customer-support
fastapi
streamlit
rag
tool-calling
human-in-the-loop
workflow-automation
python
```

## Upload commands

Create the GitHub repository first. Do not tick README, gitignore, or license.

Then run this from PowerShell inside the extracted folder:

```powershell
cd "C:\Users\showmik\Downloads\agentic-customer-support-bot-github-ready-final"

git init
git add .
git commit -m "Agentic customer support workflow bot"
git branch -M main
git remote add origin https://github.com/SAHARIARSHOWMIK/agentic-customer-support-bot.git
git push -u origin main
```

## After upload

Check:

- README renders correctly.
- Screenshots are visible.
- Actions tab shows the latest workflow run passing.
- No `.env`, `app.db`, `.venv`, local cache, or private credential files appear in the repo.
