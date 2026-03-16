from __future__ import annotations

import asyncio
import json
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Any, Callable, Dict, Optional, Type

from . import MCP_SERVER_NAME, PACKAGE_DESCRIPTION, PACKAGE_VERSION


class McpJsonRpcServer:
    def __init__(self, service: Any) -> None:
        self._service = service

    async def handle_json_rpc(self, request: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        method = request.get("method")
        request_id = request.get("id")

        if method == "notifications/initialized":
            return None

        if method == "initialize":
            protocol_version = request.get("params", {}).get("protocolVersion", "2025-06-18")
            return self._result(
                request_id,
                {
                    "protocolVersion": protocol_version,
                    "capabilities": {
                        "tools": {
                            "listChanged": False,
                        }
                    },
                    "serverInfo": {
                        "name": MCP_SERVER_NAME,
                        "version": PACKAGE_VERSION,
                    },
                    "instructions": PACKAGE_DESCRIPTION,
                },
            )

        if method == "ping":
            return self._result(request_id, {})

        if method == "tools/list":
            return self._result(request_id, {"tools": self._tool_definitions()})

        if method == "tools/call":
            params = request.get("params", {})
            tool_name = params.get("name")
            arguments = params.get("arguments", {})
            return self._result(request_id, await self._call_tool(tool_name, arguments))

        return self._error(request_id, -32601, "Method not found")

    async def _call_tool(self, tool_name: str, arguments: Dict[str, Any]) -> Dict[str, Any]:
        try:
            if tool_name == "list_open_buffers":
                payload = await self._service.list_open_buffers()
                return {
                    "content": [{"type": "text", "text": json.dumps(payload, ensure_ascii=False, indent=2)}],
                    "structuredContent": payload,
                }

            if tool_name == "read_buffer":
                buffer_id = arguments.get("buffer_id")
                if not buffer_id:
                    raise ValueError("buffer_id is required")
                payload = await self._service.read_buffer(str(buffer_id))
                return {
                    "content": [{"type": "text", "text": json.dumps(payload, ensure_ascii=False, indent=2)}],
                    "structuredContent": payload,
                }

            if tool_name == "close_buffer":
                buffer_id = arguments.get("buffer_id")
                if not buffer_id:
                    raise ValueError("buffer_id is required")
                payload = await self._service.close_buffer(str(buffer_id))
                return {
                    "content": [{"type": "text", "text": json.dumps(payload, ensure_ascii=False, indent=2)}],
                    "structuredContent": payload,
                }

            return {
                "isError": True,
                "content": [{"type": "text", "text": "Unknown tool: {name}".format(name=tool_name)}],
            }
        except Exception as error:
            return {
                "isError": True,
                "content": [{"type": "text", "text": str(error)}],
            }

    def _tool_definitions(self) -> list[Dict[str, Any]]:
        return [
            {
                "name": "list_open_buffers",
                "title": "List Open Unsaved Sublime Buffers",
                "description": "List unsaved open Sublime Text buffers that are available for read-only access.",
                "inputSchema": {
                    "type": "object",
                    "properties": {},
                    "additionalProperties": False,
                },
                "annotations": {
                    "readOnlyHint": True,
                    "destructiveHint": False,
                    "idempotentHint": True,
                    "openWorldHint": False,
                },
            },
            {
                "name": "read_buffer",
                "title": "Read Sublime Buffer",
                "description": "Read the current live text and metadata for one unsaved Sublime Text buffer.",
                "inputSchema": {
                    "type": "object",
                    "properties": {
                        "buffer_id": {
                            "type": "string",
                            "description": "Session-scoped buffer identifier returned by list_open_buffers.",
                        }
                    },
                    "required": ["buffer_id"],
                    "additionalProperties": False,
                },
                "annotations": {
                    "readOnlyHint": True,
                    "destructiveHint": False,
                    "idempotentHint": True,
                    "openWorldHint": False,
                },
            },
            {
                "name": "close_buffer",
                "title": "Close Sublime Buffer",
                "description": "Force-close one unsaved Sublime Text buffer and discard its current contents.",
                "inputSchema": {
                    "type": "object",
                    "properties": {
                        "buffer_id": {
                            "type": "string",
                            "description": "Session-scoped buffer identifier returned by list_open_buffers.",
                        }
                    },
                    "required": ["buffer_id"],
                    "additionalProperties": False,
                },
                "annotations": {
                    "readOnlyHint": False,
                    "destructiveHint": True,
                    "idempotentHint": False,
                    "openWorldHint": False,
                },
            },
        ]

    def _result(self, request_id: Any, result: Dict[str, Any]) -> Dict[str, Any]:
        return {"jsonrpc": "2.0", "id": request_id, "result": result}

    def _error(self, request_id: Any, code: int, message: str) -> Dict[str, Any]:
        return {"jsonrpc": "2.0", "id": request_id, "error": {"code": code, "message": message}}


class SublimeMcpHttpServer:
    def __init__(
        self,
        rpc_server: McpJsonRpcServer,
        *,
        host: str = "127.0.0.1",
        port: int = 6124,
    ) -> None:
        self._rpc_server = rpc_server
        self._host = host
        self._port = port
        self._httpd = None  # type: Optional[ThreadingHTTPServer]
        self._thread = None  # type: Optional[threading.Thread]

    def start(self) -> None:
        if self._httpd is not None:
            return
        handler = self._build_handler()
        self._httpd = ThreadingHTTPServer((self._host, self._port), handler)
        self._thread = threading.Thread(target=self._httpd.serve_forever, daemon=True)
        self._thread.start()

    def stop(self) -> None:
        if self._httpd is None:
            return
        self._httpd.shutdown()
        self._httpd.server_close()
        self._httpd = None
        self._thread = None

    def _build_handler(self) -> Type[BaseHTTPRequestHandler]:
        rpc_server = self._rpc_server

        class Handler(BaseHTTPRequestHandler):
            def do_GET(self) -> None:  # noqa: N802
                if self.path != "/mcp":
                    self._send_json(404, {"error": "Unknown endpoint"})
                    return
                self._send_json(
                    405,
                    {
                        "jsonrpc": "2.0",
                        "id": "server-error",
                        "error": {
                            "code": -32600,
                            "message": "Use POST /mcp for MCP requests.",
                        },
                    },
                )

            def do_POST(self) -> None:  # noqa: N802
                if self.path != "/mcp":
                    self._send_json(404, {"error": "Unknown endpoint"})
                    return

                try:
                    length = int(self.headers.get("Content-Length", "0"))
                    body = self.rfile.read(length)
                    request = json.loads(body.decode("utf-8"))
                except Exception:
                    self._send_json(
                        400,
                        {
                            "jsonrpc": "2.0",
                            "id": None,
                            "error": {"code": -32700, "message": "Parse error"},
                        },
                    )
                    return

                response = asyncio.run(rpc_server.handle_json_rpc(request))
                if response is None:
                    self.send_response(202)
                    self.end_headers()
                    return
                self._send_json(200, response)

            def log_message(self, format: str, *args: Any) -> None:
                return

            def _send_json(self, status: int, payload: Dict[str, Any]) -> None:
                body = json.dumps(payload).encode("utf-8")
                self.send_response(status)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)

        return Handler
