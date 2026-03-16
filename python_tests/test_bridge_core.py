import pytest

from sublime_mcp_server.bridge_core import close_unsaved_buffer, list_unsaved_buffers, read_unsaved_buffer


class FakeSyntax:
    def __init__(self, name: str) -> None:
        self.name = name


class FakeView:
    def __init__(
        self,
        buffer_id: int,
        name: str,
        file_name: str | None,
        text: str,
        *,
        is_dirty: bool = True,
        syntax_name: str | None = None,
    ) -> None:
        self._buffer_id = buffer_id
        self._name = name
        self._file_name = file_name
        self._text = text
        self._is_dirty = is_dirty
        self._syntax = FakeSyntax(syntax_name) if syntax_name else None
        self.scratch = False

    def buffer_id(self) -> int:
        return self._buffer_id

    def name(self) -> str:
        return self._name

    def file_name(self) -> str | None:
        return self._file_name

    def is_dirty(self) -> bool:
        return self._is_dirty

    def syntax(self) -> FakeSyntax | None:
        return self._syntax

    def size(self) -> int:
        return len(self._text)

    def substr(self, region: object) -> str:
        return self._text

    def set_scratch(self, value: bool) -> None:
        self.scratch = value


class FakeWindow:
    def __init__(self, window_id: int, views: list[FakeView]) -> None:
        self._window_id = window_id
        self._views = views
        self.focused_view = None
        self.commands = []

    def id(self) -> int:
        return self._window_id

    def views(self) -> list[FakeView]:
        return self._views

    def focus_view(self, view: FakeView) -> None:
        self.focused_view = view

    def run_command(self, name: str) -> None:
        self.commands.append(name)
        if name == "close_file" and self.focused_view in self._views:
            self._views.remove(self.focused_view)


def test_lists_only_unsaved_buffers() -> None:
    windows = [
        FakeWindow(
            1,
            [
                FakeView(101, "Scratch", None, "draft line 1\ndraft line 2", syntax_name="Markdown"),
                FakeView(202, "saved.py", "/tmp/saved.py", "print('x')", syntax_name="Python"),
            ],
        )
    ]

    buffers = list_unsaved_buffers(windows)

    assert buffers == [
        {
            "buffer_id": "101",
            "title": "Scratch",
            "window_id": 1,
            "is_dirty": True,
            "syntax": "Markdown",
            "preview": "draft line 1"
        }
    ]


def test_reads_live_text_for_an_unsaved_buffer() -> None:
    view = FakeView(101, "Scratch", None, "draft line 1\ndraft line 2", syntax_name="Markdown")

    buffer_details = read_unsaved_buffer([FakeWindow(1, [view])], "101")

    assert buffer_details == {
        "buffer_id": "101",
        "title": "Scratch",
        "window_id": 1,
        "is_dirty": True,
        "syntax": "Markdown",
        "text": "draft line 1\ndraft line 2",
    }


def test_raises_for_stale_buffer_ids() -> None:
    try:
        read_unsaved_buffer([FakeWindow(1, [])], "999")
    except KeyError as exc:
        assert str(exc) == "'Buffer 999 not found'"
    else:
        raise AssertionError("Expected KeyError for missing buffer")


def test_force_closes_unsaved_buffer_by_buffer_id() -> None:
    view = FakeView(101, "Scratch", None, "draft")
    window = FakeWindow(1, [view])

    result = close_unsaved_buffer([window], "101")

    assert result == {
        "buffer_id": "101",
        "title": "Scratch",
        "window_id": 1,
        "closed": True,
    }
    assert view.scratch is True
    assert window.focused_view is view
    assert window.commands == ["close_file"]
    assert window.views() == []


def test_close_raises_for_missing_buffers() -> None:
    with pytest.raises(KeyError, match="Buffer 999 not found"):
        close_unsaved_buffer([FakeWindow(1, [])], "999")
