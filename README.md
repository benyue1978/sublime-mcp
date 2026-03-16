# Sublime Unsaved Buffers MCP

Read-only MCP integration for exposing unsaved Sublime Text buffers to local AI tools.

## Requirements

- Sublime Text 4
- Python 3.11+ only if you want to run the repo tests locally

## What It Does

- Lists open unsaved Sublime buffers with lightweight metadata
- Reads the current live text for one unsaved buffer
- Runs a local Sublime bridge on `http://127.0.0.1:6123`
- Runs a local MCP HTTP endpoint on `http://127.0.0.1:6124/mcp`
- Keeps everything inside the Sublime plugin runtime
- Leaves editing and saving out of scope for the MVP

## Runtime Model

There is no Node.js process and no external Python MCP server process.

The Sublime package starts two listeners from Sublime's embedded Python runtime:

- `127.0.0.1:6123` for the internal bridge/debug endpoint
- `127.0.0.1:6124/mcp` for the MCP endpoint

## Project Layout

- `sublime_mcp_plugin/`: bridge logic and in-process MCP HTTP server
- `sublime_unsaved_buffers_mcp_plugin.py`: Sublime Text plugin entrypoint
- `python_tests/`: Python tests

## Install The Plugin

Create a Sublime package directory named `SublimeUnsavedBuffersMcp` under your local `Packages` folder.

On macOS:

```bash
mkdir -p "$HOME/Library/Application Support/Sublime Text/Packages/SublimeUnsavedBuffersMcp"
rsync -a --delete sublime_mcp_plugin "$HOME/Library/Application Support/Sublime Text/Packages/SublimeUnsavedBuffersMcp/"
cp sublime_unsaved_buffers_mcp_plugin.py "$HOME/Library/Application Support/Sublime Text/Packages/SublimeUnsavedBuffersMcp/"
printf '3.8\n' > "$HOME/Library/Application Support/Sublime Text/Packages/SublimeUnsavedBuffersMcp/.python-version"
python3 - <<'PY'
from pathlib import Path
p = Path.home() / "Library/Application Support/Sublime Text/Packages/SublimeUnsavedBuffersMcp/sublime_unsaved_buffers_mcp.py"
if p.exists():
    p.unlink()
PY
```

The installed package should look like this:

```text
SublimeUnsavedBuffersMcp/
  .python-version
  sublime_unsaved_buffers_mcp_plugin.py
  sublime_mcp_plugin/
    __init__.py
    bridge_core.py
    bridge_server.py
    mcp_http_server.py
    mcp_service.py
```

The `.python-version` file is required so Sublime loads the package with Python 3.8 instead of the legacy 3.3 runtime.

## Start And Verify

After copying the files:

1. Restart Sublime Text.
2. Open one or more unsaved tabs in Sublime.
3. Verify the bridge responds:

```bash
curl http://127.0.0.1:6123/buffers
```

4. Verify the MCP endpoint responds:

```bash
curl -X POST http://127.0.0.1:6124/mcp \
  -H 'Content-Type: application/json' \
  -d '{"jsonrpc":"2.0","id":1,"method":"tools/list","params":{}}'
```

## Configure An MCP Client

Point your MCP client at the local HTTP endpoint.

Example shape:

```json
{
  "mcpServers": {
    "sublime": {
      "transport": "streamable-http",
      "url": "http://127.0.0.1:6124/mcp"
    }
  }
}
```

If your MCP client expects a different HTTP config shape, use the same endpoint URL in that client's native format.

After configuring the client:

1. Make sure Sublime Text is open.
2. Make sure `curl http://127.0.0.1:6123/buffers` works.
3. Make sure `POST http://127.0.0.1:6124/mcp` returns a JSON-RPC response.
4. Start or reload the MCP client.
5. Confirm the tools `list_open_buffers` and `read_buffer` are available.

## End-To-End Check

Once Sublime is open and the package is installed:

1. Create a new unsaved tab in Sublime and type some text.
2. Verify the bridge sees it:

```bash
curl http://127.0.0.1:6123/buffers
```

3. Call `list_open_buffers` from the MCP client.
4. Pick a `buffer_id` from the result.
5. Call `read_buffer` with that `buffer_id`.
6. Confirm the returned `text` matches the live unsaved tab contents.

## MCP Tools

### `list_open_buffers`

Returns unsaved open Sublime buffers:

```json
{
  "buffers": [
    {
      "buffer_id": "101",
      "title": "Scratch",
      "window_id": 1,
      "is_dirty": true,
      "syntax": "Markdown",
      "preview": "draft line 1"
    }
  ]
}
```

### `read_buffer`

Input:

```json
{
  "buffer_id": "101"
}
```

Output:

```json
{
  "buffer": {
    "buffer_id": "101",
    "title": "Scratch",
    "window_id": 1,
    "is_dirty": true,
    "syntax": "Markdown",
    "text": "draft line 1\ndraft line 2"
  }
}
```

## Test

```bash
python3 -m pip install -e . pytest
pytest
python3 -m py_compile sublime_unsaved_buffers_mcp_plugin.py sublime_mcp_plugin/*.py
```
