import { describe, expect, it, vi } from "vitest";
import { QueryClient } from "@tanstack/react-query";
import { act, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";

import { ApiClientError } from "../../api/client";
import { makeFakeClient } from "../../test-utils/fake-client";
import { renderWithProviders } from "../../test-utils/render";
import { useChatStream } from "./useChatStream";
import { ChatPage } from "./ChatPage";

const navigateMock = vi.fn(async () => undefined);

vi.mock("@tanstack/react-router", async () => {
  const actual =
    await vi.importActual<typeof import("@tanstack/react-router")>("@tanstack/react-router");
  return {
    ...actual,
    Link: (props: Record<string, unknown>) => {
      const href = typeof props.to === "string" ? props.to : "#";
      return <a href={href}>{props.children as never}</a>;
    },
    useNavigate: () => navigateMock,
  };
});

describe("ChatPage", () => {
  it("gửi tin nhắn, chọn @skill, mở menu /command và chuyển đổi Profile Plan/Build", async () => {
    const client = makeFakeClient({
      getModelBindings: vi.fn(async (workspaceId) => ({
        workspace_id: workspaceId,
        llm_connection_id: "conn-google_gemini-1",
        llm_model_id: "gemini-2.5-flash",
        decision_connection_id: null,
        decision_model_id: null,
        updated_at: null,
      })),
    });
    renderWithProviders(<ChatPage workspaceId="w1" />, { client });

    expect(await screen.findByTestId("chat-empty-state")).toBeTruthy();
    await waitFor(() =>
      expect(screen.getByTestId("chat-model-picker").textContent).toContain("gemini-2.5-flash"),
    );

    const profileSelect = await screen.findByTestId("chat-profile-select");
    await userEvent.click(profileSelect);
    await userEvent.click(await screen.findByTestId("chat-profile-select-option-plan"));
    expect(await screen.findByTestId("plan-mode-badge")).toBeTruthy();

    await userEvent.click(screen.getByTestId("composer-plus-menu"));
    await userEvent.click(await screen.findByTestId("open-mentions-button"));
    expect(await screen.findByTestId("mention-popover")).toBeTruthy();
    await userEvent.click(screen.getByRole("option", { name: /@skill:case-authoring/ }));

    const input = screen.getByTestId("chat-input") as HTMLTextAreaElement;
    expect(input.value).toContain("@skill:case-authoring");

    await userEvent.click(screen.getByTestId("composer-plus-menu"));
    await userEvent.click(await screen.findByTestId("open-commands-button"));
    expect(await screen.findByTestId("slash-command-menu")).toBeTruthy();
    await userEvent.click(screen.getByRole("option", { name: /\/triage/ }));
    expect(input.value).toContain("/triage");

    await userEvent.click(screen.getByTestId("chat-variant-select"));
    await userEvent.click(await screen.findByTestId("chat-variant-select-option-high"));

    await userEvent.type(input, "run-1");
    await userEvent.click(screen.getByTestId("chat-send-button"));

    await waitFor(() => expect(client.createChatSession).toHaveBeenCalledTimes(1));
    await waitFor(() =>
      expect(client.sendChatMessage).toHaveBeenCalledWith(
        "w1",
        "chat-session-1",
        expect.objectContaining({ reasoning_variant: "high" }),
      ),
    );
    expect(await screen.findByText("Đã nhận yêu cầu QA của bạn.")).toBeTruthy();
  });

  it("giữ nguyên nội dung khi gửi lỗi và gắn @req đúng chuẩn ref_id", async () => {
    const client = makeFakeClient({
      listRequirements: vi.fn(async () => [{ id: "req-uuid-1", logical_key: "req_login" }]),
      sendChatMessage: vi.fn(async () => {
        throw new ApiClientError(422, "INPUT_INVALID", "Lỗi xác thực payload");
      }),
    });
    renderWithProviders(<ChatPage workspaceId="w1" />, { client });

    await screen.findByTestId("chat-empty-state");
    await userEvent.click(screen.getByTestId("composer-plus-menu"));
    await userEvent.click(await screen.findByTestId("open-mentions-button"));
    await userEvent.click(await screen.findByRole("option", { name: /@req:req_login/ }));

    const input = screen.getByTestId("chat-input") as HTMLTextAreaElement;
    await userEvent.type(input, "kiểm tra yêu cầu này");
    await userEvent.click(screen.getByTestId("chat-send-button"));

    expect(await screen.findByRole("alert")).toBeTruthy();
    expect(input.value).toContain("@req:req_login");
    expect(client.sendChatMessage).toHaveBeenCalledWith(
      "w1",
      "chat-session-1",
      expect.objectContaining({
        pins: [expect.objectContaining({ kind: "req", ref_id: "req_login" })],
      }),
    );
  });

  it("xóa ô nhập sau mỗi lượt gửi thành công", async () => {
    const client = makeFakeClient();
    const invalidateQueries = vi
      .spyOn(QueryClient.prototype, "invalidateQueries")
      .mockImplementation(() => new Promise<never>(() => undefined));
    try {
      renderWithProviders(<ChatPage workspaceId="w1" />, { client });

      await screen.findByTestId("chat-empty-state");
      await userEvent.type(screen.getByTestId("chat-input"), "lượt đầu");
      await userEvent.click(screen.getByTestId("chat-send-button"));
      await waitFor(() =>
        expect((screen.getByTestId("chat-input") as HTMLTextAreaElement).value).toBe(""),
      );

      await userEvent.type(screen.getByTestId("chat-input"), "lượt thứ hai");
      await userEvent.click(screen.getByTestId("chat-send-button"));
      await waitFor(() =>
        expect((screen.getByTestId("chat-input") as HTMLTextAreaElement).value).toBe(""),
      );
      expect(client.sendChatMessage).toHaveBeenCalledTimes(2);
    } finally {
      invalidateQueries.mockRestore();
    }
  });

  it("xóa tin đã gửi ngay và giữ bản nháp mới khi lượt gửi lỗi", async () => {
    let rejectSend: ((reason?: unknown) => void) | undefined;
    const client = makeFakeClient({
      listRequirements: vi.fn(async () => [{ id: "req-uuid-1", logical_key: "req_login" }]),
      sendChatMessage: vi.fn(
        () =>
          new Promise<never>((_, reject) => {
            rejectSend = reject;
          }),
      ),
    });
    renderWithProviders(<ChatPage workspaceId="w1" />, { client });
    await screen.findByTestId("chat-empty-state");
    const input = screen.getByTestId("chat-input") as HTMLTextAreaElement;
    await userEvent.click(screen.getByTestId("composer-plus-menu"));
    await userEvent.click(await screen.findByTestId("open-mentions-button"));
    await userEvent.click(await screen.findByRole("option", { name: /@req:req_login/ }));
    await userEvent.type(input, "tin đã gửi");
    await userEvent.click(screen.getByTestId("chat-send-button"));
    await waitFor(() => expect(input.value).toBe(""));
    await userEvent.type(input, "bản nháp mới");
    rejectSend?.(new Error("provider unavailable"));
    await screen.findByRole("alert");
    expect(input.value).toBe("bản nháp mới");
    expect(screen.getByTestId("chat-composer").textContent).not.toContain("@req:req_login");
  });

  it("hiển thị Rich Cards, Markdown và không crash khi message không có trường attachments", async () => {
    const client = makeFakeClient({
      getChatSession: vi.fn(async (workspaceId, sessionId) => ({
        session: {
          session_id: sessionId,
          workspace_id: workspaceId,
          title: "Phiên kiểm thử đầy đủ",
          profile_slug: "build",
          mode: "build" as const,
          status: "waiting_approval" as const,
          pinned_context: [{ kind: "case" as const, ref_id: "login_case", label: "Login" }],
          active_skills: ["case-authoring"],
          permission_overrides: {},
          compacted_up_to_seq: 1,
          context_tokens_used: 105000,
          context_tokens_limit: 128000,
        },
        messages: [
          {
            message_id: "m1",
            session_id: sessionId,
            workspace_id: workspaceId,
            seq: 1,
            role: "system" as const,
            parts: [
              {
                type: "compaction_marker" as const,
                text: "Đã nén lịch sử trước #1",
                data: {},
              },
            ],
          },
          {
            message_id: "m2",
            session_id: sessionId,
            workspace_id: workspaceId,
            seq: 2,
            role: "assistant" as const,
            parts: [
              {
                type: "text" as const,
                text: "Kết quả **quan trọng** cho `login_case`.",
                data: {},
              },
              {
                type: "tool_result" as const,
                text: "Kết quả đã cắt bớt...",
                data: {
                  tool_name: "get_run_report",
                  ok: true,
                  truncated: true,
                  artifact_id: "art-spill-12345678",
                },
              },
              {
                type: "diff_proposal" as const,
                text: "Đề xuất cập nhật ca đăng nhập",
                data: {
                  kind: "case_patch",
                  logical_key: "login_case",
                  expected_edit_version: 3,
                  diff: "--- a/login.json\n+++ b/login.json\n+step_2",
                },
              },
              {
                type: "run_card" as const,
                text: "Đã khởi chạy lượt kiểm thử",
                data: { run_id: "run-99887766", status: "succeeded" },
              },
              {
                type: "verdict_card" as const,
                text: "Verify xác nhận 1/1 bước đạt.",
                data: { run_id: "run-99887766", verdict: "pass" },
              },
            ],
          },
        ],
        pending_approvals: [
          {
            approval_id: "appr-1",
            session_id: sessionId,
            workspace_id: workspaceId,
            tool_call_id: "tc-1",
            tool_name: "start_case_run",
            tool_source: "builtin" as const,
            risk_level: "execute" as const,
            arguments_preview: { case_revision_id: "rev-1" },
            status: "pending" as const,
          },
        ],
        meter: {
          tokens_used: 105000,
          tokens_limit: 128000,
          usage_pct: 82,
          threshold_pct: 80,
          should_compact: true,
        },
      })),
    });

    renderWithProviders(<ChatPage workspaceId="w1" sessionId="s-full" />, { client });

    expect(await screen.findByTestId("compaction-marker")).toBeTruthy();
    expect(screen.getByText("quan trọng").tagName).toBe("STRONG");
    expect(screen.getByText("login_case").tagName).toBe("CODE");
    expect(screen.getByTestId("context-meter").getAttribute("data-high")).toBe("true");
    expect(screen.getByTestId("inline-run-card")).toBeTruthy();
    expect(screen.getByTestId("verdict-card")).toBeTruthy();

    await userEvent.click(screen.getByRole("button", { name: /get_run_report/ }));
    expect(await screen.findByTestId("tool-artifact-link")).toBeTruthy();

    await userEvent.click(screen.getByTestId("apply-proposal-button"));
    await waitFor(() =>
      expect(client.applyChatProposal).toHaveBeenCalledWith(
        "w1",
        "s-full",
        expect.objectContaining({ kind: "case_patch", expected_edit_version: 3 }),
        3,
      ),
    );

    await userEvent.click(screen.getByTestId("approval-once"));
    await waitFor(() =>
      expect(client.resolveChatApproval).toHaveBeenCalledWith(
        "w1",
        "s-full",
        "appr-1",
        "approved_once",
      ),
    );
  });
});

it("đối chiếu tin đã ghi khi mất phản hồi và giữ nháp khi gửi trùng nội dung", async () => {
  const client = makeFakeClient();
  const send = client.sendChatMessage;
  client.sendChatMessage = vi.fn(async (w, s, body) => {
    const turn = await send(w, s, body);
    if (turn.messages[0].seq > 1) throw new Error("Mất mạng");
    return turn;
  });
  renderWithProviders(<ChatPage workspaceId="w1" />, { client });
  for (let i = 0; i < 2; i++) {
    await userEvent.type(await screen.findByTestId("chat-input"), "Trùng{Enter}");
    await waitFor(() => expect(client.sendChatMessage).toHaveBeenCalledTimes(i + 1));
    await waitFor(() => expect(screen.queryByTestId("chat-stop-button")).toBeNull());
  }
  expect((await screen.findByRole("alert")).textContent).toContain("đã được lưu");
  expect((screen.getByTestId("chat-input") as HTMLTextAreaElement).value).toBe("");
  expect(screen.getAllByText("Trùng")).toHaveLength(2);
});

it("đồng bộ khi nối lại SSE, bỏ khung trùng và bỏ sự kiện của phiên trước", () => {
  const sources: Source[] = [];
  class Source extends EventTarget {
    onopen = () => {};
    onerror = () => {};
    close = vi.fn();
    constructor() {
      super();
      sources.push(this);
    }
    frame(seq: number, session_id: string) {
      this.dispatchEvent(
        new MessageEvent("message.delta", { data: JSON.stringify({ seq, session_id }) }),
      );
    }
  }
  const events: string[] = [];
  function Stream({ id }: { id: string }) {
    const { connected } = useChatStream({
      workspaceId: "w",
      sessionId: id,
      onEvent: (e) => events.push(e.eventType),
    });
    return <div>{connected ? "online" : "offline"}</div>;
  }
  vi.stubGlobal("EventSource", Source);
  try {
    const view = renderWithProviders(<Stream id="a" />, { client: makeFakeClient({}) });
    const first = sources[0];
    act(() => {
      first.onopen();
      first.frame(1, "a");
      first.frame(1, "a");
      first.frame(2, "b");
      first.frame(3, "a");
      first.onerror();
      first.onopen();
    });
    expect(events).toEqual(["message.delta", "stream.resync", "message.delta", "stream.resync"]);
    view.rerender(<Stream id="b" />);
    expect(first.close).toHaveBeenCalledOnce();
    act(() => {
      sources[1].onopen();
      first.onerror();
      first.frame(4, "a");
      sources[1].frame(1, "b");
    });
    expect(screen.getByText("online")).toBeTruthy();
    expect(events).toHaveLength(5);
    const snapshot = (seq: number) =>
      sources[1].dispatchEvent(
        new MessageEvent("snapshot", {
          data: JSON.stringify({ session_id: "b", latest_seq: seq, completed_seq: seq }),
        }),
      );
    act(() => {
      snapshot(99);
      sources[1].frame(80, "b");
      sources[1].frame(100, "b");
      snapshot(0);
      sources[1].frame(1, "b");
    });
    expect(events.slice(5)).toEqual([
      "stream.resync",
      "message.delta",
      "stream.resync",
      "message.delta",
    ]);
    view.unmount();
  } finally {
    vi.unstubAllGlobals();
  }
});
