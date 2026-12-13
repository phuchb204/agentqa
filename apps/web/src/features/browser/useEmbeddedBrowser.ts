import { useCallback, useEffect, useRef, useState } from "react";

import { closeSocketSafely } from "./useBrowserStream";

import type {
  ActionOverlayData,
  BrowserFrameData,
  BrowserSocketFactory,
  BrowserSocketLike,
  BrowserTabInfo,
  OverlayStatus,
  PickedElementData,
  TargetDescriptorData,
} from "./useBrowserStream";

export interface HoverInspectElement {
  descriptor: TargetDescriptorData;
  preview_text: string;
  selector_label: string;
  role: string;
  name: string;
  focusable: boolean;
  box: { x: number; y: number; w: number; h: number };
}

const defaultSocketFactory: BrowserSocketFactory = (url) => new WebSocket(url);

export function useEmbeddedBrowser({
  workspaceId,
  enabled = true,
  socketFactory = defaultSocketFactory,
}: {
  workspaceId: string;
  enabled?: boolean;
  socketFactory?: BrowserSocketFactory;
}) {
  const [connected, setConnected] = useState(false);
  const [status, setStatus] = useState<"connecting" | "connected" | "disconnected">("connecting");
  const [connectNonce, setConnectNonce] = useState(0);
  const [frame, setFrame] = useState<BrowserFrameData | null>(null);
  const [overlay, setOverlay] = useState<ActionOverlayData | null>(null);
  const [hoverElement, setHoverElement] = useState<HoverInspectElement | null>(null);
  const [pickedElement, setPickedElement] = useState<PickedElementData | null>(null);
  const [errorMessage, setErrorMessage] = useState<string | null>(null);
  const socketRef = useRef<BrowserSocketLike | null>(null);
  const overlayFadeRef = useRef<ReturnType<typeof setTimeout> | null>(null);

  useEffect(() => {
    if (!enabled || !workspaceId) {
      return;
    }
    const protocol = window.location.protocol === "https:" ? "wss" : "ws";
    const url = `${protocol}://${window.location.host}/api/v1/workspaces/${workspaceId}/browser/stream`;
    let disposed = false;
    let retryAttempt = 0;
    let retryTimer: ReturnType<typeof setTimeout> | null = null;

    function connect() {
      if (disposed) {
        return;
      }
      setStatus("connecting");
      const socket = socketFactory(url);
      socketRef.current = socket;

      socket.onopen = () => {
        retryAttempt = 0;
        setConnected(true);
        setStatus("connected");
        setErrorMessage(null);
      };
      socket.onmessage = (event) => {
        let payload: Record<string, unknown>;
        try {
          payload = JSON.parse(String(event.data)) as Record<string, unknown>;
        } catch {
          return;
        }
        const type = String(payload.type ?? "");
        if (type === "frame") {
          const dataB64 = String(payload.data_b64 ?? "");
          const vp = (payload.viewport as { width?: number; height?: number } | undefined) ?? {};
          if (dataB64) {
            setFrame({
              seq: Number(payload.seq ?? 0),
              format: String(payload.format ?? "jpeg"),
              media_type: String(payload.media_type ?? "image/jpeg"),
              data_b64: dataB64,
              viewport: { width: Number(vp.width ?? 1280), height: Number(vp.height ?? 800) },
              dpr: Number(payload.dpr ?? 1),
              url: String(payload.url ?? "about:blank"),
              title: String(payload.title ?? "Tab mới"),
              tabs: Array.isArray(payload.tabs) ? (payload.tabs as BrowserTabInfo[]) : [],
              active_tab_id: String(payload.active_tab_id ?? "tab-0"),
            });
            setErrorMessage(null);
          }
        } else if (type === "action_overlay") {
          const cursor = (payload.cursor as { x?: number; y?: number } | undefined) ?? {};
          const overlayStatus = String(payload.status ?? "targeting") as OverlayStatus;
          setOverlay({
            step_seq: Number(payload.step_seq ?? payload.overlay_seq ?? 0),
            action_kind: String(payload.action_kind ?? ""),
            label: String(payload.label ?? ""),
            cursor: { x: Number(cursor.x ?? 0), y: Number(cursor.y ?? 0) },
            target_box:
              (payload.target_box as { x: number; y: number; w: number; h: number } | null) ?? null,
            status: overlayStatus,
          });
          if (overlayFadeRef.current !== null) {
            clearTimeout(overlayFadeRef.current);
            overlayFadeRef.current = null;
          }
          if (overlayStatus === "passed" || overlayStatus === "failed") {
            overlayFadeRef.current = setTimeout(() => {
              setOverlay(null);
              overlayFadeRef.current = null;
            }, 2600);
          }
        } else if (type === "inspect_highlight") {
          setHoverElement((payload.element as HoverInspectElement | null) ?? null);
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
        } else if (type === "browser_error") {
          setErrorMessage(String(payload.message ?? "Lỗi trình duyệt nhúng"));
        }
      };
      socket.onerror = () => {
        setConnected(false);
      };
      socket.onclose = () => {
        setConnected(false);
        if (!disposed && retryAttempt < 2 && socketFactory === defaultSocketFactory) {
          retryAttempt += 1;
          retryTimer = setTimeout(connect, retryAttempt * 1200);
        } else if (!disposed) {
          setStatus("disconnected");
        }
      };
    }

    connect();

    return () => {
      disposed = true;
      if (retryTimer !== null) {
        clearTimeout(retryTimer);
      }
      if (overlayFadeRef.current !== null) {
        clearTimeout(overlayFadeRef.current);
        overlayFadeRef.current = null;
      }
      const current = socketRef.current;
      socketRef.current = null;
      closeSocketSafely(current);
    };
  }, [connectNonce, enabled, socketFactory, workspaceId]);

  const reconnect = useCallback(() => {
    setErrorMessage(null);
    setStatus("connecting");
    setConnectNonce((prev) => prev + 1);
  }, []);

  const sendRaw = useCallback((payload: Record<string, unknown>) => {
    const socket = socketRef.current;
    if (!socket || socket.readyState !== 1) {
      return;
    }
    socket.send(JSON.stringify(payload));
  }, []);

  const navigate = useCallback(
    (
      op: "goto" | "back" | "forward" | "reload" | "new_tab" | "close_tab" | "switch_tab",
      options?: { url?: string; tab_id?: string },
    ) => {
      setErrorMessage(null);
      sendRaw({ type: "navigate", op, ...options });
    },
    [sendRaw],
  );

  const sendInput = useCallback(
    (payload: {
      kind:
        | "mouse_move"
        | "mouse_down"
        | "mouse_up"
        | "wheel"
        | "key_down"
        | "key_up"
        | "type_text"
        | "resize";
      x?: number;
      y?: number;
      button?: string;
      delta_x?: number;
      delta_y?: number;
      key?: string;
      text?: string;
      width?: number;
      height?: number;
    }) => {
      sendRaw({ type: "input", ...payload });
    },
    [sendRaw],
  );

  const inspectHover = useCallback(
    (x: number, y: number) => {
      sendRaw({ type: "inspect_hover", x, y });
    },
    [sendRaw],
  );

  const inspectPick = useCallback(
    (x: number, y: number) => {
      sendRaw({ type: "inspect_pick", x, y });
    },
    [sendRaw],
  );

  const clearHover = useCallback(() => {
    setHoverElement(null);
  }, []);

  const clearPicked = useCallback(() => {
    setPickedElement(null);
  }, []);

  return {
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
  };
}
