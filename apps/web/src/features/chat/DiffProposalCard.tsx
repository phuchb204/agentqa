import { useState } from "react";

import { useSubmissionLock } from "../../app/use-submission-lock";
import { ApiClientError } from "../../api/client";
import type { ChatMessagePart } from "../../api/types";

export function DiffProposalCard({
  part,
  initiallyApplied = false,
  onApply,
}: {
  part: ChatMessagePart;
  initiallyApplied?: boolean;
  onApply: (
    kind: string,
    payload: Record<string, unknown>,
    expectedEditVersion: number | null,
  ) => Promise<void>;
}) {
  const applyLock = useSubmissionLock();
  const [applying, setApplying] = useState(false);
  const [statusMessage, setStatusMessage] = useState<string | null>(null);
  const [applied, setApplied] = useState(initiallyApplied);

  const data = part.data ?? {};
  const kind = String(data.kind ?? "case_patch");
  const diff = typeof data.diff === "string" ? data.diff : "";
  const logicalKey = typeof data.logical_key === "string" ? data.logical_key : null;
  const expectedVersion =
    typeof data.expected_edit_version === "number" ? data.expected_edit_version : null;

  async function handleApply() {
    if (applied || !applyLock.acquire()) return;
    setApplying(true);
    setStatusMessage(null);
    try {
      await onApply(kind, data, expectedVersion);
      setApplied(true);
      setStatusMessage(
        kind === "authoring_create"
          ? "Mở Ca kiểm thử để xem và chốt phiên bản."
          : "Đã áp dụng thay đổi thành công.",
      );
    } catch (error) {
      if (error instanceof ApiClientError && error.status === 412) {
        setStatusMessage("Xung đột phiên bản (If-Match 412): bản nháp đã bị thay đổi trước đó.");
      } else {
        setStatusMessage(
          error instanceof ApiClientError ? error.message : "Không thể áp dụng đề xuất.",
        );
      }
    } finally {
      applyLock.release();
      setApplying(false);
    }
  }

  return (
    <div className="oc-card oc-card--success" data-testid="diff-proposal-card">
      <div className="stack">
        <div className="oc-card__head">
          <div className="row" style={{ gap: 6 }}>
            <strong className="oc-card__title">
              {kind === "authoring_create"
                ? "Đề xuất ca kiểm thử mới"
                : `Đề xuất thay đổi (${kind})`}
            </strong>
            {logicalKey ? <span className="mono muted">Mã {logicalKey}</span> : null}
          </div>
          {kind !== "authoring_create" && expectedVersion !== null ? (
            <span className="badge mono">If-Match: v{expectedVersion}</span>
          ) : null}
        </div>
        {part.text ? <p style={{ margin: 0 }}>{part.text}</p> : null}
        {diff ? <pre className="mono oc-card__pre">{diff}</pre> : null}
        <div className="row">
          <button
            type="button"
            data-variant="primary"
            data-testid="apply-proposal-button"
            disabled={applying || applied}
            onClick={() => void handleApply()}
          >
            {kind === "authoring_create"
              ? applied
                ? "Đã lưu bản nháp"
                : applying
                  ? "Đang lưu…"
                  : "Lưu bản nháp"
              : applied
                ? "Đã áp dụng"
                : applying
                  ? "Đang áp dụng…"
                  : "Áp dụng thay đổi"}
          </button>
          {statusMessage ? (
            <span role="status" className="muted" style={{ fontSize: "12.5px" }}>
              {statusMessage}
            </span>
          ) : null}
        </div>
      </div>
    </div>
  );
}
