export interface BufferSummary {
  buffer_id: string;
  title: string;
  window_id: number;
  is_dirty: boolean;
  syntax: string | null;
  preview: string;
}

export interface BufferDetails {
  buffer_id: string;
  title: string;
  window_id: number;
  is_dirty: boolean;
  syntax: string | null;
  text: string;
}

export interface SublimeBridge {
  listBuffers(): Promise<BufferSummary[]>;
  readBuffer(bufferId: string): Promise<BufferDetails>;
}
