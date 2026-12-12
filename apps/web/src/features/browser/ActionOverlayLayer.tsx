import type { ActionOverlayData, OverlayStatus, PickedElementData } from "./useBrowserStream";

const STATUS_COLORS: Record<OverlayStatus, string> = {
  targeting: "#3b82f6",
  acting: "#2563eb",
  healing: "#f59e0b",
  passed: "#22c55e",
  failed: "#ef4444",
};

export function ActionOverlayLayer({
  viewport,
  overlay,
  pickedElement,
}: {
  viewport: { width: number; height: number };
  overlay: ActionOverlayData | null;
  pickedElement: PickedElementData | null;
}) {
  const width = viewport.width > 0 ? viewport.width : 1280;
  const height = viewport.height > 0 ? viewport.height : 720;

  if (!overlay && !pickedElement) {
    return null;
  }

  const color = overlay ? STATUS_COLORS[overlay.status] : "#3b82f6";

  return (
    <svg
      data-testid="browser-action-overlay"
      viewBox={`0 0 ${width} ${height}`}
      preserveAspectRatio="none"
      style={{
        position: "absolute",
        inset: 0,
        width: "100%",
        height: "100%",
        pointerEvents: "none",
      }}
      aria-hidden="true"
    >
      {overlay?.target_box ? (
        <g data-testid="overlay-target-box" data-status={overlay.status}>
          <rect
            x={overlay.target_box.x}
            y={overlay.target_box.y}
            width={Math.max(4, overlay.target_box.w)}
            height={Math.max(4, overlay.target_box.h)}
            fill={`${color}22`}
            stroke={color}
            strokeWidth={2.5}
            rx={4}
          />
          {overlay.label ? (
            <g
              transform={`translate(${overlay.target_box.x}, ${Math.max(22, overlay.target_box.y - 6)})`}
            >
              <rect
                x={0}
                y={-18}
                width={Math.min(340, Math.max(76, overlay.label.length * 7.2 + 16))}
                height={20}
                rx={4}
                fill={color}
              />
              <text
                x={8}
                y={-4}
                fill="#ffffff"
                fontSize={12}
                fontFamily="monospace"
                data-testid="overlay-label"
              >
                {overlay.label}
              </text>
            </g>
          ) : null}
        </g>
      ) : null}

      {overlay ? (
        <g
          data-testid="overlay-cursor"
          className="oc-agent-cursor"
          style={{
            transform: `translate(${overlay.cursor.x}px, ${overlay.cursor.y}px)`,
            transition: "transform 220ms cubic-bezier(0.22, 1, 0.36, 1)",
          }}
        >
          {overlay.status === "acting" ? (
            <>
              <circle
                cx={0}
                cy={0}
                r={14}
                fill={`${color}33`}
                stroke={color}
                strokeWidth={2}
                className="oc-cursor-ripple"
              />
              <circle cx={0} cy={0} r={5} fill={color} opacity={0.85} />
            </>
          ) : null}
          {overlay.status === "targeting" ? (
            <circle
              cx={0}
              cy={0}
              r={10}
              fill="none"
              stroke={color}
              strokeWidth={1.6}
              opacity={0.6}
            />
          ) : null}
          <polygon
            points="0,0 0,19 5,15 9,22 12,20 8,13 15,13"
            fill={color}
            stroke="#ffffff"
            strokeWidth={1.4}
          />
          <g transform="translate(15, 16)">
            <rect x={0} y={0} width={44} height={17} rx={4} fill={color} />
            <text
              x={22}
              y={12}
              textAnchor="middle"
              fill="#ffffff"
              fontSize={10}
              fontWeight={600}
              fontFamily="system-ui, sans-serif"
            >
              Agent
            </text>
          </g>
        </g>
      ) : null}

      {pickedElement ? (
        <g data-testid="overlay-picked-box">
          <rect
            x={pickedElement.box.x}
            y={pickedElement.box.y}
            width={Math.max(4, pickedElement.box.w)}
            height={Math.max(4, pickedElement.box.h)}
            fill="rgba(168, 85, 247, 0.16)"
            stroke="#a855f7"
            strokeWidth={2.5}
            strokeDasharray="6 3"
            rx={4}
          />
        </g>
      ) : null}
    </svg>
  );
}
