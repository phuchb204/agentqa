import { act, fireEvent, render, screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";

import { LiveBrowserViewport } from "./LiveBrowserViewport";
import {
  mapPointerToViewport,
  type BrowserSocketLike,
  type TargetDescriptorData,
} from "./useBrowserStream";

class FakeBrowserSocket implements BrowserSocketLike {
  readyState = 1;
  sent: Record<string, unknown>[] = [];
  onopen: ((event: Event) => void) | null = null;
  onmessage: ((event: MessageEvent) => void) | null = null;
  onerror: ((event: Event) => void) | null = null;
  onclose: ((event: CloseEvent) => void) | null = null;

  send(data: string) {
    this.sent.push(JSON.parse(data) as Record<string, unknown>);
  }

  close() {
    this.readyState = 3;
  }

  emit(payload: Record<string, unknown>) {
    this.onmessage?.({ data: JSON.stringify(payload) } as MessageEvent);
  }
}

describe("LiveBrowserViewport", () => {
  it("maps scaled DOM pointer coordinates accurately to browser viewport", () => {
    const mapped = mapPointerToViewport(
      340,
      200,
      { left: 20, top: 20, width: 640, height: 360 },
      { width: 1280, height: 720 },
    );
    expect(mapped).toEqual({ x: 640, y: 360 });
  });

  it("renders screencast frame, SVG action overlay, takeover controls, and element picker", () => {
    const socket = new FakeBrowserSocket();
    const onInsertToChat = vi.fn<(snippet: string, descriptor: TargetDescriptorData) => void>();

    render(
      <LiveBrowserViewport
        workspaceId="ws-1"
        runId="run-1"
        socketFactory={() => socket}
        onInsertToChat={onInsertToChat}
      />,
    );

    act(() => {
      socket.emit({
        type: "control_state",
        paused: false,
        takeover_active: false,
        takeover_by: null,
        read_only_reason: null,
        tainted_by_human: false,
      });
      socket.emit({
        type: "frame",
        seq: 4,
        format: "jpeg",
        media_type: "image/jpeg",
        data_b64: "/9j/4AAQ",
        viewport: { width: 1280, height: 720 },
        dpr: 1,
        url: "http://127.0.0.1:4173/tasks",
        title: "Taskboard",
        tabs: [
          { tab_id: "tab-0", url: "http://127.0.0.1:4173/tasks", title: "Taskboard", active: true },
        ],
        active_tab_id: "tab-0",
      });
      socket.emit({
        type: "action_overlay",
        step_seq: 1,
        action_kind: "click",
        label: "click Tạo việc",
        cursor: { x: 200, y: 120 },
        target_box: { x: 160, y: 100, w: 80, h: 40 },
        status: "acting",
      });
    });

    expect(screen.getByTestId("browser-stream-status").textContent).toContain("Frame đã mask #4");
    expect((screen.getByTestId("browser-url-bar") as HTMLInputElement).value).toBe(
      "http://127.0.0.1:4173/tasks",
    );
    expect(screen.getByTestId("browser-action-overlay")).toBeTruthy();
    expect(screen.getByTestId("overlay-label").textContent).toBe("click Tạo việc");

    fireEvent.click(screen.getByTestId("browser-take-control-btn"));
    expect(socket.sent).toContainEqual({ type: "control", op: "take_control" });

    act(() => {
      socket.emit({
        type: "control_state",
        paused: true,
        takeover_active: true,
        takeover_by: "qa-user",
        read_only_reason: null,
        tainted_by_human: true,
      });
    });

    expect(screen.getByTestId("human-intervention-badge")).toBeTruthy();
    expect(screen.getByTestId("browser-release-control-btn")).toBeTruthy();

    const stage = screen.getByTestId("browser-stage");
    vi.spyOn(stage, "getBoundingClientRect").mockReturnValue({
      left: 0,
      top: 0,
      width: 640,
      height: 360,
      right: 640,
      bottom: 360,
      x: 0,
      y: 0,
      toJSON: () => ({}),
    });

    fireEvent.mouseDown(stage, { clientX: 320, clientY: 180, button: 0 });
    expect(socket.sent).toContainEqual({
      type: "input",
      kind: "mouse_down",
      x: 640,
      y: 360,
      button: "left",
    });

    fireEvent.click(screen.getByTestId("browser-element-picker-btn"));
    fireEvent.mouseDown(stage, { clientX: 160, clientY: 90, button: 0 });
    expect(socket.sent).toContainEqual({ type: "picker", enabled: true, x: 320, y: 180 });

    act(() => {
      socket.emit({
        type: "picked_element",
        descriptor: {
          intent: "button: Tạo việc",
          role: "button",
          name: "Tạo việc",
          locators: [{ kind: "test_id", value: "create-task" }],
        },
        preview_text: "button · Tạo việc",
        box: { x: 300, y: 160, w: 90, h: 36 },
      });
    });

    expect(screen.getByTestId("element-picker-bar")).toBeTruthy();
    fireEvent.click(screen.getByTestId("picker-insert-chat-btn"));
    expect(onInsertToChat).toHaveBeenCalledTimes(1);
    expect(onInsertToChat.mock.calls[0][0]).toContain("test_id=create-task");
  });

  it("locks controls in read-only mode on research runs", () => {
    const socket = new FakeBrowserSocket();
    render(<LiveBrowserViewport workspaceId="ws-1" runId="run-rq" socketFactory={() => socket} />);

    act(() => {
      socket.emit({
        type: "control_state",
        paused: false,
        takeover_active: false,
        takeover_by: null,
        read_only_reason: "research_run",
        tainted_by_human: false,
      });
    });

    expect(screen.getByTestId("research-readonly-badge")).toBeTruthy();
    expect((screen.getByTestId("browser-take-control-btn") as HTMLButtonElement).disabled).toBe(
      true,
    );
    expect((screen.getByTestId("browser-pause-btn") as HTMLButtonElement).disabled).toBe(true);
  });
});

it.each(["prop", "closed"])("khóa browser khi terminal qua %s", (source) => {
  const socket = new FakeBrowserSocket();
  render(
    <LiveBrowserViewport
      workspaceId="w1"
      runId="r1"
      terminal={source === "prop"}
      socketFactory={() => socket}
    />,
  );
  if (source === "closed") act(() => socket.emit({ type: "closed", status: "succeeded" }));
  for (const testId of [
    "browser-pause-btn",
    "browser-step-btn",
    "browser-take-control-btn",
    "browser-element-picker-btn",
  ]) {
    const button = screen.getByTestId(testId);
    expect((button as HTMLButtonElement).disabled).toBe(true);
    fireEvent.click(button);
  }
  expect(
    screen.getByText(/Lượt chạy đã kết thúc — luồng trình duyệt trực tiếp đã đóng/),
  ).toBeTruthy();
  if (source === "closed")
    expect(screen.getByTestId("browser-stream-status").textContent).toContain(
      "Browser stream đã đóng (succeeded)",
    );
  expect(socket.sent).toEqual([]);
});
