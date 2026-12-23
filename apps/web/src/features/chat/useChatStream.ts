import { useEffect, useRef, useState } from "react";

import { useApi } from "../../api/context";

export interface ChatStreamNotification {
  seq: number;
  eventType: string;
  payload: Record<string, unknown>;
}

export function useChatStream({
  workspaceId,
  sessionId,
  enabled = true,
  onEvent,
}: {
  workspaceId: string;
  sessionId: string | undefined;
  enabled?: boolean;
  onEvent?: (event: ChatStreamNotification) => void;
}) {
  const api = useApi();
  const [connected, setConnected] = useState(false);
  const lastSeqRef = useRef(0);
  const onEventRef = useRef(onEvent);

  useEffect(() => {
    onEventRef.current = onEvent;
  }, [onEvent]);

  useEffect(() => {
    if (!enabled || !sessionId || typeof EventSource === "undefined") {
      setConnected(false);
      return;
    }
    lastSeqRef.current = 0;
    const url = api.chatStreamUrl(workspaceId, sessionId, lastSeqRef.current);
    const source = new EventSource(url);

    const handleFrame = (eventType: string) => (event: Event) => {
      if (disposed) return;
      const msg = event as MessageEvent;
      try {
        const parsed = JSON.parse(String(msg.data ?? "{}")) as {
          seq?: number;
          session_id?: string;
          payload?: Record<string, unknown>;
        };
        if (parsed.session_id && parsed.session_id !== sessionId) return;
        const seq = parsed.seq;
        if (typeof seq !== "number" || !Number.isSafeInteger(seq) || seq <= lastSeqRef.current)
          return;
        if (seq > lastSeqRef.current + 1)
          onEventRef.current?.({ seq, eventType: "stream.resync", payload: {} });
        lastSeqRef.current = seq;
        onEventRef.current?.({
          seq,
          eventType,
          payload: parsed.payload ?? {},
        });
      } catch {
        return;
      }
    };

    let disposed = false;
    let opened = false;
    source.onopen = () => {
      if (disposed) return;
      if (opened)
        onEventRef.current?.({ seq: lastSeqRef.current, eventType: "stream.resync", payload: {} });
      opened = true;
      setConnected(true);
    };
    source.onerror = () => {
      if (!disposed) setConnected(false);
    };

    source.addEventListener("snapshot", (event) => {
      if (disposed) return;
      try {
        const { session_id, latest_seq, completed_seq } = JSON.parse((event as MessageEvent).data);
        if (
          session_id !== sessionId ||
          !Number.isSafeInteger(latest_seq) ||
          !Number.isSafeInteger(completed_seq) ||
          completed_seq < 0 ||
          latest_seq < completed_seq
        )
          return;
        if (lastSeqRef.current > latest_seq || lastSeqRef.current < completed_seq) {
          lastSeqRef.current = completed_seq;
          onEventRef.current?.({ seq: completed_seq, eventType: "stream.resync", payload: {} });
        }
      } catch {
        return;
      }
    });

    const eventTypes = [
      "agent.thinking",
      "agent.reasoning",
      "agent.reasoning_delta",
      "agent.text_delta",
      "tool.started",
      "message.created",
      "message.delta",
      "tool.completed",
      "tool.denied",
      "approval.required",
      "approval.decided",
      "compaction.completed",
      "profile.switched",
      "session.cleared",
      "session.cancelled",
      "turn.completed",
      "turn.failed",
    ];
    for (const type of eventTypes) {
      source.addEventListener(type, handleFrame(type));
    }

    return () => {
      disposed = true;
      source.close();
      setConnected(false);
    };
  }, [api, enabled, sessionId, workspaceId]);

  return { connected };
}
