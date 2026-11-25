"""Validated application configuration loaded from environment variables."""

from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Settings shared by the API, migrations, and AI adapter."""

    database_url: str = (
        "postgresql+asyncpg://spendwise:spendwise@localhost:5432/spendwise"
    )
    groq_api_key: str = ""
    groq_model: str = "openai/gpt-oss-20b"
    groq_input_cost_per_million: float = 0.075
    groq_output_cost_per_million: float = 0.30
    cors_origins: str = "http://localhost:3000"
    trace_dir: str = "./traces"
    environment: str = "development"

    model_config = SettingsConfigDict(
        env_file=(".env", "../.env"), env_file_encoding="utf-8", extra="ignore"
    )

    @property
    def allowed_origins(self) -> list[str]:
        """Return configured browser origins as a normalized list."""
        return [
            origin.strip() for origin in self.cors_origins.split(",") if origin.strip()
        ]


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Load settings once so application components share one configuration."""
    return Settings()


settings = get_settings()
