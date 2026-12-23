"""Environment-based application configuration."""

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Configuration loaded from environment variables or a local .env file."""

    database_url: str = "postgresql+psycopg://postgres:CHANGE_ME@localhost:5432/ats_screener"
    app_env: str = "development"
    debug: bool = False
    api_prefix: str = "/api"
    max_resume_text_length: int = 100_000
    max_upload_file_bytes: int = 10 * 1024 * 1024  # 10 MB
    # Matcher backend: "real" (Member 3's matching package) or "mock" (explicit test fallback)
    matcher_backend: str = "real"
    # Semantic mode passed to matching.match(): "auto" (SBERT if cached, else TF-IDF), "sbert", or "tfidf"
    semantic_mode: str = "auto"
    cors_origins: list[str] = [
        "http://localhost:8000",
        "http://127.0.0.1:8000",
        "http://localhost:5500",
        "http://127.0.0.1:5500",
        "http://localhost:5173",
        "http://127.0.0.1:5173",
    ]

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
        case_sensitive=False,
    )


settings = Settings()
