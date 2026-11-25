"""Application settings, read from environment variables."""

from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Settings for the API. Every field can be overridden by an environment variable
    with the same name in upper case (for example ``DATABASE_URL``)."""

    model_config = SettingsConfigDict(extra="ignore")

    # Local development default (matches docker-compose.yml); never a production secret.
    database_url: str = (
        "postgresql+psycopg://driving_theory:driving_theory@localhost:5432/driving_theory"
    )


@lru_cache
def get_settings() -> Settings:
    """Return the settings, created once per process."""
    return Settings()
