from __future__ import annotations

import json
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Any, Callable, Dict, Iterable, Optional, Type
from urllib.parse import unquote

from .bridge_core import close_unsaved_buffer, list_unsaved_buffers, read_unsaved_buffer


class SublimeBridgeServer:
    def __init__(
        self,
        windows_provider: Callable[[], Iterable[Any]],
        *,
        host: str = "127.0.0.1",
        port: int = 6123,
    ) -> None:
        self._windows_provider = windows_provider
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
        windows_provider = self._windows_provider

        class Handler(BaseHTTPRequestHandler):
            def do_GET(self) -> None:  # noqa: N802
                if self.path == "/buffers":
                    self._send_json(200, {"buffers": list_unsaved_buffers(windows_provider())})
                    return

                if self.path.startswith("/buffers/"):
                    buffer_id = unquote(self.path.split("/", 2)[2])
                    try:
                        payload = read_unsaved_buffer(windows_provider(), buffer_id)
                    except KeyError as exc:
                        self._send_json(
                            404,
                            {
                                "error": {
                                    "code": "buffer_not_found",
                                    "message": str(exc).strip("'"),
                                }
                            },
                        )
                        return

                    self._send_json(200, {"buffer": payload})
                    return

                self._send_json(404, {"error": {"code": "not_found", "message": "Unknown endpoint"}})

            def do_DELETE(self) -> None:  # noqa: N802
                if self.path.startswith("/buffers/"):
                    buffer_id = unquote(self.path.split("/", 2)[2])
                    try:
                        payload = close_unsaved_buffer(windows_provider(), buffer_id)
                    except KeyError as exc:
                        self._send_json(
                            404,
                            {
                                "error": {
                                    "code": "buffer_not_found",
                                    "message": str(exc).strip("'"),
                                }
                            },
                        )
                        return

                    self._send_json(200, {"buffer": payload})
                    return

                self._send_json(404, {"error": {"code": "not_found", "message": "Unknown endpoint"}})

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
