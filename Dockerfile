FROM python:3.12-slim

WORKDIR /app

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    HF_HOME=/app/.cache/huggingface

# No OS-level dependencies are required for the demo-mode path (mock
# intent classifier, mock tool decisions, mock keyword-overlap retrieval).
# sentence-transformers (for the real RAG path, DEMO_MODE=false) is a
# pure-Python/PyTorch dependency installed via pip below - no system
# packages like tesseract are needed for this project.

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY app ./app

EXPOSE 8000

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
