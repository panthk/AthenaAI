"""Application configuration.

All secrets and tunables come from environment variables (or a local `.env`);
nothing sensitive is hard-coded. See `.env.example` for the full list.
"""
from __future__ import annotations

from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Typed settings loaded from the environment.

    Field names map case-insensitively to env vars (e.g. `anthropic_api_key`
    reads `ANTHROPIC_API_KEY`).
    """

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    # --- Secrets ---
    anthropic_api_key: str = ""
    tavily_api_key: str = ""
    database_url: str = "postgresql+asyncpg://athena:athena@localhost:5432/athena"

    # --- LLM ---
    # "anthropic" (default, real runs) or "ollama" (free local models — no API
    # credits needed; useful for testing the pipeline without a paid key).
    llm_provider: str = "anthropic"
    anthropic_model: str = "claude-opus-4-8"
    llm_timeout_seconds: float = 60.0
    llm_max_retries: int = 5
    llm_max_parse_retries: int = 2

    # Only used when llm_provider="ollama". Requires a local `ollama serve`
    # with the model pulled (`ollama pull llama3.2`).
    ollama_base_url: str = "http://localhost:11434"
    ollama_model: str = "llama3.2"

    # Only used when the provider is "gemini". A free API key comes from Google
    # AI Studio; `gemini_model` is configurable since available model ids change.
    gemini_api_key: str = ""
    gemini_base_url: str = "https://generativelanguage.googleapis.com"
    gemini_model: str = "gemini-2.0-flash"

    # --- Frontend / API surface ---
    # Origins allowed to call the API from a browser (the Next.js dev server).
    cors_allow_origins: list[str] = ["http://localhost:3000"]
    # Where generated export files (Markdown/PDF) are written.
    export_dir: str = "exports"

    # --- Search / retrieval ---
    search_provider: str = "tavily"
    tavily_base_url: str = "https://api.tavily.com"
    search_timeout_seconds: float = 30.0
    search_max_results: int = 5

    # --- Orchestration ---
    # Stagger parallel subquestion calls so we don't fire every Anthropic call
    # at once and trip rate limits (CLAUDE.md risk area).
    subquestion_stagger_seconds: float = 0.5
    # How many times the report/refine agent re-prompts when its output violates
    # the citation invariants before the run fails explicitly.
    report_max_validation_retries: int = 2

    # --- Dev convenience ---
    # Create tables on startup instead of requiring an Alembic run. Use Alembic
    # (see alembic/) for anything resembling production.
    auto_create_tables: bool = True


@lru_cache
def get_settings() -> Settings:
    """Return a cached Settings instance."""
    return Settings()
