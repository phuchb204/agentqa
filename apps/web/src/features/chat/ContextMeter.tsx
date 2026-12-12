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
  const pct = Math.min(100, Math.max(0, Math.round(meter.usage_pct)));
  const high = pct >= meter.threshold_pct;

  return (
    <div
      className="oc-context-meter"
      data-testid="context-meter"
      data-high={high ? "true" : "false"}
      title={`${meter.tokens_used.toLocaleString()} / ${meter.tokens_limit.toLocaleString()} tokens`}
    >
      <div className="oc-context-meter__bar" aria-hidden="true">
        <div className="oc-context-meter__fill" style={{ width: `${pct}%` }} />
      </div>
      <span className="mono oc-context-meter__pct">{pct}%</span>
      {onCompact ? (
        <button
          type="button"
          data-variant="ghost"
          className="oc-context-meter__compact"
          data-testid="compact-button"
          disabled={compacting}
          onClick={onCompact}
          title="Nén ngữ cảnh phiên chat"
        >
          {compacting ? "Đang nén…" : "/compact"}
        </button>
      ) : null}
    </div>
  );
}
