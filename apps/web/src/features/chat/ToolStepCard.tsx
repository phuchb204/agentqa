import { useState } from "react";

import { useApi } from "../../api/context";
import type { ChatMessagePart } from "../../api/types";

export function ToolStepCard({
  workspaceId,
  part,
}: {
  workspaceId: string;
  part: ChatMessagePart;
}) {
  const api = useApi();
  const [expanded, setExpanded] = useState(false);
  const data = part.data ?? {};
  const toolName = String(data.tool_name ?? data.name ?? "tool");
  const isResult = part.type === "tool_result";
  const ok = data.ok !== false;
  const truncated = Boolean(data.truncated);
  const artifactId = typeof data.artifact_id === "string" ? data.artifact_id : null;

  return (
    <div
      className="panel"
      data-testid="tool-step-card"
      style={{
        padding: "8px 12px",
        borderLeft: `3px solid ${ok ? "var(--accent, #3b82f6)" : "var(--danger, #ef4444)"}`,
      }}
    >
      <div className="row" style={{ justifyContent: "space-between", alignItems: "center" }}>
        <button
          type="button"
          data-variant="ghost"
          aria-expanded={expanded}
          onClick={() => setExpanded((prev) => !prev)}
          style={{ padding: 0, textAlign: "left", fontWeight: 600 }}
        >
          {expanded ? "▾" : "▸"} {isResult ? "Kết quả" : "Gọi công cụ"}:{" "}
          <span className="mono">{toolName}</span>
        </button>
        <span className="muted" style={{ fontSize: "0.78rem" }}>
          {isResult ? (ok ? "Thành công" : "Thất bại") : "Đang thực thi"}
        </span>
      </div>
      {expanded ? (
        <div className="stack" style={{ marginTop: 8, gap: 6 }}>
          {part.text ? (
            <pre
              className="mono"
              style={{
                margin: 0,
                padding: 8,
                fontSize: "0.8rem",
                overflowX: "auto",
                whiteSpace: "pre-wrap",
                background: "var(--surface-muted, rgba(128,128,128,0.1))",
                borderRadius: 6,
              }}
            >
              {part.text}
            </pre>
          ) : null}
          {!isResult && data.arguments ? (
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
              {JSON.stringify(data.arguments, null, 2)}
            </pre>
          ) : null}
          {truncated && artifactId ? (
            <div className="row" style={{ alignItems: "center", gap: 8 }}>
              <span className="muted" style={{ fontSize: "0.8rem" }}>
                Đầu ra vượt 8KB đã được lưu sang Artifact:
              </span>
              <a
                href={api.artifactContentUrl(workspaceId, artifactId)}
                target="_blank"
                rel="noreferrer"
                data-testid="tool-artifact-link"
              >
                Mở toàn bộ artifact ({artifactId.slice(0, 8)})
              </a>
            </div>
          ) : null}
        </div>
      ) : null}
    </div>
  );
}
