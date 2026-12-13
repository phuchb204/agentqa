import { act, renderHook } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import { useBrowserStream, type BrowserSocketLike } from "./useBrowserStream";
import { useEmbeddedBrowser } from "./useEmbeddedBrowser";

function makeSocket(readyState: number): BrowserSocketLike {
  return {
    readyState,
    send: vi.fn(),
    close: vi.fn(),
    onopen: null,
    onclose: null,
    onerror: null,
    onmessage: null,
  };
}

describe("vòng đời socket browser", () => {
  for (const kind of ["embedded", "run"]) {
    it.each([0, 1])(`${kind}: dọn socket ở readyState=%s`, (readyState) => {
      const socket = makeSocket(readyState);
      const socketFactory = () => socket;
      const hook = renderHook(() =>
        kind === "embedded"
          ? useEmbeddedBrowser({ workspaceId: "w1", socketFactory })
          : useBrowserStream({ workspaceId: "w1", runId: "r1", socketFactory }),
      );
      hook.unmount();
      expect(socket.onmessage).toBeNull();
      expect(socket.onerror).toBeNull();
      expect(socket.onclose).toBeNull();
      expect(socket.close).toHaveBeenCalledTimes(readyState === 0 ? 0 : 1);
      if (readyState === 0) {
        act(() => socket.onopen?.(new Event("open")));
        expect(socket.close).toHaveBeenCalledTimes(1);
        expect(socket.onopen).toBeNull();
      }
    });
  }
});
