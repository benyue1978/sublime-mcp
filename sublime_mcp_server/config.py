from __future__ import annotations

from dataclasses import dataclass
from typing import Any


SETTINGS_FILE = "MCPServer.sublime-settings"


@dataclass(frozen=True)
class ServerConfig:
    bridge_host: str
    bridge_port: int
    mcp_host: str
    mcp_port: int


DEFAULT_CONFIG = ServerConfig(
    bridge_host="127.0.0.1",
    bridge_port=6123,
    mcp_host="127.0.0.1",
    mcp_port=6124,
)


def resolve_server_config(settings: Any) -> ServerConfig:
    bridge_host = _coerce_host(settings.get("bridge_host", DEFAULT_CONFIG.bridge_host), DEFAULT_CONFIG.bridge_host)
    bridge_port = _coerce_port(settings.get("bridge_port", DEFAULT_CONFIG.bridge_port), DEFAULT_CONFIG.bridge_port)
    mcp_host = _coerce_host(settings.get("mcp_host", DEFAULT_CONFIG.mcp_host), DEFAULT_CONFIG.mcp_host)
    mcp_port = _coerce_port(settings.get("mcp_port", DEFAULT_CONFIG.mcp_port), DEFAULT_CONFIG.mcp_port)

    if bridge_host == mcp_host and bridge_port == mcp_port:
        raise ValueError("bridge_port and mcp_port must differ when using the same host")

    return ServerConfig(
        bridge_host=bridge_host,
        bridge_port=bridge_port,
        mcp_host=mcp_host,
        mcp_port=mcp_port,
    )


def _coerce_host(value: Any, default: str) -> str:
    if isinstance(value, str):
        stripped = value.strip()
        if stripped:
            return stripped
    return default


def _coerce_port(value: Any, default: int) -> int:
    try:
        port = int(value)
    except (TypeError, ValueError):
        return default

    if 1 <= port <= 65535:
        return port
    return default
