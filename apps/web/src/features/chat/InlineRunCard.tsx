import { Link } from "@tanstack/react-router";

import type { ChatMessagePart } from "../../api/types";

export function InlineRunCard({
  workspaceId,
  part,
}: {
  workspaceId: string;
  part: ChatMessagePart;
}) {
  const data = part.data ?? {};
  const isVerdict = part.type === "verdict_card";
  const runId = typeof data.run_id === "string" ? data.run_id : null;
  const verdict = typeof data.verdict === "string" ? data.verdict : null;
  const status = typeof data.status === "string" ? data.status : null;

  return (
    <div
      className="panel"
      data-testid={isVerdict ? "verdict-card" : "inline-run-card"}
      style={{
        padding: 12,
        borderLeft: `3px solid ${
          isVerdict
            ? verdict === "pass" || verdict === "passed"
              ? "var(--success, #22c55e)"
              : "var(--danger, #ef4444)"
            : "var(--accent, #3b82f6)"
        }`,
      }}
    >
      <div className="stack" style={{ gap: 6 }}>
        <div className="row" style={{ justifyContent: "space-between", alignItems: "center" }}>
          <strong>
            {isVerdict ? "Kết luận độc lập từ Verify" : "Lượt chạy QA (RunCoordinator)"}
          </strong>
          {isVerdict && verdict ? (
            <span className="mono" style={{ fontWeight: 700 }}>
              {verdict.toUpperCase()}
            </span>
          ) : status ? (
            <span className="muted mono">{status}</span>
          ) : null}
        </div>
        {part.text ? <p style={{ margin: 0 }}>{part.text}</p> : null}
        {runId ? (
          <div className="row" style={{ gap: 12, fontSize: "0.85rem" }}>
            <span className="mono muted">Run: {runId.slice(0, 8)}</span>
            <Link to="/w/$workspaceId/runs/$runId" params={{ workspaceId, runId }}>
              Xem báo cáo chi tiết
            </Link>
            <Link to="/w/$workspaceId/live/$runId" params={{ workspaceId, runId }}>
              Mở Live Browser
            </Link>
          </div>
        ) : null}
      </div>
    </div>
  );
}
