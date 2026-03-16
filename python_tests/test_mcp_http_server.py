import json

import pytest

from sublime_mcp_server.mcp_http_server import McpJsonRpcServer


class FakeService:
    async def list_open_buffers(self):
        return {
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
        }

    async def read_buffer(self, buffer_id):
        if buffer_id == "404":
            raise KeyError("Buffer 404 not found")
        return {
            "buffer": {
                "buffer_id": buffer_id,
                "title": "Scratch 1",
                "window_id": 2,
                "is_dirty": True,
                "syntax": "Markdown",
                "text": "Hello",
            }
        }

    async def close_buffer(self, buffer_id):
        if buffer_id == "404":
            raise KeyError("Buffer 404 not found")
        return {
            "buffer": {
                "buffer_id": buffer_id,
                "title": "Scratch 1",
                "window_id": 2,
                "closed": True,
            }
        }


@pytest.mark.asyncio
async def test_initialize_request_returns_server_capabilities():
    server = McpJsonRpcServer(FakeService())

    response = await server.handle_json_rpc(
        {
            "jsonrpc": "2.0",
            "id": 1,
            "method": "initialize",
            "params": {
                "protocolVersion": "2025-06-18",
                "capabilities": {},
                "clientInfo": {"name": "test", "version": "1.0.0"},
            },
        }
    )

    assert response["result"]["serverInfo"]["name"] == "sublime_mcp_server"
    assert response["result"]["capabilities"]["tools"]["listChanged"] is False


@pytest.mark.asyncio
async def test_tools_list_returns_close_tool_alongside_read_tools():
    server = McpJsonRpcServer(FakeService())

    response = await server.handle_json_rpc(
        {"jsonrpc": "2.0", "id": 2, "method": "tools/list", "params": {}}
    )

    assert [tool["name"] for tool in response["result"]["tools"]] == [
        "list_open_buffers",
        "read_buffer",
        "close_buffer",
    ]


@pytest.mark.asyncio
async def test_tools_call_returns_structured_content_for_list():
    server = McpJsonRpcServer(FakeService())

    response = await server.handle_json_rpc(
        {
            "jsonrpc": "2.0",
            "id": 3,
            "method": "tools/call",
            "params": {"name": "list_open_buffers", "arguments": {}},
        }
    )

    assert response["result"]["structuredContent"]["buffers"][0]["buffer_id"] == "101"


@pytest.mark.asyncio
async def test_tools_call_returns_tool_error_payload():
    server = McpJsonRpcServer(FakeService())

    response = await server.handle_json_rpc(
        {
            "jsonrpc": "2.0",
            "id": 4,
            "method": "tools/call",
            "params": {"name": "read_buffer", "arguments": {"buffer_id": "404"}},
        }
    )

    assert response["result"]["isError"] is True
    assert "Buffer 404 not found" in response["result"]["content"][0]["text"]


@pytest.mark.asyncio
async def test_tools_call_returns_structured_content_for_close():
    server = McpJsonRpcServer(FakeService())

    response = await server.handle_json_rpc(
        {
            "jsonrpc": "2.0",
            "id": 5,
            "method": "tools/call",
            "params": {"name": "close_buffer", "arguments": {"buffer_id": "101"}},
        }
    )

    assert response["result"]["structuredContent"]["buffer"]["closed"] is True


@pytest.mark.asyncio
async def test_initialized_notification_returns_no_body():
    server = McpJsonRpcServer(FakeService())

    response = await server.handle_json_rpc(
        {"jsonrpc": "2.0", "method": "notifications/initialized"}
    )

    assert response is None
