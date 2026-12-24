from typing import Protocol
from urllib.parse import quote

import httpx

from .core.config import Settings, get_settings


class StorageError(RuntimeError):
    pass


class StorageObjectNotFound(StorageError):
    pass


class DocumentStorage(Protocol):
    async def upload(self, key: str, content: bytes) -> None: ...

    async def download(self, key: str) -> bytes: ...

    async def delete(self, key: str) -> None: ...


class SupabaseDocumentStorage:
    def __init__(self, settings: Settings) -> None:
        self.base_url = settings.supabase_url.rstrip("/")
        self.bucket = settings.supabase_storage_bucket
        self.api_key = settings.supabase_service_role_key.get_secret_value()
        self.timeout = settings.supabase_storage_timeout_seconds

    def _object_url(self, key: str) -> str:
        bucket = quote(self.bucket, safe="")
        object_key = quote(key, safe="/")
        return f"{self.base_url}/storage/v1/object/{bucket}/{object_key}"

    async def _request(
        self,
        method: str,
        key: str,
        content: bytes | None = None,
    ) -> httpx.Response:
        headers = {
            "apikey": self.api_key,
            "Authorization": f"Bearer {self.api_key}",
        }
        if method == "POST":
            headers["Content-Type"] = "application/pdf"
            headers["x-upsert"] = "false"

        try:
            async with httpx.AsyncClient(timeout=self.timeout) as client:
                response = await client.request(
                    method,
                    self._object_url(key),
                    headers=headers,
                    content=content,
                )
                if (
                    method == "GET"
                    and response.status_code == httpx.codes.NOT_FOUND
                ):
                    raise StorageObjectNotFound("Stored document was not found")
                response.raise_for_status()
                return response
        except StorageObjectNotFound:
            raise
        except httpx.HTTPStatusError as exc:
            raise StorageError(
                f"Supabase Storage returned HTTP {exc.response.status_code}"
            ) from exc
        except httpx.HTTPError as exc:
            raise StorageError("Could not communicate with Supabase Storage") from exc

    async def upload(self, key: str, content: bytes) -> None:
        await self._request("POST", key, content=content)

    async def download(self, key: str) -> bytes:
        response = await self._request("GET", key)
        return response.content

    async def delete(self, key: str) -> None:
        await self._request("DELETE", key)


def get_document_storage(settings: Settings | None = None) -> DocumentStorage:
    return SupabaseDocumentStorage(settings or get_settings())
