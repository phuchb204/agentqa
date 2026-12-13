import type { RunEventView, RunState } from "../../api/types";

export interface StreamFactory {
  open(url: string, handlers: StreamHandlers): () => void;
}

export interface StreamHandlers {
  onOpen: () => void;
  onError: () => void;
  onSnapshot: (payload: { state: RunState; cursor: number }) => void;
  onEvents: (events: RunEventView[]) => void;
  onClosed: (status: string) => void;
  onCursorExpired: (payload: { cursor: number; availableFrom: number }) => void;
}

export const eventSourceFactory: StreamFactory = {
  open(url, handlers) {
    const source = new EventSource(url);
    source.onopen = () => handlers.onOpen();
    source.onerror = () => handlers.onError();
    source.addEventListener("snapshot", (event) => {
      const payload = JSON.parse((event as MessageEvent).data) as {
        cursor: number;
        state: RunState;
      };
      handlers.onSnapshot({ state: payload.state, cursor: payload.cursor });
    });
    source.addEventListener("run_event", (event) => {
      const payload = JSON.parse((event as MessageEvent).data) as RunEventView;
      handlers.onEvents([payload]);
    });
    source.addEventListener("closed", (event) => {
      const payload = JSON.parse((event as MessageEvent).data) as { status: string };
      handlers.onClosed(payload.status);
      source.close();
    });
    source.addEventListener("cursor_expired", (event) => {
      const payload = JSON.parse((event as MessageEvent).data) as {
        cursor: number;
        availableFrom: number;
      };
      handlers.onCursorExpired(payload);
    });
    return () => source.close();
  },
};
