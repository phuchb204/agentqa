import { useEffect, useState, type FormEvent } from "react";

import type { BrowserControlState, BrowserTabInfo } from "./useBrowserStream";

export function BrowserChrome({
  url,
  tabs,
  activeTabId,
  controlState,
  canControl,
  pickerEnabled,
  fitMode,
  isFullscreen,
  compact,
  onNavigate,
  onControl,
  onTogglePicker,
  onToggleFitMode,
  onToggleFullscreen,
}: {
  url: string;
  tabs: BrowserTabInfo[];
  activeTabId: string;
  controlState: BrowserControlState;
  canControl: boolean;
  pickerEnabled: boolean;
  fitMode: "fit" | "actual";
  isFullscreen: boolean;
  compact?: boolean;
  onNavigate: (
    op: "goto" | "back" | "forward" | "reload" | "switch_tab",
    options?: { url?: string; tab_id?: string },
  ) => void;
  onControl: (op: "pause" | "resume" | "step" | "take_control" | "release_control") => void;
  onTogglePicker: () => void;
  onToggleFitMode: () => void;
  onToggleFullscreen: () => void;
}) {
  const [urlInput, setUrlInput] = useState(url);

  useEffect(() => {
    setUrlInput(url);
  }, [url]);

  const readOnlyReason = controlState.read_only_reason;
  const interactiveAllowed = canControl && readOnlyReason === null;
  const navEnabled = interactiveAllowed && controlState.takeover_active;

  function handleUrlSubmit(event: FormEvent) {
    event.preventDefault();
    if (!navEnabled || !urlInput.trim()) {
      return;
    }
    onNavigate("goto", { url: urlInput.trim() });
  }

  return (
    <div
      className="stack"
      data-testid="browser-chrome"
      style={{
        gap: 6,
        padding: compact ? "6px 8px" : "8px 10px",
        borderBottom: "1px solid var(--border-subtle, rgba(255,255,255,0.08))",
        background: "var(--bg-layer-01, #1d1d1d)",
      }}
    >
      {tabs.length > 0 ? (
        <div
          className="row"
          data-testid="browser-tabs"
          style={{ gap: 4, flexWrap: "wrap", fontSize: "0.75rem" }}
        >
          {tabs.map((tab) => (
            <button
              key={tab.tab_id}
              type="button"
              data-variant={tab.tab_id === activeTabId ? "primary" : "ghost"}
              disabled={!navEnabled}
              onClick={() => onNavigate("switch_tab", { tab_id: tab.tab_id })}
              style={{ padding: "2px 8px", fontSize: "0.75rem" }}
            >
              {tab.title || tab.url || tab.tab_id}
            </button>
          ))}
        </div>
      ) : null}

      <div className="row" style={{ gap: 6, flexWrap: "wrap", alignItems: "center" }}>
        <button
          type="button"
          data-variant="ghost"
          aria-label="Quay lại"
          disabled={!navEnabled}
          onClick={() => onNavigate("back")}
        >
          ←
        </button>
        <button
          type="button"
          data-variant="ghost"
          aria-label="Đi tiếp"
          disabled={!navEnabled}
          onClick={() => onNavigate("forward")}
        >
          →
        </button>
        <button
          type="button"
          data-variant="ghost"
          aria-label="Tải lại"
          disabled={!navEnabled}
          onClick={() => onNavigate("reload")}
        >
          ↻
        </button>

        <form onSubmit={handleUrlSubmit} style={{ flex: 1, minWidth: 120 }}>
          <input
            type="text"
            aria-label="Thanh địa chỉ trình duyệt"
            data-testid="browser-url-bar"
            value={urlInput}
            readOnly={!navEnabled}
            onChange={(event) => setUrlInput(event.target.value)}
            placeholder="about:blank"
            className="mono"
            style={{ width: "100%", fontSize: "0.78rem", padding: "4px 8px" }}
          />
        </form>

        <button
          type="button"
          data-variant="ghost"
          data-testid="browser-fit-toggle"
          onClick={onToggleFitMode}
          style={{ fontSize: "0.75rem" }}
        >
          {fitMode === "fit" ? "Fit" : "100%"}
        </button>
        <button
          type="button"
          data-variant="ghost"
          data-testid="browser-fullscreen-toggle"
          onClick={onToggleFullscreen}
          style={{ fontSize: "0.75rem" }}
        >
          {isFullscreen ? "Thu gọn" : "Toàn màn hình"}
        </button>
      </div>

      <div className="row" style={{ gap: 6, flexWrap: "wrap", alignItems: "center" }}>
        {controlState.paused ? (
          <button
            type="button"
            data-testid="browser-resume-btn"
            disabled={!interactiveAllowed}
            onClick={() => onControl("resume")}
          >
            Resume
          </button>
        ) : (
          <button
            type="button"
            data-testid="browser-pause-btn"
            disabled={!interactiveAllowed}
            onClick={() => onControl("pause")}
          >
            Pause
          </button>
        )}

        <button
          type="button"
          data-testid="browser-step-btn"
          disabled={!interactiveAllowed}
          onClick={() => onControl("step")}
        >
          Step
        </button>

        {controlState.takeover_active ? (
          <button
            type="button"
            data-variant="primary"
            data-testid="browser-release-control-btn"
            disabled={!interactiveAllowed}
            onClick={() => onControl("release_control")}
          >
            Trả quyền Agent
          </button>
        ) : (
          <button
            type="button"
            data-testid="browser-take-control-btn"
            disabled={!interactiveAllowed}
            onClick={() => onControl("take_control")}
          >
            Take Control
          </button>
        )}

        <button
          type="button"
          data-variant={pickerEnabled ? "primary" : "ghost"}
          data-testid="browser-element-picker-btn"
          onClick={onTogglePicker}
        >
          {pickerEnabled ? "Đang chấm phần tử" : "Element Picker"}
        </button>

        {controlState.tainted_by_human ? (
          <span className="badge badge--warning" data-testid="human-intervention-badge">
            human_intervention
          </span>
        ) : null}

        {readOnlyReason === "research_run" ? (
          <span className="badge" data-testid="research-readonly-badge">
            Chỉ đọc (Research RQ1–RQ3)
          </span>
        ) : null}
      </div>
    </div>
  );
}
