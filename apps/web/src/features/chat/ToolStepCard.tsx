import { useState } from "react";

import { useApi } from "../../api/context";
import type { ChatMessagePart } from "../../api/types";

function formatInlineArgs(args: unknown): string {
  if (!args || typeof args !== "object") {
    return "";
  }
  const entries = Object.entries(args as Record<string, unknown>).filter(
    ([, value]) => value !== undefined && value !== null && value !== "",
  );
  if (entries.length === 0) {
    return "";
  }
  const formatted = entries
    .slice(0, 3)
    .map(([key, val]) => {
      const rendered = typeof val === "string" ? val : JSON.stringify(val);
      const shortVal = rendered.length > 48 ? `${rendered.slice(0, 45)}…` : rendered;
      return `${key}=${shortVal}`;
    })
    .join(", ");
  return `[${formatted}]`;
}

function toolVerb(toolName: string): string {
  if (toolName === "browser_decide_action") return "Phân loại";
  if (toolName.startsWith("browser_")) return "Trình duyệt";
  if (toolName.startsWith("propose_")) return "Đề xuất";
  if (toolName.startsWith("start_") || toolName === "cancel_active_run") return "Thực thi";
  if (toolName === "load_skill") return "Skill";
  if (toolName.startsWith("get_") || toolName.startsWith("list_") || toolName.startsWith("read_")) {
    return "Đọc";
  }
  if (toolName === "compare_runs") return "So sánh";
  if (toolName.startsWith("mcp.")) return "MCP";
  return "Thực thi";
}

function countLines(text: string): number {
  const trimmed = text.trim();
  if (!trimmed) return 0;
  return trimmed.split(/\r?\n/).length;
}

export function ToolStepCard({
  workspaceId,
  part,
  resultPart,
}: {
  workspaceId: string;
  part: ChatMessagePart;
  resultPart?: ChatMessagePart | null;
}) {
  const api = useApi();
  const [expanded, setExpanded] = useState(false);
  const callData = part.data ?? {};
  const resData = resultPart?.data ?? (part.type === "tool_result" ? callData : undefined);
  const toolName = String(
    callData.tool_name ?? callData.name ?? resData?.tool_name ?? resData?.name ?? "tool",
  );
  const isResultOnly = part.type === "tool_result";
  const hasResult = isResultOnly || Boolean(resultPart);
  const ok = (resData ?? callData).ok !== false && callData.status !== "denied";
  const truncated = Boolean((resData ?? callData).truncated);
  const rawArtifactId = (resData ?? callData).artifact_id;
  const artifactId = typeof rawArtifactId === "string" ? rawArtifactId : null;
  const args = !isResultOnly ? callData.arguments : undefined;
  const inlineArgs = formatInlineArgs(args);
  const outputText = isResultOnly
    ? (part.text ?? (typeof callData.preview === "string" ? callData.preview : ""))
    : (resultPart?.text ?? (typeof resData?.preview === "string" ? resData.preview : ""));
  const outputLines = countLines(outputText);

  const hasDetails = Boolean(
    args !== undefined || outputText || part.text || (truncated && artifactId),
  );

  return (
    <div
      className={`oc-basic-tool ${ok ? "" : "oc-basic-tool--error"}`}
      data-open={expanded ? "true" : "false"}
      data-testid="tool-step-card"
    >
      <button
        type="button"
        data-variant="ghost"
        className="oc-basic-tool__trigger"
        aria-expanded={expanded}
        disabled={!hasDetails}
        onClick={() => {
          if (hasDetails) {
            setExpanded((prev) => !prev);
          }
        }}
      >
        <span className="oc-basic-tool__verb">{toolVerb(toolName)}</span>
        <span className={`oc-basic-tool__title mono${!hasResult ? " oc-shimmer" : ""}`}>
          {toolName}
        </span>
        {inlineArgs ? <span className="oc-basic-tool__subtitle mono">{inlineArgs}</span> : null}
        {outputLines > 0 && !expanded ? (
          <span className="oc-basic-tool__meta">Kết quả gồm {outputLines} dòng</span>
        ) : null}
        {!ok ? <span className="oc-basic-tool__error-tag">Lỗi</span> : null}
        {hasDetails ? (
          <span className="oc-basic-tool__arrow" aria-hidden="true">
            {expanded ? "▾" : "▸"}
          </span>
        ) : null}
      </button>
      {expanded && hasDetails ? (
        <div className="oc-basic-tool__body stack">
          {args !== undefined && Object.keys(args as Record<string, unknown>).length > 0 ? (
            <div className="stack" style={{ gap: 4 }}>
              <span className="oc-card__section-label">Tham số</span>
              <pre className="mono oc-card__pre">{JSON.stringify(args, null, 2)}</pre>
            </div>
          ) : null}
          {outputText ? (
            <div className="stack" style={{ gap: 4 }}>
              <span className="oc-card__section-label">Đầu ra ({outputLines} dòng)</span>
              <pre className="mono oc-card__pre">{outputText}</pre>
            </div>
          ) : null}
          {args === undefined && !outputText && part.text ? (
            <pre className="mono oc-card__pre">{part.text}</pre>
          ) : null}
          {truncated && artifactId ? (
            <div className="row" style={{ alignItems: "center", gap: 8 }}>
              <span className="muted" style={{ fontSize: "12px" }}>
                Đầu ra vượt 8KB đã lưu sang Artifact:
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
