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
  const passed = verdict === "pass" || verdict === "passed";

  const toneClass = isVerdict ? (passed ? "oc-card--success" : "oc-card--danger") : "oc-card--info";

  return (
    <div
      className={`oc-card ${toneClass}`}
      data-testid={isVerdict ? "verdict-card" : "inline-run-card"}
    >
      <div className="stack" style={{ gap: 6 }}>
        <div className="oc-card__head">
          <strong className="oc-card__title">
            {isVerdict ? "Kết luận độc lập từ Verify" : "Lượt chạy QA (RunCoordinator)"}
          </strong>
          {isVerdict && verdict ? (
            <span className={`badge ${passed ? "badge--passed" : "badge--danger"} mono`}>
              {verdict.toUpperCase()}
            </span>
          ) : status ? (
            <span className="badge mono">{status}</span>
          ) : null}
        </div>
        {part.text ? <p style={{ margin: 0 }}>{part.text}</p> : null}
        {runId ? (
          <div className="row" style={{ gap: 8, fontSize: "12.5px" }}>
            <span className="mono muted">Run {runId.slice(0, 8)}</span>
            <Link
              to="/w/$workspaceId/runs/$runId"
              params={{ workspaceId, runId }}
              className="oc-table-action"
            >
              Xem báo cáo chi tiết
            </Link>
            <Link
              to="/w/$workspaceId/live/$runId"
              params={{ workspaceId, runId }}
              className="oc-table-action"
            >
              Mở Live Browser
            </Link>
          </div>
        ) : null}
      </div>
    </div>
  );
}
