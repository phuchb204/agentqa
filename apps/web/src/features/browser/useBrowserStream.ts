import { useCallback, useEffect, useRef, useState } from "react";

export interface BrowserTabInfo {
  tab_id: string;
  url: string;
  title: string;
  active: boolean;
}

export interface BrowserFrameData {
  seq: number;
  format: string;
  media_type: string;
  data_b64: string;
  viewport: { width: number; height: number };
  dpr: number;
  url: string;
  title: string;
  tabs: BrowserTabInfo[];
  active_tab_id: string;
}

export type OverlayStatus = "targeting" | "acting" | "healing" | "passed" | "failed";

export interface ActionOverlayData {
  step_seq: number;
  action_kind: string;
  label: string;
  cursor: { x: number; y: number };
  target_box: { x: number; y: number; w: number; h: number } | null;
  status: OverlayStatus;
}

export interface BrowserControlState {
  paused: boolean;
  takeover_active: boolean;
  takeover_by: string | null;
  read_only_reason: string | null;
  tainted_by_human: boolean;
}

export interface TargetLocatorAlternative {
  kind: string;
  value: string;
}

export interface TargetDescriptorData {
  intent: string;
  role?: string | null;
  name?: string | null;
  attributes?: Record<string, string>;
  locators?: TargetLocatorAlternative[];
}

export interface PickedElementData {
  descriptor: TargetDescriptorData;
  preview_text: string;
  box: { x: number; y: number; w: number; h: number };
}

export interface BrowserSocketLike {
  readyState: number;
  send(data: string): void;
  close(): void;
  onopen: ((event: Event) => void) | null;
  onmessage: ((event: MessageEvent) => void) | null;
  onerror: ((event: Event) => void) | null;
  onclose: ((event: CloseEvent) => void) | null;
}

export function closeSocketSafely(socket: BrowserSocketLike | null): void {
  if (!socket) return;
  socket.onmessage = null;
  socket.onerror = null;
  socket.onclose = null;
  socket.onopen = null;
  if (socket.readyState === 0) {
    socket.onopen = () => {
      socket.onopen = null;
      socket.close();
    };
  } else if (socket.readyState === 1) {
    socket.close();
  }
}

export type BrowserSocketFactory = (url: string) => BrowserSocketLike;

const defaultSocketFactory: BrowserSocketFactory = (url) => new WebSocket(url);

const INITIAL_CONTROL_STATE: BrowserControlState = {
  paused: false,
  takeover_active: false,
  takeover_by: null,
  read_only_reason: null,
  tainted_by_human: false,
};

export function mapPointerToViewport(
  clientX: number,
  clientY: number,
  rect: { left: number; top: number; width: number; height: number },
  viewport: { width: number; height: number },
): { x: number; y: number } {
  const vw = viewport.width > 0 ? viewport.width : rect.width || 1280;
  const vh = viewport.height > 0 ? viewport.height : rect.height || 720;
  if (rect.width <= 0 || rect.height <= 0) {
    return { x: 0, y: 0 };
  }
  const relX = Math.max(0, Math.min(1, (clientX - rect.left) / rect.width));
  const relY = Math.max(0, Math.min(1, (clientY - rect.top) / rect.height));
  return {
    x: Math.round(relX * vw * 100) / 100,
    y: Math.round(relY * vh * 100) / 100,
  };
}

export function formatDescriptorForChat(descriptor: TargetDescriptorData): string {
  const primaryLocator = descriptor.locators?.[0];
  const locText = primaryLocator
    ? `${primaryLocator.kind}=${primaryLocator.value}`
    : descriptor.intent;
  return `@target(${descriptor.role ?? "element"}: "${descriptor.name ?? descriptor.intent}", ${locText})`;
}

export function useBrowserStream({
  workspaceId,
  runId,
  socketFactory = defaultSocketFactory,
}: {
  workspaceId: string;
  runId: string;
  socketFactory?: BrowserSocketFactory;
}) {
  const [streamClosed, setStreamClosed] = useState(false);
  const [connected, setConnected] = useState(false);
  const [frame, setFrame] = useState<BrowserFrameData | null>(null);
  const [overlay, setOverlay] = useState<ActionOverlayData | null>(null);
  const [controlState, setControlState] = useState<BrowserControlState>(INITIAL_CONTROL_STATE);
  const [pickedElement, setPickedElement] = useState<PickedElementData | null>(null);
  const [statusMessage, setStatusMessage] = useState("Chưa kết nối browser view");
  const [lastRejection, setLastRejection] = useState<string | null>(null);
  const socketRef = useRef<BrowserSocketLike | null>(null);

  useEffect(() => {
    const protocol = window.location.protocol === "https:" ? "wss" : "ws";
    const url = `${protocol}://${window.location.host}/api/v1/workspaces/${workspaceId}/runs/${runId}/browser-stream`;
    setStreamClosed(false);
    setConnected(false);
    setOverlay(null);
    setPickedElement(null);
    setLastRejection(null);
    setStatusMessage("Đang kết nối trình duyệt");
    setFrame(null);
    setControlState(INITIAL_CONTROL_STATE);
    let disposed = false;
    let terminalClosed = false;
    let retryAttempt = 0;
    let retryTimer: ReturnType<typeof setTimeout> | null = null;

    function connect() {
      if (disposed) {
        return;
      }
      const socket = socketFactory(url);
      socketRef.current = socket;

      socket.onopen = () => {
        retryAttempt = 0;
        setConnected(true);
        setLastRejection(null);
      };
      socket.onmessage = (event) => {
        if (disposed || terminalClosed || socketRef.current !== socket) return;
        let payload: Record<string, unknown>;
        try {
          payload = JSON.parse(String(event.data)) as Record<string, unknown>;
        } catch {
          return;
        }
        const type = String(payload.type ?? "");
        if (type === "frame") {
          const dataB64 = String(payload.data_b64 ?? payload.png_b64 ?? "");
          const fmt = String(payload.format ?? "png");
          const mediaType = String(payload.media_type ?? `image/${fmt}`);
          const vp = (payload.viewport as { width?: number; height?: number } | undefined) ?? {};
          if (dataB64) {
            const seq = Number(payload.seq ?? 0);
            setFrame({
              seq,
              format: fmt,
              media_type: mediaType,
              data_b64: dataB64,
              viewport: { width: Number(vp.width ?? 1280), height: Number(vp.height ?? 720) },
              dpr: Number(payload.dpr ?? 1),
              url: String(payload.url ?? ""),
              title: String(payload.title ?? ""),
              tabs: Array.isArray(payload.tabs) ? (payload.tabs as BrowserTabInfo[]) : [],
              active_tab_id: String(payload.active_tab_id ?? "tab-0"),
            });
            setStatusMessage(`Frame đã mask #${seq}`);
          }
        } else if (type === "action_overlay") {
          const cursor = (payload.cursor as { x?: number; y?: number } | undefined) ?? {};
          const box = payload.target_box as
            { x: number; y: number; w: number; h: number } | null | undefined;
          setOverlay({
            step_seq: Number(payload.step_seq ?? 0),
            action_kind: String(payload.action_kind ?? ""),
            label: String(payload.label ?? ""),
            cursor: { x: Number(cursor.x ?? 0), y: Number(cursor.y ?? 0) },
            target_box: box ?? null,
            status: (String(payload.status ?? "targeting") as OverlayStatus) || "targeting",
          });
        } else if (type === "control_state") {
          setControlState({
            paused: Boolean(payload.paused),
            takeover_active: Boolean(payload.takeover_active),
            takeover_by: payload.takeover_by ? String(payload.takeover_by) : null,
            read_only_reason: payload.read_only_reason ? String(payload.read_only_reason) : null,
            tainted_by_human: Boolean(payload.tainted_by_human),
          });
        } else if (type === "picked_element") {
          const descriptor = payload.descriptor as TargetDescriptorData | undefined;
          const box = payload.box as { x: number; y: number; w: number; h: number } | undefined;
          if (descriptor && box) {
            setPickedElement({
              descriptor,
              preview_text: String(payload.preview_text ?? descriptor.intent),
              box,
            });
          }
        } else if (type === "control_rejected") {
          setLastRejection(String(payload.reason ?? "rejected"));
        } else if (type === "frame_unavailable") {
          setStatusMessage(`Không có frame (${String(payload.reason ?? "unknown")})`);
        } else if (type === "closed") {
          terminalClosed = true;
          setStreamClosed(true);
          setControlState((current) => ({
            ...current,
            read_only_reason: current.read_only_reason ?? "run_terminal",
          }));
          setConnected(false);
          setStatusMessage(`Browser stream đã đóng (${String(payload.status ?? "closed")})`);
        }
      };
      socket.onerror = () => {
        setConnected(false);
        setStatusMessage("Browser view không kết nối được");
      };
      socket.onclose = (event) => {
        if (disposed || socketRef.current !== socket) return;
        socketRef.current = null;
        setControlState(INITIAL_CONTROL_STATE);
        setConnected(false);
        setStatusMessage((current) =>
          current.startsWith("Frame") || current.startsWith("Browser stream đã đóng")
            ? current
            : `Browser stream đã đóng (${event.code || 0})`,
        );
        if (
          !disposed &&
          !terminalClosed &&
          ![4401, 4403, 4404].includes(event.code) &&
          retryAttempt < 3 &&
          socketFactory === defaultSocketFactory
        ) {
          retryAttempt += 1;
          retryTimer = setTimeout(connect, retryAttempt * 1500);
        }
      };
    }

    connect();

    return () => {
      disposed = true;
      if (retryTimer !== null) {
        clearTimeout(retryTimer);
      }
      const current = socketRef.current;
      socketRef.current = null;
      closeSocketSafely(current);
    };
  }, [runId, socketFactory, workspaceId]);

  const sendRaw = useCallback((payload: Record<string, unknown>) => {
    const socket = socketRef.current;
    if (!socket || socket.readyState !== 1) {
      return;
    }
    socket.send(JSON.stringify(payload));
  }, []);

  const sendControl = useCallback(
    (op: "pause" | "resume" | "step" | "take_control" | "release_control") => {
      setLastRejection(null);
      sendRaw({ type: "control", op });
    },
    [sendRaw],
  );

  const sendInput = useCallback(
    (payload: {
      kind:
        "mouse_move" | "mouse_down" | "mouse_up" | "wheel" | "key_down" | "key_up" | "type_text";
      x?: number;
      y?: number;
      button?: string;
      delta_x?: number;
      delta_y?: number;
      key?: string;
      text?: string;
    }) => {
      sendRaw({ type: "input", ...payload });
    },
    [sendRaw],
  );

  const sendNavigate = useCallback(
    (
      op: "goto" | "back" | "forward" | "reload" | "switch_tab",
      options?: { url?: string; tab_id?: string },
    ) => {
      sendRaw({ type: "navigate", op, ...options });
    },
    [sendRaw],
  );

  const pickElementAt = useCallback(
    (x: number, y: number) => {
      sendRaw({ type: "picker", enabled: true, x, y });
    },
    [sendRaw],
  );

  const clearPickedElement = useCallback(() => {
    setPickedElement(null);
  }, []);

  return {
    connected,
    streamClosed,
    frame,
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
  };
}
