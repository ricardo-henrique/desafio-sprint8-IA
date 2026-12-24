from functools import lru_cache
from typing import Annotated, Literal

from pydantic import SecretStr, field_validator, model_validator
from pydantic_settings import BaseSettings, NoDecode, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    app_env: Literal["development", "production"] = "development"
    secret_key: SecretStr = SecretStr(
        "development-only-change-this-secret-before-production-2026"
    )
    database_url: str
    cors_origins: Annotated[list[str], NoDecode] = ["http://localhost:3000"]
    supabase_url: str
    supabase_service_role_key: SecretStr
    supabase_storage_bucket: str = "contracts-pdf"
    supabase_storage_timeout_seconds: float = 30.0
    database_pool_size: int = 5
    database_pool_timeout_seconds: float = 30.0
    max_document_size_mb: int = 25
    max_document_pages: int = 500
    gemini_api_key: str | None = None
    gemini_model: str = "gemini-3.8-flash"
    gemini_timeout_seconds: float = 60.0
    gemini_max_output_tokens: int = 8192

    @model_validator(mode="after")
    def validate_supabase_configuration(self) -> "Settings":
        if not self.database_url.startswith("postgresql+asyncpg://"):
            raise ValueError("DATABASE_URL must use postgresql+asyncpg for Supabase")
        if not self.supabase_service_role_key.get_secret_value().strip():
            raise ValueError("SUPABASE_SERVICE_ROLE_KEY is required")
        if not self.supabase_storage_bucket.strip():
            raise ValueError("SUPABASE_STORAGE_BUCKET is required")
        if not self.supabase_url.startswith("https://"):
            raise ValueError("SUPABASE_URL must use HTTPS")
        if self.database_pool_size < 1:
            raise ValueError("DATABASE_POOL_SIZE must be positive")
        if self.database_pool_timeout_seconds <= 0:
            raise ValueError("DATABASE_POOL_TIMEOUT_SECONDS must be positive")
        if self.app_env == "production":
            secret = self.secret_key.get_secret_value()
            if len(secret) < 32 or secret.startswith("development-only-"):
                raise ValueError("SECRET_KEY must be a strong production secret")
            if not self.cors_origins or any(
                not origin.startswith("https://") for origin in self.cors_origins
            ):
                raise ValueError(
                    "Production CORS_ORIGINS must contain only HTTPS origins"
                )
        return self

    def ensure_credentials_configured(self) -> None:
        service_role_key = self.supabase_service_role_key.get_secret_value()
        if (
            "<URL_ENCODED_DB_PASSWORD>" in self.database_url
            or service_role_key == "<SUPABASE_SERVICE_ROLE_KEY>"
        ):
            raise RuntimeError(
                "Replace Supabase credential placeholders in backend/.env"
            )
        if self.app_env == "production":
            secret = self.secret_key.get_secret_value()
            if len(secret) < 32 or secret.startswith("development-only-"):
                raise RuntimeError("Configure a strong production SECRET_KEY")

    @field_validator("cors_origins", mode="before")
    @classmethod
    def parse_cors_origins(cls, value: object) -> object:
        if isinstance(value, str):
            return [origin.strip() for origin in value.split(",") if origin.strip()]
        return value


@lru_cache
def get_settings() -> Settings:
    return Settings()
