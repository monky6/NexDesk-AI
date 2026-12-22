"""Application configuration loaded from environment variables.

Keeping all settings in one place avoids scattering `os.getenv()` calls across
the codebase and makes deployment on Render / Vercel much easier.
"""

from functools import lru_cache
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Typed environment settings with safe defaults for local development."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    APP_NAME: str = "NexDesk AI"
    ENVIRONMENT: str = "development"
    DEBUG: bool = True

    # Defaults to SQLite locally so the app runs immediately without PostgreSQL.
    # In production (Neon), set DATABASE_URL to your PostgreSQL connection string.
    DATABASE_URL: str = "sqlite:///./nexdesk.db"

    # Security / JWT settings
    SECRET_KEY: str = "nexdesk-dev-secret-change-in-production-min-32-chars"
    JWT_ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60 * 24  # 24 hours

    # Groq AI API settings
    GROQ_API_KEY: str = ""
    GROQ_MODEL: str = "llama-3.3-70b-versatile"
    GROQ_API_URL: str = "https://api.groq.com/openai/v1/chat/completions"

    # Comma-separated list of allowed frontend origins for CORS
    CORS_ORIGINS: str = "http://localhost:5173,http://127.0.0.1:5173"

    @property
    def normalized_database_url(self) -> str:
        """Convert legacy `postgres://` URLs (sometimes used by PaaS providers)
        to `postgresql://`, which SQLAlchemy 2.0 requires.
        """
        url = self.DATABASE_URL.strip()
        if url.startswith("postgres://"):
            return url.replace("postgres://", "postgresql://", 1)
        return url

    @property
    def cors_origin_list(self) -> list[str]:
        """Parse comma-separated CORS origins into a clean Python list."""
        origins = [o.strip() for o in self.CORS_ORIGINS.split(",") if o.strip()]
        return origins or ["http://localhost:5173"]


@lru_cache
def get_settings() -> Settings:
    """Return a cached Settings instance so `.env` is read only once."""
    return Settings()


settings = get_settings()
