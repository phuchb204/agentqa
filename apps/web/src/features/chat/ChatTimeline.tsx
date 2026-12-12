import type { ApprovalDecision, ChatMessageSpec, ToolApprovalSpec } from "../../api/types";
import { ApprovalCard } from "./ApprovalCard";
import { DiffProposalCard } from "./DiffProposalCard";
import { InlineRunCard } from "./InlineRunCard";
import { ToolStepCard } from "./ToolStepCard";

const ROLE_LABELS: Record<string, string> = {
  user: "Bạn",
  assistant: "AgentQA",
  system: "Hệ thống",
  tool: "Công cụ",
};

export function ChatTimeline({
  workspaceId,
  messages,
  pendingApprovals,
  resolvingApproval,
  onDecideApproval,
  onApplyProposal,
}: {
  workspaceId: string;
  messages: ChatMessageSpec[];
  pendingApprovals: ToolApprovalSpec[];
  resolvingApproval: boolean;
  onDecideApproval: (approvalId: string, decision: ApprovalDecision) => void;
  onApplyProposal: (
    kind: string,
    payload: Record<string, unknown>,
    expectedEditVersion: number | null,
  ) => Promise<void>;
}) {
  if (messages.length === 0 && pendingApprovals.length === 0) {
    return (
      <div className="panel" data-testid="chat-empty-state" style={{ padding: 20 }}>
        <h3 style={{ marginTop: 0 }}>Bắt đầu phiên QA cùng Agent</h3>
        <p className="muted" style={{ marginBottom: 0 }}>
          Gõ yêu cầu kiểm thử, gắn ngữ cảnh với <span className="mono">@case</span>,{" "}
          <span className="mono">@requirement</span>, <span className="mono">@skill</span> hoặc chọn
          lệnh nhanh bằng <span className="mono">/</span>. Mọi kết luận Pass/Fail đều đi qua
          RunCoordinator và lớp Verify độc lập.
        </p>
      </div>
    );
  }

  return (
    <div className="stack" data-testid="chat-timeline" style={{ gap: 12 }}>
      {messages.map((message) => (
        <article
          key={message.message_id}
          className="panel"
          data-testid={`chat-message-${message.role}`}
          style={{
            padding: 12,
            background:
              message.role === "user"
                ? "var(--surface-elevated, rgba(59,130,246,0.08))"
                : undefined,
          }}
        >
          <div
            className="row"
            style={{ justifyContent: "space-between", alignItems: "center", marginBottom: 6 }}
          >
            <strong>{ROLE_LABELS[message.role] ?? message.role}</strong>
            <span className="muted mono" style={{ fontSize: "0.75rem" }}>
              #{message.seq}
            </span>
          </div>
          <div className="stack" style={{ gap: 8 }}>
            {message.parts.map((part, idx) => {
              const key = `${message.message_id}-${idx}`;
              if (part.type === "compaction_marker") {
                return (
                  <div
                    key={key}
                    data-testid="compaction-marker"
                    style={{
                      padding: "8px 12px",
                      borderRadius: 6,
                      border: "1px dashed var(--border, #666)",
                      fontSize: "0.85rem",
                    }}
                  >
                    <strong>Đã nén ngữ cảnh</strong>
                    {part.text ? <p style={{ margin: "4px 0 0" }}>{part.text}</p> : null}
                  </div>
                );
              }
              if (part.type === "tool_call" || part.type === "tool_result") {
                return <ToolStepCard key={key} workspaceId={workspaceId} part={part} />;
              }
              if (part.type === "diff_proposal") {
                return <DiffProposalCard key={key} part={part} onApply={onApplyProposal} />;
              }
              if (part.type === "run_card" || part.type === "verdict_card") {
                return <InlineRunCard key={key} workspaceId={workspaceId} part={part} />;
              }
              if (part.type === "error") {
                return (
                  <div
                    key={key}
                    data-testid="chat-error-part"
                    style={{
                      padding: "8px 12px",
                      borderRadius: 6,
                      borderLeft: "3px solid var(--danger, #ef4444)",
                      background: "rgba(239,68,68,0.08)",
                    }}
                  >
                    <strong>Bị chặn / Lỗi</strong>
                    <p style={{ margin: "4px 0 0" }}>
                      {part.text ?? "Không thể thực hiện công cụ."}
                    </p>
                  </div>
                );
              }
              if (part.type === "approval_card") {
                return null;
              }
              return (
                <div key={key} style={{ whiteSpace: "pre-wrap" }}>
                  {part.text}
                </div>
              );
            })}
            {message.attachments.length > 0 ? (
              <div className="row" style={{ gap: 6, flexWrap: "wrap" }}>
                {message.attachments.map((att, idx) => (
                  <span
                    key={`${message.message_id}-att-${idx}`}
                    className="mono"
                    style={{
                      fontSize: "0.78rem",
                      padding: "2px 8px",
                      borderRadius: 999,
                      border: "1px solid var(--border, #666)",
                    }}
                  >
                    📎 {att.name}
                  </span>
                ))}
              </div>
            ) : null}
          </div>
        </article>
      ))}
      {pendingApprovals.map((approval) => (
        <ApprovalCard
          key={approval.approval_id}
          approval={approval}
          submitting={resolvingApproval}
          onDecide={onDecideApproval}
        />
      ))}
    </div>
  );
}
