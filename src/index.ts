import { StdioServerTransport } from "@modelcontextprotocol/sdk/server/stdio.js";

import { SublimeBridgeClient } from "./bridge/client.js";
import { createSublimeMcpServer } from "./server.js";

async function main(): Promise<void> {
  const bridgeUrl = process.env.SUBLIME_BRIDGE_URL ?? "http://127.0.0.1:6123";
  const bridge = new SublimeBridgeClient({ baseUrl: bridgeUrl });
  const server = createSublimeMcpServer(bridge);
  const transport = new StdioServerTransport();
  await server.connect(transport);
}

main().catch((error) => {
  const message = error instanceof Error ? error.stack ?? error.message : String(error);
  process.stderr.write(`${message}\n`);
  process.exitCode = 1;
});
