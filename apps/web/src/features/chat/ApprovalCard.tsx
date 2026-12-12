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
    <div className="oc-card oc-card--warning" data-testid="approval-card">
      <div className="stack">
        <div className="oc-card__head">
          <strong className="oc-card__title">
            Yêu cầu phê duyệt: <span className="mono">{approval.tool_name}</span>
          </strong>
          <span className="badge badge--warning">
            {approval.tool_source.toUpperCase()} · {approval.risk_level}
          </span>
        </div>
        {Object.keys(approval.arguments_preview ?? {}).length > 0 ? (
          <pre className="mono oc-card__pre">
            {JSON.stringify(approval.arguments_preview, null, 2)}
          </pre>
        ) : null}
        {isPending ? (
          <div className="row">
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
          <span className="muted" style={{ fontSize: "12.5px" }}>
            Trạng thái: <strong>{approval.status}</strong>
          </span>
        )}
      </div>
    </div>
  );
}
