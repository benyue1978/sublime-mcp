from __future__ import annotations

from typing import Any, Callable, Dict, Optional
from urllib.parse import quote

from .bridge_core import close_unsaved_buffer, list_unsaved_buffers, read_unsaved_buffer

class BridgeUnavailableError(RuntimeError):
    """Raised when the local Sublime bridge cannot be reached."""


class BridgeBufferNotFoundError(KeyError):
    """Raised when a listed Sublime buffer no longer exists."""


class SublimeBridgeHttpClient:
    def __init__(
        self,
        base_url: str,
        *,
        http_client_factory: Optional[Callable[[], Any]] = None,
    ) -> None:
        self._base_url = base_url.rstrip("/")
        self._http_client_factory = http_client_factory or httpx.AsyncClient

    async def list_buffers(self) -> list[dict[str, Any]]:
        payload = await self._request("/buffers")
        return payload["buffers"]

    async def read_buffer(self, buffer_id: str) -> dict[str, Any]:
        payload = await self._request("/buffers/{buffer_id}".format(buffer_id=quote(str(buffer_id), safe="")))
        return payload["buffer"]

    async def close_buffer(self, buffer_id: str) -> dict[str, Any]:
        payload = await self._request(
            "/buffers/{buffer_id}".format(buffer_id=quote(str(buffer_id), safe="")),
            method="DELETE",
        )
        return payload["buffer"]

    async def _request(self, path: str, *, method: str = "GET") -> dict[str, Any]:
        try:
            async with self._client_factory() as client:
                if method == "DELETE":
                    response = await client.delete(f"{self._base_url}{path}")
                else:
                    response = await client.get(f"{self._base_url}{path}")
        except Exception as error:  # pragma: no cover - exercised via tests with fake client
            raise BridgeUnavailableError(f"Sublime bridge unavailable: {error}") from error

        payload = response.json()
        if response.status_code == 404 and payload.get("error", {}).get("code") == "buffer_not_found":
            raise BridgeBufferNotFoundError(payload["error"]["message"])
        if response.status_code >= 400:
            message = payload.get("error", {}).get(
                "message",
                "Sublime bridge request failed with status {status}".format(status=response.status_code),
            )
            raise BridgeUnavailableError(message)
        return payload

    def _client_factory(self) -> Any:
        if self._http_client_factory is not None:
            return self._http_client_factory()

        import httpx

        return httpx.AsyncClient()


class SublimeMcpService:
    def __init__(self, bridge_client: Any) -> None:
        self._bridge_client = bridge_client

    async def list_open_buffers(self) -> dict[str, Any]:
        buffers = await self._bridge_client.list_buffers()
        return {"buffers": buffers}

    async def read_buffer(self, buffer_id: str) -> dict[str, Any]:
        buffer_payload = await self._bridge_client.read_buffer(buffer_id)
        return {"buffer": buffer_payload}

    async def close_buffer(self, buffer_id: str) -> dict[str, Any]:
        buffer_payload = await self._bridge_client.close_buffer(buffer_id)
        return {"buffer": buffer_payload}


class InProcessSublimeBridgeClient:
    def __init__(self, windows_provider: Callable[[], Any]) -> None:
        self._windows_provider = windows_provider

    async def list_buffers(self) -> list[dict[str, Any]]:
        return list_unsaved_buffers(self._windows_provider())

    async def read_buffer(self, buffer_id: str) -> dict[str, Any]:
        return read_unsaved_buffer(self._windows_provider(), buffer_id)

    async def close_buffer(self, buffer_id: str) -> dict[str, Any]:
        return close_unsaved_buffer(self._windows_provider(), buffer_id)
