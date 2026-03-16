from __future__ import annotations

from typing import Any, Dict, Iterable, List, Optional


def list_unsaved_buffers(windows: Iterable[Any]) -> List[Dict[str, Any]]:
    buffers = []  # type: List[Dict[str, Any]]
    for window in windows:
        for view in window.views():
            if view.file_name():
                continue

            buffers.append(
                {
                    "buffer_id": str(view.buffer_id()),
                    "title": _view_title(view),
                    "window_id": window.id(),
                    "is_dirty": bool(view.is_dirty()),
                    "syntax": _syntax_name(view),
                    "preview": _preview(view),
                }
            )

    return buffers


def read_unsaved_buffer(windows: Iterable[Any], buffer_id: str) -> Dict[str, Any]:
    for window in windows:
        for view in window.views():
            if view.file_name():
                continue
            if str(view.buffer_id()) != str(buffer_id):
                continue

            return {
                "buffer_id": str(view.buffer_id()),
                "title": _view_title(view),
                "window_id": window.id(),
                "is_dirty": bool(view.is_dirty()),
                "syntax": _syntax_name(view),
                "text": view.substr(_full_region(view)),
            }

    raise KeyError(f"Buffer {buffer_id} not found")


def close_unsaved_buffer(windows: Iterable[Any], buffer_id: str) -> Dict[str, Any]:
    for window in windows:
        for view in window.views():
            if view.file_name():
                continue
            if str(view.buffer_id()) != str(buffer_id):
                continue

            # Mark as scratch before closing so dirty, unsaved tabs are discarded.
            view.set_scratch(True)
            window.focus_view(view)
            window.run_command("close_file")
            return {
                "buffer_id": str(view.buffer_id()),
                "title": _view_title(view),
                "window_id": window.id(),
                "closed": True,
            }

    raise KeyError(f"Buffer {buffer_id} not found")


def _view_title(view: Any) -> str:
    return view.name() or f"Buffer {view.buffer_id()}"


def _syntax_name(view: Any) -> Optional[str]:
    syntax = view.syntax()
    return getattr(syntax, "name", None)


def _preview(view: Any) -> str:
    text = view.substr(_full_region(view))
    first_line = text.splitlines()[0] if text.splitlines() else ""
    return first_line[:200]


def _full_region(view: Any) -> Any:
    try:
        import sublime

        return sublime.Region(0, view.size())
    except Exception:
        return object()
