import { afterEach, expect, it, vi } from "vitest";
import { eventSourceFactory, type StreamHandlers } from "./stream-factory";

afterEach(() => vi.unstubAllGlobals());

it("đóng EventSource ngay khi nhận closed", () => {
  const listeners = new Map<string, (event: MessageEvent) => void>();
  const close = vi.fn();
  class Source {
    close = close;
    addEventListener(name: string, listener: (event: MessageEvent) => void) {
      listeners.set(name, listener);
    }
  }
  vi.stubGlobal("EventSource", Source);
  const onClosed = vi.fn();
  eventSourceFactory.open("/stream", { onClosed } as unknown as StreamHandlers);
  listeners.get("closed")?.({ data: JSON.stringify({ status: "succeeded" }) } as MessageEvent);
  expect(onClosed).toHaveBeenCalledWith("succeeded");
  expect(close).toHaveBeenCalledOnce();
});
