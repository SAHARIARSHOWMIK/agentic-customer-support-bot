"""
Centralized application configuration.

All environment-driven settings live here so the rest of the codebase
never reads os.environ directly. This makes it trivial to switch between
demo mode (no embedding model download or AI credentials needed) and a
real RAG/AI setup.
"""

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8")

    # --- App ---
    app_name: str = "Agentic Customer Support Workflow Bot"
    env: str = "development"
    demo_mode: bool = True

    # --- Database ---
    database_url: str = "sqlite:///./app.db"

    # --- RAG ---
    embedding_model: str = "all-MiniLM-L6-v2"
    retrieval_top_k: int = 3
    retrieval_min_score: float = 0.35

    # --- AI ---
    anthropic_api_key: str = ""
    anthropic_model: str = "claude-sonnet-4-6"

    # --- Intent confidence thresholds ---
    intent_auto_threshold: float = 0.80
    intent_review_threshold: float = 0.60

    # --- Escalation rules ---
    high_value_refund_threshold: float = 300


settings = Settings()
