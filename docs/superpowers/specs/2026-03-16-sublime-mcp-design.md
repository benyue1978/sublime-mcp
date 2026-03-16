# Sublime Unsaved Buffers MCP Design

## Summary

Build a read-only local MCP that exposes unsaved Sublime Text buffers to AI tools. The system uses a small Sublime plugin as the editor-side adapter and a separate local MCP server as the client-facing interface. The MVP is intentionally narrow: list unsaved open buffers and read one buffer's current live contents.

## Architecture

- A Sublime Text plugin enumerates open views with no backing file path.
- The plugin exposes a localhost-only HTTP bridge on `127.0.0.1:6123`.
- A standalone MCP server connects to that bridge and exposes MCP tools over stdio.
- Downstream systems like Notion are intentionally out of scope for this bridge and should compose with the MCP externally.

## Public Interfaces

### `list_open_buffers`

Returns an array of session-scoped unsaved buffer descriptors:

- `buffer_id`
- `title`
- `window_id`
- `is_dirty`
- `syntax`
- `preview`

### `read_buffer`

Reads one session-scoped unsaved buffer and returns:

- `buffer_id`
- `title`
- `window_id`
- `is_dirty`
- `syntax`
- `text`

## Internal Bridge Contract

- `GET /buffers`
  - returns `{ "buffers": [...] }`
- `GET /buffers/{buffer_id}`
  - returns `{ "buffer": { ... } }`
- Missing buffers return HTTP `404` with:
  - `{ "error": { "code": "buffer_not_found", "message": "Buffer <id> not found" } }`

## Error Handling

- If Sublime or the bridge plugin is unavailable, the MCP server returns a bridge-unavailable tool error.
- If no unsaved buffers are open, `list_open_buffers` returns an empty list.
- If a buffer is closed after listing, `read_buffer` returns a clear not-found error.

## Testing

- Verify only unsaved buffers are exposed.
- Verify buffer IDs remain stable for the current Sublime session.
- Verify `read_buffer` returns live text after edits.
- Verify stale buffer IDs return a clear not-found error.
- Verify bridge-unavailable cases surface as MCP tool errors.
