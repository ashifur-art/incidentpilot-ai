from functools import lru_cache
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_name: str = "IncidentPilot AI"
    env: str = "development"
    database_url: str = "postgresql+asyncpg://postgres:postgres@localhost:5432/incidentpilot"
    db_echo: bool = False
    jwt_secret_key: str = "dev-change-me-secret-key"
    jwt_algorithm: str = "HS256"
    jwt_access_token_expire_minutes: int = 30


@lru_cache
def get_settings() -> Settings:
    return Settings()
