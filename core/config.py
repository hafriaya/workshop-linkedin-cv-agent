"""
Application configuration.

All settings are loaded from environment variables / .env file.
Single source of truth for model names, thresholds, and server config.
"""

from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    """Global application settings loaded from environment."""

    # ── LLM Configuration ──────────────────────────────────────────────
    LLM_MODEL: str = "gemini-2.5-flash"
    GOOGLE_API_KEY: str = ""

    # ── Pipeline Configuration ─────────────────────────────────────────
    QUALITY_THRESHOLD: int = 80   # Minimum score to accept generated CV
    MAX_ITERATIONS: int = 3       # Max generate→review cycles

    # ── Server ─────────────────────────────────────────────────────────
    HOST: str = "0.0.0.0"
    PORT: int = 8000
    DEBUG: bool = True

    model_config = {
        "env_file": ".env",
        "case_sensitive": True,
    }


# Singleton instance used across the application
settings = Settings()
