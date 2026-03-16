from __future__ import annotations

from pathlib import Path
from typing import Optional

import sublime
import sublime_plugin

try:
    from .sublime_mcp_plugin.bridge_server import SublimeBridgeServer
    from .sublime_mcp_plugin.mcp_http_server import McpJsonRpcServer, SublimeMcpHttpServer
    from .sublime_mcp_plugin.mcp_service import InProcessSublimeBridgeClient, SublimeMcpService
except ImportError:
    from sublime_mcp_plugin.bridge_server import SublimeBridgeServer
    from sublime_mcp_plugin.mcp_http_server import McpJsonRpcServer, SublimeMcpHttpServer
    from sublime_mcp_plugin.mcp_service import InProcessSublimeBridgeClient, SublimeMcpService


_bridge_server = None  # type: Optional[SublimeBridgeServer]
_mcp_http_server = None  # type: Optional[SublimeMcpHttpServer]
_log_path = Path("/tmp/sublime_unsaved_buffers_mcp.log")


def _log(message: str) -> None:
    _log_path.parent.mkdir(parents=True, exist_ok=True)
    with _log_path.open("a", encoding="utf-8") as handle:
        handle.write(f"{message}\n")


_log("module_imported")


def plugin_loaded() -> None:
    global _bridge_server, _mcp_http_server
    _log("plugin_loaded")
    if _bridge_server is None:
        try:
            _bridge_server = SublimeBridgeServer(sublime.windows)
            _bridge_server.start()
            _log("bridge_started")
        except Exception as error:
            _log(f"bridge_start_failed:{error}")
            raise
    if _mcp_http_server is None:
        try:
            service = SublimeMcpService(InProcessSublimeBridgeClient(sublime.windows))
            _mcp_http_server = SublimeMcpHttpServer(
                McpJsonRpcServer(service),
            )
            _mcp_http_server.start()
            _log("mcp_http_started")
        except Exception as error:
            _log(f"mcp_http_start_failed:{error}")
            raise


def plugin_unloaded() -> None:
    global _bridge_server, _mcp_http_server
    _log("plugin_unloaded")
    if _mcp_http_server is not None:
        _mcp_http_server.stop()
        _mcp_http_server = None
    if _bridge_server is not None:
        _bridge_server.stop()
        _bridge_server = None


class SublimeUnsavedBuffersMcpStatusCommand(sublime_plugin.WindowCommand):
    def run(self) -> None:
        host = "127.0.0.1"
        bridge_port = 6123
        mcp_port = 6124
        _log("status_command_invoked")
        sublime.status_message(
            "Sublime bridge on {host}:{bridge_port}, MCP on {host}:{mcp_port}/mcp".format(
                host=host,
                bridge_port=bridge_port,
                mcp_port=mcp_port,
            )
        )
