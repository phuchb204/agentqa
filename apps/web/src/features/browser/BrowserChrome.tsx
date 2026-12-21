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
      className="oc-browser-chrome"
      data-testid="browser-chrome"
      data-compact={compact ? "true" : "false"}
    >
      {tabs.length > 0 ? (
        <div className="oc-browser-chrome__tabs" data-testid="browser-tabs">
          {tabs.map((tab) => (
            <button
              key={tab.tab_id}
              type="button"
              data-variant="ghost"
              className="oc-browser-chrome__tab"
              data-active={tab.tab_id === activeTabId ? "true" : "false"}
              disabled={!navEnabled}
              onClick={() => onNavigate("switch_tab", { tab_id: tab.tab_id })}
            >
              {tab.title || tab.url || tab.tab_id}
            </button>
          ))}
        </div>
      ) : null}

      <div className="oc-browser-chrome__bar">
        <div className="oc-browser-chrome__nav">
          <button
            type="button"
            className="v2-icon-btn"
            aria-label="Quay lại"
            disabled={!navEnabled}
            onClick={() => onNavigate("back")}
          >
            ←
          </button>
          <button
            type="button"
            className="v2-icon-btn"
            aria-label="Đi tiếp"
            disabled={!navEnabled}
            onClick={() => onNavigate("forward")}
          >
            →
          </button>
          <button
            type="button"
            className="v2-icon-btn"
            aria-label="Tải lại"
            disabled={!navEnabled}
            onClick={() => onNavigate("reload")}
          >
            ↻
          </button>
        </div>

        <form onSubmit={handleUrlSubmit} className="oc-browser-chrome__url-form">
          <input
            type="text"
            aria-label="Thanh địa chỉ trình duyệt"
            data-testid="browser-url-bar"
            value={urlInput}
            readOnly={!navEnabled}
            onChange={(event) => setUrlInput(event.target.value)}
            placeholder="about:blank"
            className="mono oc-browser-chrome__url"
          />
        </form>

        <div className="oc-browser-chrome__view-actions">
          <button
            type="button"
            data-variant="ghost"
            className="oc-browser-chrome__mini-btn"
            data-testid="browser-fit-toggle"
            onClick={onToggleFitMode}
          >
            {fitMode === "fit" ? "Fit" : "100%"}
          </button>
          <button
            type="button"
            data-variant="ghost"
            className="oc-browser-chrome__mini-btn"
            data-testid="browser-fullscreen-toggle"
            onClick={onToggleFullscreen}
          >
            {isFullscreen ? "Thu gọn" : "Toàn màn hình"}
          </button>
        </div>
      </div>

      <div className="oc-browser-chrome__controls">
        {controlState.paused ? (
          <button
            type="button"
            className="oc-browser-chrome__ctrl-btn"
            data-testid="browser-resume-btn"
            disabled={!interactiveAllowed}
            onClick={() => onControl("resume")}
          >
            Resume
          </button>
        ) : (
          <button
            type="button"
            className="oc-browser-chrome__ctrl-btn"
            data-testid="browser-pause-btn"
            disabled={!interactiveAllowed}
            onClick={() => onControl("pause")}
          >
            Pause
          </button>
        )}

        <button
          type="button"
          className="oc-browser-chrome__ctrl-btn"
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
            className="oc-browser-chrome__ctrl-btn"
            data-testid="browser-release-control-btn"
            disabled={!interactiveAllowed}
            onClick={() => onControl("release_control")}
          >
            Trả quyền Agent
          </button>
        ) : (
          <button
            type="button"
            className="oc-browser-chrome__ctrl-btn"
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
          className="oc-browser-chrome__ctrl-btn"
          data-testid="browser-element-picker-btn"
          disabled={!interactiveAllowed}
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
            Chỉ đọc (nghiên cứu RQ1 đến RQ3)
          </span>
        ) : null}
      </div>
    </div>
  );
}
