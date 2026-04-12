from __future__ import annotations

from pathlib import Path
from typing import Optional

import sublime
import sublime_plugin

try:
    from .sublime_mcp_server.bridge_server import SublimeBridgeServer
    from .sublime_mcp_server.config import SETTINGS_FILE, resolve_server_config
    from .sublime_mcp_server.mcp_http_server import McpJsonRpcServer, SublimeMcpHttpServer
    from .sublime_mcp_server.mcp_service import InProcessSublimeBridgeClient, SublimeMcpService
except ImportError:
    from sublime_mcp_server.bridge_server import SublimeBridgeServer
    from sublime_mcp_server.config import SETTINGS_FILE, resolve_server_config
    from sublime_mcp_server.mcp_http_server import McpJsonRpcServer, SublimeMcpHttpServer
    from sublime_mcp_server.mcp_service import InProcessSublimeBridgeClient, SublimeMcpService


_bridge_server = None  # type: Optional[SublimeBridgeServer]
_mcp_http_server = None  # type: Optional[SublimeMcpHttpServer]
_log_path = Path("/tmp/sublime_mcp_server.log")


def _log(message: str) -> None:
    _log_path.parent.mkdir(parents=True, exist_ok=True)
    with _log_path.open("a", encoding="utf-8") as handle:
        handle.write(f"{message}\n")


_log("module_imported")


def plugin_loaded() -> None:
    global _bridge_server, _mcp_http_server
    _log("plugin_loaded")
    config = resolve_server_config(sublime.load_settings(SETTINGS_FILE))
    if _bridge_server is None:
        try:
            _bridge_server = SublimeBridgeServer(
                sublime.windows,
                host=config.bridge_host,
                port=config.bridge_port,
            )
            _bridge_server.start()
            _log(f"bridge_started:{config.bridge_host}:{config.bridge_port}")
        except Exception as error:
            _log(f"bridge_start_failed:{error}")
            raise
    if _mcp_http_server is None:
        try:
            service = SublimeMcpService(InProcessSublimeBridgeClient(sublime.windows))
            _mcp_http_server = SublimeMcpHttpServer(
                McpJsonRpcServer(service),
                host=config.mcp_host,
                port=config.mcp_port,
            )
            _mcp_http_server.start()
            _log(f"mcp_http_started:{config.mcp_host}:{config.mcp_port}")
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


class SublimeMcpServerStatusCommand(sublime_plugin.WindowCommand):
    def run(self) -> None:
        config = resolve_server_config(sublime.load_settings(SETTINGS_FILE))
        _log("status_command_invoked")
        sublime.status_message(
            "Sublime MCP server: bridge on {bridge_host}:{bridge_port}, MCP on {mcp_host}:{mcp_port}/mcp".format(
                bridge_host=config.bridge_host,
                bridge_port=config.bridge_port,
                mcp_host=config.mcp_host,
                mcp_port=config.mcp_port,
            )
        )
