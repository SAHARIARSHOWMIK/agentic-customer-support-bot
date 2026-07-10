# Deployment Guide

## Local development

```bash
python -m venv .venv
# Windows: .venv\Scripts\activate
# macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
uvicorn app.main:app --reload
```

In a second terminal:

```bash
cd frontend
npm install
npm run dev
```

Open `http://localhost:5173` and load showcase data with `POST /demo/bootstrap`
or `seed_demo.bat`.

## Docker Compose

```bash
docker compose up --build
```

Services:

- React/Nginx console: `http://localhost:8080`
- FastAPI: `http://localhost:8000`
- Swagger: `http://localhost:8000/docs`
- PostgreSQL: internal service `db`

## Live AI and embeddings

Set the following in `.env`:

```env
DEMO_MODE=false
ANTHROPIC_API_KEY=your_key
ANTHROPIC_MODEL=claude-sonnet-4-6
EMBEDDING_MODEL=all-MiniLM-L6-v2
```

The model downloads on first use and persists in the Docker `model_cache` volume.

## Production hardening

- Put the frontend behind HTTPS and a managed reverse proxy.
- Replace default PostgreSQL credentials and store secrets in a secret manager.
- Restrict CORS origins to deployed domains.
- Add authentication and organization isolation before real customer use.
- Replace mock CRM/order/payment adapters with authenticated, rate-limited clients.
- Add database migrations, backups, alerting, log retention, and privacy controls.
