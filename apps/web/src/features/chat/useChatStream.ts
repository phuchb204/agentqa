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
      const msg = event as MessageEvent;
      try {
        const parsed = JSON.parse(String(msg.data ?? "{}")) as {
          seq?: number;
          payload?: Record<string, unknown>;
        };
        const seq = typeof parsed.seq === "number" ? parsed.seq : lastSeqRef.current;
        if (seq > lastSeqRef.current) {
          lastSeqRef.current = seq;
        }
        onEventRef.current?.({
          seq,
          eventType,
          payload: parsed.payload ?? {},
        });
      } catch {
        return;
      }
    };

    source.onopen = () => setConnected(true);
    source.onerror = () => setConnected(false);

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
      source.close();
      setConnected(false);
    };
  }, [api, enabled, sessionId, workspaceId]);

  return { connected };
}
