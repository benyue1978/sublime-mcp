from __future__ import annotations

from __future__ import annotations

from pathlib import Path
from typing import Optional

import sublime
import sublime_plugin

try:
    from .sublime_mcp_plugin.bridge_server import SublimeBridgeServer
except ImportError:
    from sublime_mcp_plugin.bridge_server import SublimeBridgeServer


_bridge_server = None  # type: Optional[SublimeBridgeServer]
_log_path = Path("/tmp/sublime_unsaved_buffers_mcp.log")


def _log(message: str) -> None:
    _log_path.parent.mkdir(parents=True, exist_ok=True)
    with _log_path.open("a", encoding="utf-8") as handle:
        handle.write(f"{message}\n")


_log("module_imported")


def plugin_loaded() -> None:
    global _bridge_server
    _log("plugin_loaded")
    if _bridge_server is None:
        try:
            _bridge_server = SublimeBridgeServer(sublime.windows)
            _bridge_server.start()
            _log("bridge_started")
        except Exception as error:
            _log(f"bridge_start_failed:{error}")
            raise


def plugin_unloaded() -> None:
    global _bridge_server
    _log("plugin_unloaded")
    if _bridge_server is not None:
        _bridge_server.stop()
        _bridge_server = None


class SublimeUnsavedBuffersMcpStatusCommand(sublime_plugin.WindowCommand):
    def run(self) -> None:
        host = "127.0.0.1"
        port = 6123
        _log("status_command_invoked")
        sublime.status_message(f"Sublime MCP bridge listening on {host}:{port}")
