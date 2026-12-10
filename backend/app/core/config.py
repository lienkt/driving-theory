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
    azure_ai_project_endpoint: str | None = None
    azure_ai_agent_name: str | None = None
    azure_existing_aiproject_endpoint: str | None = None
    azure_existing_agent_id: str | None = None
    azure_openai_endpoint: str | None = None
    azure_openai_embedding_deployment: str | None = None
    tutor_embedding_dimensions: int = 1536
    tutor_similarity_threshold: float = 0.58
    tutor_allowed_origins: list[str] = ["http://localhost:5173"]

    @property
    def foundry_project_endpoint(self) -> str | None:
        return self.azure_ai_project_endpoint or self.azure_existing_aiproject_endpoint

    @property
    def foundry_agent_name(self) -> str | None:
        agent_reference = self.azure_ai_agent_name or self.azure_existing_agent_id
        return agent_reference.partition(":")[0] if agent_reference else None


@lru_cache
def get_settings() -> Settings:
    """Return the settings, created once per process."""
    return Settings()
