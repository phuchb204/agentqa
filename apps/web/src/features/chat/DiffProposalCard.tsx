import { useState } from "react";

import { ApiClientError } from "../../api/client";
import type { ChatMessagePart } from "../../api/types";

export function DiffProposalCard({
  part,
  onApply,
}: {
  part: ChatMessagePart;
  onApply: (
    kind: string,
    payload: Record<string, unknown>,
    expectedEditVersion: number | null,
  ) => Promise<void>;
}) {
  const [applying, setApplying] = useState(false);
  const [statusMessage, setStatusMessage] = useState<string | null>(null);
  const [applied, setApplied] = useState(false);

  const data = part.data ?? {};
  const kind = String(data.kind ?? "case_patch");
  const diff = typeof data.diff === "string" ? data.diff : "";
  const logicalKey = typeof data.logical_key === "string" ? data.logical_key : null;
  const expectedVersion =
    typeof data.expected_edit_version === "number" ? data.expected_edit_version : null;

  async function handleApply() {
    setApplying(true);
    setStatusMessage(null);
    try {
      await onApply(kind, data, expectedVersion);
      setApplied(true);
      setStatusMessage("Đã áp dụng thay đổi thành công.");
    } catch (error) {
      if (error instanceof ApiClientError && error.status === 412) {
        setStatusMessage("Xung đột phiên bản (If-Match 412): bản nháp đã bị thay đổi trước đó.");
      } else {
        setStatusMessage(
          error instanceof ApiClientError ? error.message : "Không thể áp dụng đề xuất.",
        );
      }
    } finally {
      setApplying(false);
    }
  }

  return (
    <div
      className="panel"
      data-testid="diff-proposal-card"
      style={{ padding: 12, borderLeft: "3px solid var(--success, #22c55e)" }}
    >
      <div className="stack" style={{ gap: 8 }}>
        <div className="row" style={{ justifyContent: "space-between", alignItems: "center" }}>
          <div>
            <strong>Đề xuất thay đổi ({kind})</strong>
            {logicalKey ? <span className="mono muted"> · {logicalKey}</span> : null}
          </div>
          {expectedVersion !== null ? (
            <span className="muted mono" style={{ fontSize: "0.78rem" }}>
              If-Match: v{expectedVersion}
            </span>
          ) : null}
        </div>
        {part.text ? <p style={{ margin: 0 }}>{part.text}</p> : null}
        {diff ? (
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
            {diff}
          </pre>
        ) : null}
        <div className="row" style={{ alignItems: "center", gap: 10 }}>
          <button
            type="button"
            data-variant="primary"
            data-testid="apply-proposal-button"
            disabled={applying || applied}
            onClick={() => void handleApply()}
          >
            {applied ? "Đã áp dụng" : applying ? "Đang áp dụng…" : "Áp dụng thay đổi"}
          </button>
          {statusMessage ? (
            <span role="status" className="muted" style={{ fontSize: "0.82rem" }}>
              {statusMessage}
            </span>
          ) : null}
        </div>
      </div>
    </div>
  );
}
