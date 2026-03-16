import asyncio

import pytest

from sublime_mcp_server.mcp_service import (
    BridgeBufferNotFoundError,
    BridgeUnavailableError,
    SublimeBridgeHttpClient,
    SublimeMcpService,
)


class FakeResponse:
    def __init__(self, status_code, payload):
        self.status_code = status_code
        self._payload = payload

    def json(self):
        return self._payload


class FakeAsyncClient:
    def __init__(self, responses=None, error=None):
        self.responses = responses or {}
        self.error = error
        self.calls = []

    async def __aenter__(self):
        return self

    async def __aexit__(self, exc_type, exc, tb):
        return False

    async def get(self, url):
        self.calls.append(url)
        if self.error is not None:
            raise self.error
        return self.responses[url]

    async def delete(self, url):
        self.calls.append(("DELETE", url))
        if self.error is not None:
            raise self.error
        return self.responses[url]


@pytest.mark.asyncio
async def test_bridge_client_lists_buffers():
    fake_client = FakeAsyncClient(
        responses={
            "http://127.0.0.1:6123/buffers": FakeResponse(
                200,
                {
                    "buffers": [
                        {
                            "buffer_id": "101",
                            "title": "Scratch 1",
                            "window_id": 2,
                            "is_dirty": True,
                            "syntax": "Markdown",
                            "preview": "First line",
                        }
                    ]
                },
            )
        }
    )

    client = SublimeBridgeHttpClient(
        "http://127.0.0.1:6123",
        http_client_factory=lambda: fake_client,
    )

    result = await client.list_buffers()

    assert result == [
        {
            "buffer_id": "101",
            "title": "Scratch 1",
            "window_id": 2,
            "is_dirty": True,
            "syntax": "Markdown",
            "preview": "First line",
        }
    ]


@pytest.mark.asyncio
async def test_bridge_client_reads_single_buffer():
    fake_client = FakeAsyncClient(
        responses={
            "http://127.0.0.1:6123/buffers/101": FakeResponse(
                200,
                {
                    "buffer": {
                        "buffer_id": "101",
                        "title": "Scratch 1",
                        "window_id": 2,
                        "is_dirty": True,
                        "syntax": "Markdown",
                        "text": "Hello",
                    }
                },
            )
        }
    )

    client = SublimeBridgeHttpClient(
        "http://127.0.0.1:6123",
        http_client_factory=lambda: fake_client,
    )

    result = await client.read_buffer("101")

    assert result["text"] == "Hello"


@pytest.mark.asyncio
async def test_bridge_client_maps_missing_buffers_to_specific_error():
    fake_client = FakeAsyncClient(
        responses={
            "http://127.0.0.1:6123/buffers/404": FakeResponse(
                404,
                {"error": {"code": "buffer_not_found", "message": "Buffer 404 not found"}},
            )
        }
    )

    client = SublimeBridgeHttpClient(
        "http://127.0.0.1:6123",
        http_client_factory=lambda: fake_client,
    )

    with pytest.raises(BridgeBufferNotFoundError):
        await client.read_buffer("404")


@pytest.mark.asyncio
async def test_bridge_client_maps_transport_failures_to_bridge_unavailable():
    fake_client = FakeAsyncClient(error=RuntimeError("connection refused"))
    client = SublimeBridgeHttpClient(
        "http://127.0.0.1:6123",
        http_client_factory=lambda: fake_client,
    )

    with pytest.raises(BridgeUnavailableError):
        await client.list_buffers()


@pytest.mark.asyncio
async def test_bridge_client_closes_single_buffer():
    fake_client = FakeAsyncClient(
        responses={
            "http://127.0.0.1:6123/buffers/101": FakeResponse(
                200,
                {
                    "buffer": {
                        "buffer_id": "101",
                        "title": "Scratch 1",
                        "window_id": 2,
                        "closed": True,
                    }
                },
            )
        }
    )

    client = SublimeBridgeHttpClient(
        "http://127.0.0.1:6123",
        http_client_factory=lambda: fake_client,
    )

    result = await client.close_buffer("101")

    assert result["closed"] is True
    assert fake_client.calls == [("DELETE", "http://127.0.0.1:6123/buffers/101")]


@pytest.mark.asyncio
async def test_mcp_service_formats_list_result():
    class FakeBridge:
        async def list_buffers(self):
            return [
                {
                    "buffer_id": "101",
                    "title": "Scratch 1",
                    "window_id": 2,
                    "is_dirty": True,
                    "syntax": "Markdown",
                    "preview": "First line",
                }
            ]

        async def read_buffer(self, buffer_id):
            raise AssertionError(f"Unexpected call: {buffer_id}")

    service = SublimeMcpService(FakeBridge())

    result = await service.list_open_buffers()

    assert result["buffers"][0]["buffer_id"] == "101"


@pytest.mark.asyncio
async def test_mcp_service_formats_read_result():
    class FakeBridge:
        async def list_buffers(self):
            raise AssertionError("Unexpected call")

        async def read_buffer(self, buffer_id):
            assert buffer_id == "101"
            return {
                "buffer_id": "101",
                "title": "Scratch 1",
                "window_id": 2,
                "is_dirty": True,
                "syntax": "Markdown",
                "text": "Hello",
            }

    service = SublimeMcpService(FakeBridge())

    result = await service.read_buffer("101")

    assert result["buffer"]["text"] == "Hello"


@pytest.mark.asyncio
async def test_mcp_service_formats_close_result():
    class FakeBridge:
        async def list_buffers(self):
            raise AssertionError("Unexpected call")

        async def read_buffer(self, buffer_id):
            raise AssertionError(f"Unexpected call: {buffer_id}")

        async def close_buffer(self, buffer_id):
            assert buffer_id == "101"
            return {
                "buffer_id": "101",
                "title": "Scratch 1",
                "window_id": 2,
                "closed": True,
            }

    service = SublimeMcpService(FakeBridge())

    result = await service.close_buffer("101")

    assert result["buffer"]["closed"] is True
