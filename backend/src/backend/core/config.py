from functools import lru_cache
from typing import Annotated

from pydantic import field_validator
from pydantic_settings import BaseSettings, NoDecode, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    app_env: str = "development"
    secret_key: str = "development-only-change-this-secret-before-production-2026"
    database_url: str = "sqlite+aiosqlite:///./backend.db"
    cors_origins: Annotated[list[str], NoDecode] = ["http://localhost:3000"]
    document_storage_dir: str = "./storage/documents"
    max_document_size_mb: int = 25
    max_document_pages: int = 500
    gemini_api_key: str | None = None
    gemini_model: str = "gemini-3.6-flash"
    gemini_timeout_seconds: float = 60.0
    gemini_max_output_tokens: int = 3000

    @field_validator("cors_origins", mode="before")
    @classmethod
    def parse_cors_origins(cls, value: object) -> object:
        if isinstance(value, str):
            return [origin.strip() for origin in value.split(",") if origin.strip()]
        return value


@lru_cache
def get_settings() -> Settings:
    return Settings()
