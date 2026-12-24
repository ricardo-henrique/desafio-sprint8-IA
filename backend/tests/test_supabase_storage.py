import httpx
import pytest
from pydantic import SecretStr, ValidationError

import backend.storage as storage_module
from backend.core.config import Settings
from backend.storage import (
    StorageObjectNotFound,
    SupabaseDocumentStorage,
)


def supabase_settings() -> Settings:
    return Settings(
        database_url=(
            "postgresql+asyncpg://postgres:test-password@"
            "db.project.supabase.co:5432/postgres?ssl=require"
        ),
        supabase_url="https://project.supabase.co/",
        supabase_service_role_key=SecretStr("test-service-role-key"),
        supabase_storage_bucket="private-pdfs",
    )


@pytest.mark.asyncio
async def test_supabase_storage_upload_download_and_delete(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    requests: list[httpx.Request] = []

    def handle_request(request: httpx.Request) -> httpx.Response:
        requests.append(request)
        if request.method == "GET":
            return httpx.Response(200, content=b"%PDF-test")
        return httpx.Response(200, json={"Key": "org/contract/document.pdf"})

    transport = httpx.MockTransport(handle_request)
    async_client = httpx.AsyncClient
    monkeypatch.setattr(
        storage_module.httpx,
        "AsyncClient",
        lambda **kwargs: async_client(transport=transport, **kwargs),
    )

    storage = SupabaseDocumentStorage(supabase_settings())
    key = "organization/contract/document.pdf"
    await storage.upload(key, b"%PDF-test")
    downloaded = await storage.download(key)
    await storage.delete(key)

    assert downloaded == b"%PDF-test"
    assert [request.method for request in requests] == ["POST", "GET", "DELETE"]
    assert all(
        request.url.path == f"/storage/v1/object/private-pdfs/{key}"
        for request in requests
    )
    assert requests[0].content == b"%PDF-test"
    assert requests[0].headers["content-type"] == "application/pdf"
    assert requests[0].headers["x-upsert"] == "false"
    assert requests[0].headers["apikey"] == "test-service-role-key"


@pytest.mark.asyncio
async def test_supabase_storage_reports_missing_download(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    async_client = httpx.AsyncClient
    monkeypatch.setattr(
        storage_module.httpx,
        "AsyncClient",
        lambda **kwargs: async_client(
            transport=httpx.MockTransport(
                lambda request: httpx.Response(404, request=request)
            ),
            **kwargs,
        ),
    )

    with pytest.raises(StorageObjectNotFound):
        await SupabaseDocumentStorage(supabase_settings()).download(
            "organization/contract/missing.pdf"
        )


def test_supabase_storage_requires_server_credentials() -> None:
    with pytest.raises(ValidationError, match="SUPABASE_SERVICE_ROLE_KEY"):
        Settings(
            database_url=(
                "postgresql+asyncpg://postgres:test-password@"
                "db.project.supabase.co:5432/postgres?ssl=require"
            ),
            supabase_url="https://project.supabase.co",
            supabase_service_role_key=SecretStr(" "),
        )


def test_application_requires_postgresql_database() -> None:
    with pytest.raises(ValidationError, match="DATABASE_URL must use postgresql"):
        Settings(
            database_url="mysql+asyncmy://localhost/app",
            supabase_url="https://project.supabase.co",
            supabase_service_role_key=SecretStr("test-service-role-key"),
        )


def test_runtime_rejects_environment_placeholders() -> None:
    settings = Settings(
        database_url=(
            "postgresql+asyncpg://postgres:<URL_ENCODED_DB_PASSWORD>@"
            "db.project.supabase.co:5432/postgres?ssl=require"
        ),
        supabase_url="https://project.supabase.co",
        supabase_service_role_key=SecretStr("<SUPABASE_SERVICE_ROLE_KEY>"),
    )
    with pytest.raises(RuntimeError, match="credential placeholders"):
        settings.ensure_credentials_configured()


def test_production_rejects_development_secret() -> None:
    with pytest.raises(ValidationError, match="strong production secret"):
        Settings(
            app_env="production",
            secret_key=SecretStr("development-only-secret"),
            database_url=(
                "postgresql+asyncpg://postgres:test-password@"
                "db.project.supabase.co:5432/postgres?ssl=require"
            ),
            supabase_url="https://project.supabase.co",
            supabase_service_role_key=SecretStr("test-service-role-key"),
            cors_origins=["https://frontend.example"],
        )


def test_production_requires_https_cors_origins() -> None:
    with pytest.raises(ValidationError, match="only HTTPS origins"):
        Settings(
            app_env="production",
            secret_key=SecretStr("a" * 48),
            database_url=(
                "postgresql+asyncpg://postgres:test-password@"
                "db.project.supabase.co:5432/postgres?ssl=require"
            ),
            supabase_url="https://project.supabase.co",
            supabase_service_role_key=SecretStr("test-service-role-key"),
            cors_origins=["http://localhost:3000"],
        )
