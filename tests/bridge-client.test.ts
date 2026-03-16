import { describe, expect, it } from "vitest";

import {
  BufferNotFoundError,
  SublimeBridgeClient,
  SublimeBridgeUnavailableError
} from "../src/bridge/client.js";

function createJsonResponse(body: unknown, init?: ResponseInit): Response {
  return new Response(JSON.stringify(body), {
    headers: { "content-type": "application/json" },
    ...init
  });
}

describe("SublimeBridgeClient", () => {
  it("lists unsaved buffers from the Sublime bridge", async () => {
    const client = new SublimeBridgeClient({
      baseUrl: "http://127.0.0.1:6123",
      fetchImplementation: async (input) => {
        expect(String(input)).toBe("http://127.0.0.1:6123/buffers");
        return createJsonResponse({
          buffers: [
            {
              buffer_id: "101",
              title: "Scratch 1",
              window_id: 9,
              is_dirty: true,
              syntax: "Markdown",
              preview: "First line"
            }
          ]
        });
      }
    });

    await expect(client.listBuffers()).resolves.toEqual([
      {
        buffer_id: "101",
        title: "Scratch 1",
        window_id: 9,
        is_dirty: true,
        syntax: "Markdown",
        preview: "First line"
      }
    ]);
  });

  it("returns the live contents of a single buffer", async () => {
    const client = new SublimeBridgeClient({
      baseUrl: "http://127.0.0.1:6123",
      fetchImplementation: async (input) => {
        expect(String(input)).toBe("http://127.0.0.1:6123/buffers/101");
        return createJsonResponse({
          buffer: {
            buffer_id: "101",
            title: "Scratch 1",
            window_id: 9,
            is_dirty: true,
            syntax: "Markdown",
            text: "# Heading\nBody"
          }
        });
      }
    });

    await expect(client.readBuffer("101")).resolves.toEqual({
      buffer_id: "101",
      title: "Scratch 1",
      window_id: 9,
      is_dirty: true,
      syntax: "Markdown",
      text: "# Heading\nBody"
    });
  });

  it("raises a buffer-specific error for stale buffer ids", async () => {
    const client = new SublimeBridgeClient({
      baseUrl: "http://127.0.0.1:6123",
      fetchImplementation: async () =>
        createJsonResponse(
          { error: { code: "buffer_not_found", message: "Buffer 101 not found" } },
          { status: 404 }
        )
    });

    await expect(client.readBuffer("101")).rejects.toBeInstanceOf(BufferNotFoundError);
  });

  it("raises a bridge unavailable error when the bridge is offline", async () => {
    const client = new SublimeBridgeClient({
      baseUrl: "http://127.0.0.1:6123",
      fetchImplementation: async () => {
        throw new TypeError("fetch failed");
      }
    });

    await expect(client.listBuffers()).rejects.toBeInstanceOf(SublimeBridgeUnavailableError);
  });
});
