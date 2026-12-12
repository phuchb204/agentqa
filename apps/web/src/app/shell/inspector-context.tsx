import { createContext, useCallback, useContext, useMemo, useState, type ReactNode } from "react";

import type { ChatMessagePart, ChatSessionSpec, ContextWindowMeter } from "../../api/types";

export interface InspectorState {
  workspaceId?: string;
  session?: ChatSessionSpec | null;
  meter?: ContextWindowMeter | null;
  instructionsMarkdown?: string;
  activeRunId?: string | null;
  diffProposals: ChatMessagePart[];
  verdictCards: ChatMessagePart[];
}

interface InspectorContextValue {
  state: InspectorState;
  setState: (next: InspectorState) => void;
  pendingInsertion: string | null;
  insertIntoChat: (snippet: string) => void;
  consumeInsertion: () => void;
}

const DEFAULT_STATE: InspectorState = {
  diffProposals: [],
  verdictCards: [],
};

const InspectorContext = createContext<InspectorContextValue>({
  state: DEFAULT_STATE,
  setState: () => undefined,
  pendingInsertion: null,
  insertIntoChat: () => undefined,
  consumeInsertion: () => undefined,
});

export function InspectorProvider({ children }: { children: ReactNode }) {
  const [state, setState] = useState<InspectorState>(DEFAULT_STATE);
  const [pendingInsertion, setPendingInsertion] = useState<string | null>(null);
  const insertIntoChat = useCallback((snippet: string) => setPendingInsertion(snippet), []);
  const consumeInsertion = useCallback(() => setPendingInsertion(null), []);
  const value = useMemo(
    () => ({ state, setState, pendingInsertion, insertIntoChat, consumeInsertion }),
    [state, pendingInsertion, insertIntoChat, consumeInsertion],
  );
  return <InspectorContext.Provider value={value}>{children}</InspectorContext.Provider>;
}

export function useInspectorState() {
  return useContext(InspectorContext);
}
