import type { ContextWindowMeter } from "../../api/types";

export function ContextMeter({
  meter,
  compacting,
  onCompact,
}: {
  meter: ContextWindowMeter | null | undefined;
  compacting?: boolean;
  onCompact?: () => void;
}) {
  if (!meter) {
    return null;
  }
  const pct = Math.min(100, Math.max(0, Math.round(meter.used_pct)));
  const high = pct >= meter.threshold_pct;

  return (
    <div
      className="row"
      data-testid="context-meter"
      data-high={high ? "true" : "false"}
      style={{ alignItems: "center", gap: 8, fontSize: "0.82rem" }}
    >
      <span className="muted" title={`${meter.used_tokens} / ${meter.context_window} tokens`}>
        Ngữ cảnh: <strong>{pct}%</strong>
      </span>
      <div
        style={{
          width: 64,
          height: 6,
          borderRadius: 999,
          background: "var(--surface-muted, rgba(128,128,128,0.2))",
          overflow: "hidden",
        }}
        aria-hidden="true"
      >
        <div
          style={{
            width: `${pct}%`,
            height: "100%",
            background: high ? "var(--danger, #ef4444)" : "var(--accent, #3b82f6)",
          }}
        />
      </div>
      {onCompact ? (
        <button
          type="button"
          data-variant="ghost"
          data-testid="compact-button"
          disabled={compacting}
          onClick={onCompact}
          style={{ padding: "2px 8px", fontSize: "0.78rem" }}
        >
          {compacting ? "Đang nén…" : "/compact"}
        </button>
      ) : null}
    </div>
  );
}
