import { McpServer } from "@modelcontextprotocol/sdk/server/mcp.js";
import { z } from "zod";

import type { SublimeBridge } from "./types.js";

interface ToolResult {
  content: Array<{ type: "text"; text: string }>;
  structuredContent?: Record<string, unknown>;
  isError?: boolean;
}

type RegisteredToolMap = Record<
  string,
  {
    callback: (args: Record<string, unknown>) => Promise<ToolResult>;
  }
>;

export type TestableMcpServer = McpServer & {
  testRegisteredTools: RegisteredToolMap;
};

export function createSublimeMcpServer(bridge: SublimeBridge): TestableMcpServer {
  const server = new McpServer({
    name: "sublime-mcp-server",
    version: "0.1.0"
  }) as TestableMcpServer;

  server.testRegisteredTools = {};

  registerTool(
    server,
    "list_open_buffers",
    {
      title: "List Open Unsaved Sublime Buffers",
      description: "List unsaved open Sublime Text buffers that are available for read-only access.",
      inputSchema: {},
      annotations: {
        readOnlyHint: true,
        destructiveHint: false,
        idempotentHint: true,
        openWorldHint: false
      }
    },
    async () => {
      const buffers = await bridge.listBuffers();
      return {
        content: [{ type: "text", text: JSON.stringify({ buffers }, null, 2) }],
        structuredContent: { buffers } satisfies Record<string, unknown>
      } satisfies ToolResult;
    }
  );

  registerTool(
    server,
    "read_buffer",
    {
      title: "Read Sublime Buffer",
      description: "Read the current live text and metadata for one unsaved Sublime Text buffer.",
      inputSchema: {
        buffer_id: z.string().min(1).describe("Session-scoped buffer identifier returned by list_open_buffers.")
      },
      annotations: {
        readOnlyHint: true,
        destructiveHint: false,
        idempotentHint: true,
        openWorldHint: false
      }
    },
    async ({ buffer_id }) => {
      const buffer = await bridge.readBuffer(String(buffer_id));
      return {
        content: [{ type: "text", text: JSON.stringify({ buffer }, null, 2) }],
        structuredContent: { buffer } satisfies Record<string, unknown>
      } satisfies ToolResult;
    }
  );

  return server;
}

function registerTool(
  server: TestableMcpServer,
  name: string,
  config: object,
  handler: (args: Record<string, unknown>) => Promise<ToolResult>
): void {
  const callback = async (args: Record<string, unknown>): Promise<ToolResult> => {
    try {
      return await handler(args);
    } catch (error) {
      const message = error instanceof Error ? error.message : "Unknown error";
      return {
        isError: true,
        content: [{ type: "text" as const, text: message }]
      };
    }
  };

  const registeredTool = (server as McpServer).registerTool(name, config as never, callback as never) as unknown as {
    handler: typeof callback;
    callback?: typeof callback;
  };
  registeredTool.callback = registeredTool.handler;
  server.testRegisteredTools[name] = { callback: registeredTool.callback };
}
