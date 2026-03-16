import { describe, expect, it } from "vitest";

import { createSublimeMcpServer } from "../src/server.js";
import type { BufferDetails, BufferSummary, SublimeBridge } from "../src/types.js";

function createBridge(overrides?: Partial<SublimeBridge>): SublimeBridge {
  return {
    listBuffers: async (): Promise<BufferSummary[]> => [],
    readBuffer: async (_bufferId: string): Promise<BufferDetails> => {
      throw new Error("not implemented");
    },
    ...overrides
  };
}

describe("createSublimeMcpServer", () => {
  it("registers the planned read-only tools", () => {
    const server = createSublimeMcpServer(createBridge());
    const tools = server.testRegisteredTools;

    expect(Object.keys(tools).sort()).toEqual([
      "list_open_buffers",
      "read_buffer"
    ]);
  });

  it("returns structured content for list_open_buffers", async () => {
    const server = createSublimeMcpServer(
      createBridge({
        listBuffers: async () => [
          {
            buffer_id: "101",
            title: "Scratch 1",
            window_id: 3,
            is_dirty: true,
            syntax: "Markdown",
            preview: "Hello"
          }
        ]
      })
    );

    const result = await server.testRegisteredTools.list_open_buffers.callback({});

    expect(result.structuredContent).toEqual({
      buffers: [
        {
          buffer_id: "101",
          title: "Scratch 1",
          window_id: 3,
          is_dirty: true,
          syntax: "Markdown",
          preview: "Hello"
        }
      ]
    });
    expect(result.isError).toBeUndefined();
  });

  it("returns structured content for read_buffer", async () => {
    const server = createSublimeMcpServer(
      createBridge({
        readBuffer: async () => ({
          buffer_id: "101",
          title: "Scratch 1",
          window_id: 3,
          is_dirty: true,
          syntax: "Markdown",
          text: "Hello"
        })
      })
    );

    const result = await server.testRegisteredTools.read_buffer.callback({
      buffer_id: "101"
    });

    expect(result.structuredContent).toEqual({
      buffer: {
        buffer_id: "101",
        title: "Scratch 1",
        window_id: 3,
        is_dirty: true,
        syntax: "Markdown",
        text: "Hello"
      }
    });
  });

  it("maps bridge failures into actionable MCP errors", async () => {
    const server = createSublimeMcpServer(
      createBridge({
        listBuffers: async () => {
          throw new Error("Sublime bridge unavailable");
        }
      })
    );

    const result = await server.testRegisteredTools.list_open_buffers.callback({});

    expect(result.isError).toBe(true);
    expect(result.content[0]?.type).toBe("text");
    if (result.content[0]?.type === "text") {
      expect(result.content[0].text).toContain("Sublime bridge unavailable");
    }
  });
});
