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

it("không giữ lớp đánh dấu hoặc nhận khung của lượt cũ", () => {
  const socket = makeSocket(1);
  const next = makeSocket(1);
  const socketFactory = vi.fn().mockReturnValueOnce(socket).mockReturnValue(next);
  const hook = renderHook(
    (runId: string) => useBrowserStream({ workspaceId: "w1", runId, socketFactory }),
    { initialProps: "r1" },
  );
  const old = socket.onmessage!;
  const event = new MessageEvent("message", {
    data: JSON.stringify({ type: "action_overlay", label: "A" }),
  });
  act(() => old(event));
  expect(hook.result.current.overlay?.label).toBe("A");
  hook.rerender("r2");
  act(() => old(event));
  expect(hook.result.current.overlay).toBeNull();
  hook.unmount();
});
