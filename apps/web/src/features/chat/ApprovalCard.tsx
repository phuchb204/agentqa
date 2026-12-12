import type { ApprovalDecision, ToolApprovalSpec } from "../../api/types";

export function ApprovalCard({
  approval,
  submitting,
  onDecide,
}: {
  approval: ToolApprovalSpec;
  submitting?: boolean;
  onDecide: (approvalId: string, decision: ApprovalDecision) => void;
}) {
  const isPending = approval.status === "pending";

  return (
    <div
      className="panel"
      data-testid="approval-card"
      style={{
        padding: 12,
        borderLeft: "3px solid var(--warning, #f59e0b)",
      }}
    >
      <div className="stack" style={{ gap: 8 }}>
        <div className="row" style={{ justifyContent: "space-between", alignItems: "center" }}>
          <strong>
            Yêu cầu phê duyệt: <span className="mono">{approval.tool_name}</span>
          </strong>
          <span className="muted" style={{ fontSize: "0.8rem" }}>
            {approval.tool_source.toUpperCase()} · mức rủi ro: {approval.risk_level}
          </span>
        </div>
        {Object.keys(approval.arguments_preview ?? {}).length > 0 ? (
          <pre
            className="mono"
            style={{
              margin: 0,
              padding: 8,
              fontSize: "0.78rem",
              overflowX: "auto",
              background: "var(--surface-muted, rgba(128,128,128,0.1))",
              borderRadius: 6,
            }}
          >
            {JSON.stringify(approval.arguments_preview, null, 2)}
          </pre>
        ) : null}
        {isPending ? (
          <div className="row" style={{ gap: 8, flexWrap: "wrap" }}>
            <button
              type="button"
              data-variant="primary"
              data-testid="approval-once"
              disabled={submitting}
              onClick={() => onDecide(approval.approval_id, "approved_once")}
            >
              Cho phép lần này
            </button>
            <button
              type="button"
              data-testid="approval-session"
              disabled={submitting}
              onClick={() => onDecide(approval.approval_id, "approved_session")}
            >
              Cho phép cả phiên
            </button>
            <button
              type="button"
              data-variant="ghost"
              data-testid="approval-reject"
              disabled={submitting}
              onClick={() => onDecide(approval.approval_id, "rejected")}
            >
              Từ chối
            </button>
          </div>
        ) : (
          <span className="muted" style={{ fontSize: "0.82rem" }}>
            Trạng thái: <strong>{approval.status}</strong>
          </span>
        )}
      </div>
    </div>
  );
}
