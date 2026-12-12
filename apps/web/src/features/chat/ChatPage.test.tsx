import { describe, expect, it, vi } from "vitest";
import { screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";

import { makeFakeClient } from "../../test-utils/fake-client";
import { renderWithProviders } from "../../test-utils/render";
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
    const client = makeFakeClient();
    renderWithProviders(<ChatPage workspaceId="w1" />, { client });

    expect(await screen.findByTestId("chat-empty-state")).toBeTruthy();

    const profileSelect = await screen.findByTestId("chat-profile-select");
    await userEvent.selectOptions(profileSelect, "plan");
    expect(await screen.findByTestId("plan-mode-badge")).toBeTruthy();

    await userEvent.click(screen.getByTestId("open-mentions-button"));
    expect(await screen.findByTestId("mention-popover")).toBeTruthy();
    await userEvent.click(screen.getByRole("button", { name: /@skill:case-authoring/ }));

    const input = screen.getByTestId("chat-input") as HTMLTextAreaElement;
    expect(input.value).toContain("@skill:case-authoring");

    await userEvent.click(screen.getByTestId("open-commands-button"));
    expect(await screen.findByTestId("slash-command-menu")).toBeTruthy();
    await userEvent.click(screen.getByRole("button", { name: /\/triage/ }));
    expect(input.value).toContain("/triage");

    await userEvent.type(input, "run-1");
    await userEvent.click(screen.getByTestId("chat-send-button"));

    await waitFor(() => expect(client.createChatSession).toHaveBeenCalledTimes(1));
    await waitFor(() => expect(client.sendChatMessage).toHaveBeenCalledTimes(1));
    expect(await screen.findByText("Đã nhận yêu cầu QA của bạn.")).toBeTruthy();
  });

  it("hiển thị Rich Cards (Tool spill, Approval 3 nút, Diff Proposal If-Match, Run & Verify, Compaction)", async () => {
    const client = makeFakeClient({
      getChatSession: vi.fn(async (workspaceId, sessionId) => ({
        session: {
          session_id: sessionId,
          workspace_id: workspaceId,
          title: "Phiên kiểm thử đầy đủ",
          profile_slug: "build",
          mode: "build" as const,
          status: "waiting_approval" as const,
          pinned_context: [{ kind: "case" as const, ref: "login_case", label: "Login" }],
          active_skills: ["case-authoring"],
          permission_overrides: {},
          compaction_cursor_seq: 1,
          estimated_tokens: 105000,
          context_window: 128000,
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
            attachments: [],
            is_compaction: true,
          },
          {
            message_id: "m2",
            session_id: sessionId,
            workspace_id: workspaceId,
            seq: 2,
            role: "assistant" as const,
            parts: [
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
            attachments: [],
            is_compaction: false,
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
          used_tokens: 105000,
          context_window: 128000,
          used_pct: 82,
          threshold_pct: 80,
          should_compact: true,
        },
      })),
    });

    renderWithProviders(<ChatPage workspaceId="w1" sessionId="s-full" />, { client });

    expect(await screen.findByTestId("compaction-marker")).toBeTruthy();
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
