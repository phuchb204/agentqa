import * as DropdownMenu from "@radix-ui/react-dropdown-menu";
import {
  useEffect,
  useRef,
  useState,
  type FormEvent,
  type KeyboardEvent,
  type MouseEvent,
  type WheelEvent,
} from "react";

import {
  GlobeIcon,
  InspectElementIcon,
  MoreHorizontalIcon,
  PlusIcon,
} from "../../components/Icons";
import { ActionOverlayLayer } from "./ActionOverlayLayer";
import { ElementPickerBar } from "./ElementPickerBar";
import {
  mapPointerToViewport,
  type BrowserSocketFactory,
  type TargetDescriptorData,
} from "./useBrowserStream";
import { useEmbeddedBrowser } from "./useEmbeddedBrowser";

export function EmbeddedBrowserPane({
  workspaceId,
  socketFactory,
  onInsertToChat,
  onInsertToCase,
  onAttachLiveRun,
}: {
  workspaceId: string;
  socketFactory?: BrowserSocketFactory;
  onInsertToChat?: (snippet: string, descriptor?: TargetDescriptorData) => void;
  onInsertToCase?: (descriptor: TargetDescriptorData) => void;
  onAttachLiveRun?: () => void;
}) {
  const {
    connected,
    status,
    frame,
    overlay,
    hoverElement,
    pickedElement,
    errorMessage,
    navigate,
    sendInput,
    inspectHover,
    inspectPick,
    clearHover,
    clearPicked,
    reconnect,
  } = useEmbeddedBrowser({ workspaceId, socketFactory });

  const [urlInput, setUrlInput] = useState("");
  const [inspectMode, setInspectMode] = useState(false);
  const [fitMode, setFitMode] = useState<"fit" | "actual">("fit");
  const stageRef = useRef<HTMLDivElement | null>(null);
  const canvasRef = useRef<HTMLCanvasElement | null>(null);
  const drawSeqRef = useRef(0);
  const hoverTimerRef = useRef<ReturnType<typeof setTimeout> | null>(null);
  const moveTimerRef = useRef<ReturnType<typeof setTimeout> | null>(null);
  const wheelTimerRef = useRef<ReturnType<typeof setTimeout> | null>(null);
  const pendingCoordsRef = useRef<{ x: number; y: number } | null>(null);
  const lastSentMoveRef = useRef<{ x: number; y: number } | null>(null);
  const pendingWheelRef = useRef<{ dx: number; dy: number }>({ dx: 0, dy: 0 });

  useEffect(() => {
    if (frame?.url) {
      setUrlInput(frame.url === "about:blank" ? "" : frame.url);
    }
  }, [frame?.url]);

  useEffect(() => {
    return () => {
      if (hoverTimerRef.current !== null) clearTimeout(hoverTimerRef.current);
      if (moveTimerRef.current !== null) clearTimeout(moveTimerRef.current);
      if (wheelTimerRef.current !== null) clearTimeout(wheelTimerRef.current);
    };
  }, []);

  const viewport = frame?.viewport ?? { width: 1280, height: 800 };
  const tabs = frame?.tabs ?? [
    { tab_id: "tab-0", url: "about:blank", title: "Tab mới", active: true },
  ];
  const activeTabId = frame?.active_tab_id ?? "tab-0";
  const isBlank = !frame || frame.url === "about:blank";

  useEffect(() => {
    if (!frame || !frame.data_b64 || isBlank) {
      return;
    }
    const seq = ++drawSeqRef.current;
    const img = new Image();
    img.onload = () => {
      if (seq < drawSeqRef.current) {
        return;
      }
      const canvas = canvasRef.current;
      if (!canvas) {
        return;
      }
      const targetW = viewport.width > 0 ? viewport.width : img.naturalWidth || 1280;
      const targetH = viewport.height > 0 ? viewport.height : img.naturalHeight || 800;
      if (canvas.width !== targetW || canvas.height !== targetH) {
        canvas.width = targetW;
        canvas.height = targetH;
      }
      const ctx = canvas.getContext("2d");
      if (ctx) {
        ctx.drawImage(img, 0, 0, targetW, targetH);
      }
    };
    img.src = `data:${frame.media_type};base64,${frame.data_b64}`;
  }, [frame, isBlank, viewport.height, viewport.width]);

  function toViewportCoords(event: MouseEvent<HTMLDivElement>) {
    const rect = stageRef.current?.getBoundingClientRect() ?? {
      left: 0,
      top: 0,
      width: viewport.width,
      height: viewport.height,
    };
    return mapPointerToViewport(event.clientX, event.clientY, rect, viewport);
  }

  function handleUrlSubmit(event: FormEvent) {
    event.preventDefault();
    const target = urlInput.trim();
    if (!target) return;
    navigate("goto", { url: target });
  }

  function handleMouseDown(event: MouseEvent<HTMLDivElement>) {
    const coords = toViewportCoords(event);
    if (inspectMode) {
      inspectPick(coords.x, coords.y);
      return;
    }
    stageRef.current?.focus();
    const button = event.button === 2 ? "right" : event.button === 1 ? "middle" : "left";
    sendInput({ kind: "mouse_down", x: coords.x, y: coords.y, button });
  }

  function handleMouseUp(event: MouseEvent<HTMLDivElement>) {
    if (inspectMode) return;
    const coords = toViewportCoords(event);
    const button = event.button === 2 ? "right" : event.button === 1 ? "middle" : "left";
    sendInput({ kind: "mouse_up", x: coords.x, y: coords.y, button });
  }

  function handleMouseMove(event: MouseEvent<HTMLDivElement>) {
    const coords = toViewportCoords(event);
    pendingCoordsRef.current = coords;
    if (inspectMode) {
      if (hoverTimerRef.current !== null) return;
      hoverTimerRef.current = setTimeout(() => {
        hoverTimerRef.current = null;
        if (pendingCoordsRef.current) {
          inspectHover(pendingCoordsRef.current.x, pendingCoordsRef.current.y);
        }
      }, 60);
      return;
    }
    const prev = lastSentMoveRef.current;
    if (prev && Math.hypot(coords.x - prev.x, coords.y - prev.y) < 3) {
      return;
    }
    if (moveTimerRef.current !== null) return;
    moveTimerRef.current = setTimeout(() => {
      moveTimerRef.current = null;
      const latest = pendingCoordsRef.current;
      if (latest) {
        lastSentMoveRef.current = latest;
        sendInput({
          kind: "mouse_move",
          x: latest.x,
          y: latest.y,
        });
      }
    }, 45);
  }

  function handleWheel(event: WheelEvent<HTMLDivElement>) {
    if (inspectMode) return;
    pendingWheelRef.current.dx += event.deltaX;
    pendingWheelRef.current.dy += event.deltaY;
    if (wheelTimerRef.current !== null) return;
    wheelTimerRef.current = setTimeout(() => {
      wheelTimerRef.current = null;
      const { dx, dy } = pendingWheelRef.current;
      pendingWheelRef.current = { dx: 0, dy: 0 };
      if (dx !== 0 || dy !== 0) {
        sendInput({ kind: "wheel", delta_x: dx, delta_y: dy });
      }
    }, 40);
  }

  function handleKeyDown(event: KeyboardEvent<HTMLDivElement>) {
    if (inspectMode) {
      if (event.key === "Escape") {
        setInspectMode(false);
        clearHover();
      }
      return;
    }
    event.preventDefault();
    sendInput({ kind: "key_down", key: event.key });
  }

  function handleKeyUp(event: KeyboardEvent<HTMLDivElement>) {
    if (inspectMode) return;
    event.preventDefault();
    sendInput({ kind: "key_up", key: event.key });
  }

  const hoverBox = hoverElement?.box;
  const tooltipBelow = hoverBox ? hoverBox.y < viewport.height * 0.28 : false;

  return (
    <div className="oc-embedded-browser" data-testid="embedded-browser-pane">
      <div className="oc-embedded-browser__tabs">
        {tabs.map((tab) => (
          <div
            key={tab.tab_id}
            className="oc-embedded-browser__tab"
            data-active={tab.tab_id === activeTabId ? "true" : "false"}
          >
            <button
              type="button"
              data-variant="ghost"
              className="oc-embedded-browser__tab-btn"
              onClick={() => navigate("switch_tab", { tab_id: tab.tab_id })}
              title={tab.url}
            >
              <GlobeIcon size={12} />
              <span className="oc-embedded-browser__tab-title">{tab.title || "Tab mới"}</span>
            </button>
            <button
              type="button"
              data-variant="ghost"
              className="oc-embedded-browser__tab-close"
              aria-label={`Đóng tab ${tab.title}`}
              onClick={() => navigate("close_tab", { tab_id: tab.tab_id })}
            >
              ×
            </button>
          </div>
        ))}
        <button
          type="button"
          className="v2-icon-btn"
          aria-label="Mở tab mới"
          title="Tab mới"
          onClick={() => navigate("new_tab")}
        >
          <PlusIcon size={13} />
        </button>
      </div>

      <div className="oc-embedded-browser__toolbar">
        <div className="oc-browser-chrome__nav">
          <button
            type="button"
            className="v2-icon-btn"
            aria-label="Quay lại"
            disabled={!connected}
            onClick={() => navigate("back")}
          >
            ←
          </button>
          <button
            type="button"
            className="v2-icon-btn"
            aria-label="Đi tiếp"
            disabled={!connected}
            onClick={() => navigate("forward")}
          >
            →
          </button>
          <button
            type="button"
            className="v2-icon-btn"
            aria-label="Tải lại"
            disabled={!connected}
            onClick={() => navigate("reload")}
          >
            ↻
          </button>
        </div>

        <form onSubmit={handleUrlSubmit} className="oc-browser-chrome__url-form">
          <input
            type="text"
            aria-label="Địa chỉ trình duyệt nhúng"
            data-testid="embedded-browser-url"
            value={urlInput}
            onChange={(event) => setUrlInput(event.target.value)}
            placeholder="Nhập URL hoặc tìm kiếm (vd: http://127.0.0.1:5173 hoặc từ khóa)…"
            className="mono oc-browser-chrome__url"
          />
        </form>

        <button
          type="button"
          className="v2-icon-btn"
          data-active={inspectMode ? "true" : "false"}
          data-testid="embedded-browser-inspect-btn"
          aria-label="Soi phần tử DOM"
          title={inspectMode ? "Tắt soi phần tử (Esc)" : "Soi phần tử DOM (Element Inspector)"}
          disabled={!connected}
          onClick={() => {
            setInspectMode((prev) => {
              if (prev) clearHover();
              return !prev;
            });
          }}
        >
          <InspectElementIcon size={14} />
        </button>

        <DropdownMenu.Root>
          <DropdownMenu.Trigger asChild>
            <button
              type="button"
              className="v2-icon-btn"
              aria-label="Tùy chọn trình duyệt"
              title="Tùy chọn"
            >
              <MoreHorizontalIcon size={14} />
            </button>
          </DropdownMenu.Trigger>
          <DropdownMenu.Portal>
            <DropdownMenu.Content className="oc-select-menu" align="end" sideOffset={6}>
              <DropdownMenu.Item
                className="oc-select-item"
                onSelect={() => setFitMode((prev) => (prev === "fit" ? "actual" : "fit"))}
              >
                <span>Chế độ hiển thị: {fitMode === "fit" ? "Vừa khung (Fit)" : "100%"}</span>
              </DropdownMenu.Item>
              {frame?.url && frame.url !== "about:blank" ? (
                <>
                  <DropdownMenu.Item
                    className="oc-select-item"
                    onSelect={() => {
                      if (navigator.clipboard?.writeText) {
                        void navigator.clipboard.writeText(frame.url);
                      }
                    }}
                  >
                    <span>Sao chép liên kết</span>
                  </DropdownMenu.Item>
                  {onInsertToChat ? (
                    <DropdownMenu.Item
                      className="oc-select-item"
                      onSelect={() => onInsertToChat(`@url(${frame.url})`)}
                    >
                      <span>Thêm trang vào phiên chat</span>
                    </DropdownMenu.Item>
                  ) : null}
                </>
              ) : null}
              {onAttachLiveRun ? (
                <DropdownMenu.Item className="oc-select-item" onSelect={onAttachLiveRun}>
                  <span>Chuyển sang Live Run Viewport</span>
                </DropdownMenu.Item>
              ) : null}
            </DropdownMenu.Content>
          </DropdownMenu.Portal>
        </DropdownMenu.Root>
      </div>

      {errorMessage ? (
        <div className="oc-embedded-browser__error" role="alert">
          {errorMessage}
        </div>
      ) : null}

      <div
        className="oc-embedded-browser__viewport"
        style={{ overflow: fitMode === "actual" ? "auto" : "hidden" }}
      >
        {isBlank ? (
          <div className="oc-inspector-browser__canvas">
            <div className="oc-inspector-browser__empty">
              <span className="oc-inspector-browser__icon" aria-hidden="true">
                <GlobeIcon size={18} />
              </span>
              <strong>Trình duyệt tích hợp</strong>
              <p className="muted">
                {connected
                  ? "Nhập URL hoặc từ khóa tìm kiếm vào thanh địa chỉ phía trên để duyệt web trực tiếp và dùng Element Inspector chấm phần tử vào Chat."
                  : status === "disconnected"
                    ? "Không kết nối được tới engine Chromium tích hợp (/browser/stream). Hãy khởi động lại API server nếu vừa cập nhật backend rồi nhấn thử lại."
                    : "Đang kết nối engine Chromium tích hợp…"}
              </p>
              {connected ? (
                <div className="row" style={{ justifyContent: "center", marginTop: 6 }}>
                  <button
                    type="button"
                    onClick={() => navigate("goto", { url: window.location.origin })}
                  >
                    Mở ứng dụng hiện tại
                  </button>
                  <button
                    type="button"
                    data-variant="ghost"
                    onClick={() => navigate("goto", { url: "https://example.com" })}
                  >
                    example.com
                  </button>
                </div>
              ) : status === "disconnected" ? (
                <div className="row" style={{ justifyContent: "center", marginTop: 6 }}>
                  <button type="button" onClick={reconnect}>
                    Thử kết nối lại
                  </button>
                </div>
              ) : null}
            </div>
          </div>
        ) : (
          <div
            ref={stageRef}
            tabIndex={0}
            data-testid="embedded-browser-stage"
            className="oc-embedded-browser__stage"
            onMouseDown={handleMouseDown}
            onMouseUp={handleMouseUp}
            onMouseMove={handleMouseMove}
            onMouseLeave={() => clearHover()}
            onWheel={handleWheel}
            onKeyDown={handleKeyDown}
            onKeyUp={handleKeyUp}
            style={{
              width: fitMode === "fit" ? "100%" : `${viewport.width}px`,
              aspectRatio: `${viewport.width} / ${viewport.height}`,
              cursor: inspectMode ? "crosshair" : "default",
            }}
          >
            <canvas
              ref={canvasRef}
              width={viewport.width}
              height={viewport.height}
              aria-label={frame.title || frame.url}
              className="oc-embedded-browser__img"
            />

            <ActionOverlayLayer
              viewport={viewport}
              overlay={overlay}
              pickedElement={pickedElement}
            />

            {inspectMode && hoverElement && hoverBox ? (
              <div className="oc-devtools-overlay" aria-hidden="true">
                <div
                  className="oc-devtools-box"
                  style={{
                    left: `${(hoverBox.x / viewport.width) * 100}%`,
                    top: `${(hoverBox.y / viewport.height) * 100}%`,
                    width: `${(hoverBox.w / viewport.width) * 100}%`,
                    height: `${(hoverBox.h / viewport.height) * 100}%`,
                  }}
                />
                <div
                  className="oc-devtools-tooltip"
                  style={{
                    left: `${Math.min(72, Math.max(2, (hoverBox.x / viewport.width) * 100))}%`,
                    top: tooltipBelow
                      ? `${Math.min(82, ((hoverBox.y + hoverBox.h) / viewport.height) * 100 + 1.5)}%`
                      : `${Math.max(2, (hoverBox.y / viewport.height) * 100 - 15)}%`,
                  }}
                >
                  <div className="oc-devtools-tooltip__head">
                    <span className="oc-devtools-tooltip__tag mono">
                      {hoverElement.selector_label}
                    </span>
                    <span className="oc-devtools-tooltip__dims mono">
                      {Math.round(hoverBox.w)} × {Math.round(hoverBox.h)}
                    </span>
                  </div>
                  <div className="oc-devtools-tooltip__section">ACCESSIBILITY</div>
                  <div className="oc-devtools-tooltip__row">
                    <span>Name</span>
                    <span className="mono">{hoverElement.name || "Không có tên"}</span>
                  </div>
                  <div className="oc-devtools-tooltip__row">
                    <span>Role</span>
                    <span className="mono">{hoverElement.role}</span>
                  </div>
                  <div className="oc-devtools-tooltip__row">
                    <span>Keyboard-focusable</span>
                    <span>{hoverElement.focusable ? "✓" : "⊘"}</span>
                  </div>
                </div>
              </div>
            ) : null}
          </div>
        )}
      </div>

      {pickedElement ? (
        <ElementPickerBar
          picked={pickedElement}
          onInsertToChat={onInsertToChat}
          onInsertToCase={onInsertToCase}
          onClose={clearPicked}
        />
      ) : null}
    </div>
  );
}
