import type { BufferDetails, BufferSummary, SublimeBridge } from "../types.js";

interface ClientOptions {
  baseUrl: string;
  fetchImplementation?: typeof fetch;
}

interface ErrorPayload {
  error?: {
    code?: string;
    message?: string;
  };
}

export class SublimeBridgeUnavailableError extends Error {
  constructor(message = "Sublime bridge unavailable") {
    super(message);
    this.name = "SublimeBridgeUnavailableError";
  }
}

export class BufferNotFoundError extends Error {
  constructor(bufferId: string) {
    super(`Buffer ${bufferId} not found`);
    this.name = "BufferNotFoundError";
  }
}

export class SublimeBridgeClient implements SublimeBridge {
  private readonly baseUrl: string;
  private readonly fetchImplementation: typeof fetch;

  constructor({ baseUrl, fetchImplementation = fetch }: ClientOptions) {
    this.baseUrl = baseUrl.replace(/\/$/, "");
    this.fetchImplementation = fetchImplementation;
  }

  async listBuffers(): Promise<BufferSummary[]> {
    const payload = await this.request<{ buffers: BufferSummary[] }>("/buffers");
    return payload.buffers;
  }

  async readBuffer(bufferId: string): Promise<BufferDetails> {
    const payload = await this.request<{ buffer: BufferDetails }>(
      `/buffers/${encodeURIComponent(bufferId)}`
    );
    return payload.buffer;
  }

  private async request<T>(path: string): Promise<T> {
    let response: Response;

    try {
      response = await this.fetchImplementation(`${this.baseUrl}${path}`);
    } catch (error) {
      throw new SublimeBridgeUnavailableError(
        error instanceof Error ? `Sublime bridge unavailable: ${error.message}` : undefined
      );
    }

    if (!response.ok) {
      const errorPayload = (await this.tryParseError(response)) ?? {};
      if (response.status === 404 && errorPayload.error?.code === "buffer_not_found") {
        const bufferId = path.split("/").pop() ?? "unknown";
        throw new BufferNotFoundError(decodeURIComponent(bufferId));
      }

      throw new SublimeBridgeUnavailableError(
        errorPayload.error?.message ?? `Sublime bridge request failed with status ${response.status}`
      );
    }

    return (await response.json()) as T;
  }

  private async tryParseError(response: Response): Promise<ErrorPayload | null> {
    try {
      return (await response.json()) as ErrorPayload;
    } catch {
      return null;
    }
  }
}
