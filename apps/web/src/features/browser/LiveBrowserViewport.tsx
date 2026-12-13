import {
  useEffect,
  useRef,
  useState,
  type KeyboardEvent,
  type MouseEvent,
  type WheelEvent,
} from "react";

import { ActionOverlayLayer } from "./ActionOverlayLayer";
import { BrowserChrome } from "./BrowserChrome";
import { ElementPickerBar } from "./ElementPickerBar";
import {
  mapPointerToViewport,
  useBrowserStream,
  type BrowserSocketFactory,
  type TargetDescriptorData,
} from "./useBrowserStream";

export function LiveBrowserViewport({
  workspaceId,
  runId,
  canControl = true,
  terminal = false,
  compact = false,
  socketFactory,
  onInsertToChat,
  onInsertToCase,
}: {
  workspaceId: string;
  runId: string;
  canControl?: boolean;
  terminal?: boolean;
  compact?: boolean;
  socketFactory?: BrowserSocketFactory;
  onInsertToChat?: (snippet: string, descriptor: TargetDescriptorData) => void;
  onInsertToCase?: (descriptor: TargetDescriptorData) => void;
}) {
  const {
    frame,
    streamClosed,
    overlay,
    controlState,
    pickedElement,
    statusMessage,
    lastRejection,
    sendControl,
    sendInput,
    sendNavigate,
    pickElementAt,
    clearPickedElement,
  } = useBrowserStream({ workspaceId, runId, socketFactory });

  const [pickerEnabled, setPickerEnabled] = useState(false);
  const [fitMode, setFitMode] = useState<"fit" | "actual">("fit");
  const [isFullscreen, setIsFullscreen] = useState(false);
  const stageRef = useRef<HTMLDivElement | null>(null);
  const moveRafRef = useRef<number | null>(null);
  const pendingMoveRef = useRef<{ x: number; y: number } | null>(null);

  useEffect(() => {
    return () => {
      if (moveRafRef.current !== null) {
        cancelAnimationFrame(moveRafRef.current);
      }
    };
  }, []);

  const interactiveAllowed =
    canControl && !terminal && !streamClosed && controlState.read_only_reason === null;

  const viewport = frame?.viewport ?? { width: 1280, height: 720 };

  function toViewportCoords(event: MouseEvent<HTMLDivElement>) {
    const rect = stageRef.current?.getBoundingClientRect() ?? {
      left: 0,
      top: 0,
      width: 1280,
      height: 720,
    };
    return mapPointerToViewport(event.clientX, event.clientY, rect, viewport);
  }

  function handleMouseDown(event: MouseEvent<HTMLDivElement>) {
    if (!interactiveAllowed) return;
    const coords = toViewportCoords(event);
    if (pickerEnabled) {
      pickElementAt(coords.x, coords.y);
      return;
    }
    if (!controlState.takeover_active || controlState.read_only_reason !== null) {
      return;
    }
    stageRef.current?.focus();
    const button = event.button === 2 ? "right" : event.button === 1 ? "middle" : "left";
    sendInput({ kind: "mouse_down", x: coords.x, y: coords.y, button });
  }

  function handleMouseUp(event: MouseEvent<HTMLDivElement>) {
    if (
      !interactiveAllowed ||
      pickerEnabled ||
      !controlState.takeover_active ||
      controlState.read_only_reason !== null
    ) {
      return;
    }
    const coords = toViewportCoords(event);
    const button = event.button === 2 ? "right" : event.button === 1 ? "middle" : "left";
    sendInput({ kind: "mouse_up", x: coords.x, y: coords.y, button });
  }

  function handleMouseMove(event: MouseEvent<HTMLDivElement>) {
    if (
      !interactiveAllowed ||
      pickerEnabled ||
      !controlState.takeover_active ||
      controlState.read_only_reason !== null
    ) {
      return;
    }
    pendingMoveRef.current = toViewportCoords(event);
    if (moveRafRef.current !== null) {
      return;
    }
    moveRafRef.current = requestAnimationFrame(() => {
      moveRafRef.current = null;
      const coords = pendingMoveRef.current;
      pendingMoveRef.current = null;
      if (coords) {
        sendInput({ kind: "mouse_move", x: coords.x, y: coords.y });
      }
    });
  }

  function handleWheel(event: WheelEvent<HTMLDivElement>) {
    if (
      !interactiveAllowed ||
      pickerEnabled ||
      !controlState.takeover_active ||
      controlState.read_only_reason !== null
    ) {
      return;
    }
    sendInput({ kind: "wheel", delta_x: event.deltaX, delta_y: event.deltaY });
  }

  function handleKeyDown(event: KeyboardEvent<HTMLDivElement>) {
    if (
      !interactiveAllowed ||
      pickerEnabled ||
      !controlState.takeover_active ||
      controlState.read_only_reason !== null
    ) {
      return;
    }
    event.preventDefault();
    sendInput({ kind: "key_down", key: event.key });
  }

  function handleKeyUp(event: KeyboardEvent<HTMLDivElement>) {
    if (
      !interactiveAllowed ||
      pickerEnabled ||
      !controlState.takeover_active ||
      controlState.read_only_reason !== null
    ) {
      return;
    }
    event.preventDefault();
    sendInput({ kind: "key_up", key: event.key });
  }

  return (
    <div
      data-testid="live-browser-viewport"
      style={{
        display: "flex",
        flexDirection: "column",
        border: "1px solid var(--border-base, rgba(255,255,255,0.12))",
        borderRadius: 8,
        overflow: "hidden",
        background: "var(--bg-deep, #080808)",
        position: isFullscreen ? "fixed" : "relative",
        inset: isFullscreen ? 16 : undefined,
        zIndex: isFullscreen ? 50 : undefined,
      }}
    >
      <BrowserChrome
        url={frame?.url ?? ""}
        tabs={frame?.tabs ?? []}
        activeTabId={frame?.active_tab_id ?? "tab-0"}
        controlState={controlState}
        canControl={interactiveAllowed}
        pickerEnabled={pickerEnabled}
        fitMode={fitMode}
        isFullscreen={isFullscreen}
        compact={compact}
        onNavigate={sendNavigate}
        onControl={sendControl}
        onTogglePicker={() => setPickerEnabled((prev) => !prev)}
        onToggleFitMode={() => setFitMode((prev) => (prev === "fit" ? "actual" : "fit"))}
        onToggleFullscreen={() => setIsFullscreen((prev) => !prev)}
      />

      <div
        className="row"
        style={{
          padding: "4px 10px",
          fontSize: "0.76rem",
          justifyContent: "space-between",
          borderBottom: "1px solid var(--border-subtle, rgba(255,255,255,0.08))",
        }}
      >
        <span role="status" data-testid="browser-stream-status">
          {statusMessage}
        </span>
        {lastRejection ? (
          <span className="badge badge--warning" data-testid="browser-control-rejection">
            Từ chối: {lastRejection}
          </span>
        ) : null}
      </div>

      <div
        style={{
          overflow: fitMode === "actual" ? "auto" : "hidden",
          display: "flex",
          justifyContent: "center",
          alignItems: "center",
          minHeight: compact ? 200 : 320,
          background: "#080808",
        }}
      >
        <div
          ref={stageRef}
          tabIndex={0}
          data-testid="browser-stage"
          onMouseDown={handleMouseDown}
          onMouseUp={handleMouseUp}
          onMouseMove={handleMouseMove}
          onWheel={handleWheel}
          onKeyDown={handleKeyDown}
          onKeyUp={handleKeyUp}
          style={{
            position: "relative",
            width: fitMode === "fit" ? "100%" : `${viewport.width}px`,
            maxWidth: fitMode === "fit" ? "100%" : undefined,
            aspectRatio: `${viewport.width} / ${viewport.height}`,
            cursor: pickerEnabled
              ? "crosshair"
              : controlState.takeover_active
                ? "pointer"
                : "default",
            outline: "none",
          }}
        >
          {frame ? (
            <img
              alt={`Frame đã mask #${frame.seq}`}
              src={`data:${frame.media_type};base64,${frame.data_b64}`}
              draggable={false}
              style={{
                width: "100%",
                height: "100%",
                display: "block",
                userSelect: "none",
              }}
            />
          ) : (
            <div
              className="muted"
              style={{
                position: "absolute",
                inset: 0,
                display: "flex",
                alignItems: "center",
                justifyContent: "center",
                padding: 16,
                textAlign: "center",
                fontSize: "0.82rem",
              }}
            >
              {terminal || streamClosed
                ? "Lượt chạy đã kết thúc — luồng trình duyệt trực tiếp đã đóng. Xem chi tiết lượt chạy và artifact để kiểm tra bằng chứng."
                : "Đang chờ luồng CDP Screencast từ Browser Supervisor…"}
            </div>
          )}

          <ActionOverlayLayer viewport={viewport} overlay={overlay} pickedElement={pickedElement} />
        </div>
      </div>

      {pickedElement ? (
        <ElementPickerBar
          picked={pickedElement}
          onInsertToChat={onInsertToChat}
          onInsertToCase={onInsertToCase}
          onClose={clearPickedElement}
        />
      ) : null}
    </div>
  );
}
