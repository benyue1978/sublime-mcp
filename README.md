# Sublime Unsaved Buffers MCP

Read-only MCP server and Sublime Text plugin for exposing unsaved Sublime buffers to local AI tools.

## Requirements

- Node.js 20+
- Python 3.8+ for local test tooling
- Sublime Text 4

## What It Does

- Lists open unsaved Sublime buffers with lightweight metadata
- Reads the current live text for one unsaved buffer
- Keeps the editor bridge local-only on `127.0.0.1`
- Leaves editing and saving out of scope for the MVP

## Project Layout

- `src/`: TypeScript MCP server
- `sublime_mcp_plugin/`: pure Python bridge logic and local HTTP bridge server
- `sublime_unsaved_buffers_mcp_plugin.py`: Sublime Text plugin entrypoint
- `tests/`: TypeScript tests
- `python_tests/`: Python tests

## Install Dependencies

```bash
npm install
python3 -m pip install pytest
```

## Package And Install The Sublime Plugin

Create a Sublime package directory named `SublimeUnsavedBuffersMcp` under your local `Packages` folder.

On macOS:

```bash
mkdir -p "$HOME/Library/Application Support/Sublime Text/Packages/SublimeUnsavedBuffersMcp"
rsync -a sublime_mcp_plugin "$HOME/Library/Application Support/Sublime Text/Packages/SublimeUnsavedBuffersMcp/"
cp sublime_unsaved_buffers_mcp_plugin.py "$HOME/Library/Application Support/Sublime Text/Packages/SublimeUnsavedBuffersMcp/"
printf '3.8\n' > "$HOME/Library/Application Support/Sublime Text/Packages/SublimeUnsavedBuffersMcp/.python-version"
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
```

The `.python-version` file is required so Sublime loads the package with Python 3.8 instead of the legacy 3.3 runtime.

After copying the files:

1. Restart Sublime Text.
2. The plugin will start a local bridge on `http://127.0.0.1:6123`.
3. Open one or more unsaved tabs in Sublime.
4. Verify the bridge responds:

```bash
curl http://127.0.0.1:6123/buffers
```

If the plugin is installed and loaded correctly, you should get JSON back with a `buffers` array.

## Start The MCP Server

This MCP server uses stdio transport, which is what most local MCP clients expect.

Development mode:

```bash
npm run dev
```

Built mode:

```bash
npm run build
node dist/index.js
```

Optional environment variable:

```bash
SUBLIME_BRIDGE_URL=http://127.0.0.1:6123
```

The server assumes the Sublime bridge is already running locally.

## Configure An MCP Client

Add this project as a local stdio MCP server in your client config.

Example using the source version:

```json
{
  "mcpServers": {
    "sublime": {
      "command": "npm",
      "args": ["run", "dev"],
      "cwd": "/Users/song.yue/git/sublime-mcp"
    }
  }
}
```

Example using the built version:

```json
{
  "mcpServers": {
    "sublime": {
      "command": "node",
      "args": ["dist/index.js"],
      "cwd": "/Users/song.yue/git/sublime-mcp",
      "env": {
        "SUBLIME_BRIDGE_URL": "http://127.0.0.1:6123"
      }
    }
  }
}
```

After configuring the client:

1. Make sure Sublime Text is open.
2. Make sure `curl http://127.0.0.1:6123/buffers` works.
3. Start or reload the MCP client.
4. Confirm the tools `list_open_buffers` and `read_buffer` are available.

## End-To-End Check

Once both pieces are running:

1. Create a new unsaved tab in Sublime and type some text.
2. Call `list_open_buffers` from your MCP client.
3. Pick a `buffer_id` from the result.
4. Call `read_buffer` with that `buffer_id`.
5. Confirm the returned `text` matches the live unsaved tab contents.

## Manual Install Notes

If you prefer to install the plugin manually through Sublime's `Packages` folder, the only required files are:

- `sublime_unsaved_buffers_mcp_plugin.py`
- `sublime_mcp_plugin/`
- `.python-version` containing `3.8`

You do not need to copy the TypeScript server files into Sublime.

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
npm test
npm run build
```
