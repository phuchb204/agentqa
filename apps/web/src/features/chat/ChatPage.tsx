import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useNavigate } from "@tanstack/react-router";

import { ApiClientError } from "../../api/client";
import { useApi } from "../../api/context";
import type {
  ApprovalDecision,
  ChatAttachment,
  ChatMessagePart,
  ChatMessageSpec,
  ChatSessionDetailResponse,
  ContextPin,
  ContextWindowMeter,
  ToolApprovalSpec,
} from "../../api/types";
import { useInspectorState } from "../../app/shell/inspector-context";
import { ChatComposer, type MentionCandidate } from "./ChatComposer";
import { ChatTimeline, type LiveActivityStep } from "./ChatTimeline";
import { useChatStream } from "./useChatStream";

const QUICK_PROMPTS = [
  {
    title: "Tạo ca kiểm thử đăng nhập",
    prompt: "@skill:case-authoring Đề xuất ca kiểm thử đăng nhập chuẩn cho workspace hiện tại.",
  },
  {
    title: "Phân tích lượt chạy lỗi gần nhất",
    prompt: "/triage Kiểm tra các lượt chạy gần nhất và tóm tắt nguyên nhân lỗi.",
  },
  {
    title: "Lập kế hoạch kiểm thử hồi quy",
    prompt: "Liệt kê các yêu cầu và ca kiểm thử hiện có để đề xuất kế hoạch kiểm thử hồi quy.",
  },
];

function formatErrorMessage(error: unknown, fallback: string): string {
  if (error instanceof ApiClientError && error.message.trim()) {
    return error.message;
  }
  if (error instanceof Error && error.message.trim()) {
    return error.message;
  }
  return fallback;
}

function loadAppliedProposals(sessionId: string | undefined): Set<string> {
  if (!sessionId || typeof window === "undefined") {
    return new Set();
  }
  try {
    const raw = window.sessionStorage.getItem(`agentqa.applied.${sessionId}`);
    if (!raw) {
      return new Set();
    }
    const parsed = JSON.parse(raw);
    return Array.isArray(parsed) ? new Set(parsed.map(String)) : new Set();
  } catch {
    return new Set();
  }
}

function loadSavedVariants(): Record<string, string | null> {
  if (typeof window === "undefined") {
    return {};
  }
  try {
    const raw = window.localStorage.getItem("agentqa.modelVariants");
    if (!raw) return {};
    const parsed = JSON.parse(raw);
    return typeof parsed === "object" && parsed !== null
      ? (parsed as Record<string, string | null>)
      : {};
  } catch {
    return {};
  }
}

function saveModelVariant(key: string, variant: string | null): void {
  if (typeof window === "undefined") return;
  try {
    const map = loadSavedVariants();
    if (variant === null) {
      delete map[key];
    } else {
      map[key] = variant;
    }
    window.localStorage.setItem("agentqa.modelVariants", JSON.stringify(map));
  } catch {
    return;
  }
}

export function ChatPage({ workspaceId, sessionId }: { workspaceId: string; sessionId?: string }) {
  return (
    <Conversation
      key={JSON.stringify([workspaceId, sessionId])}
      workspaceId={workspaceId}
      sessionId={sessionId}
    />
  );
}
function Conversation({ workspaceId, sessionId }: { workspaceId: string; sessionId?: string }) {
  const api = useApi();
  const navigate = useNavigate();
  const queryClient = useQueryClient();
  const { setState: setInspectorState } = useInspectorState();

  const mounted = useRef(true);
  useEffect(() => {
    mounted.current = true;
    return () => {
      mounted.current = false;
    };
  }, []);
  const [activeSessionId, setActiveSessionId] = useState<string | undefined>(sessionId);
  const [selectedProfile, setSelectedProfile] = useState<string>("build");
  const [selectedConnectionId, setSelectedConnectionId] = useState<string | null>(null);
  const [selectedModelId, setSelectedModelId] = useState<string | null>(null);
  const [variantMap, setVariantMap] = useState<Record<string, string | null>>(() =>
    loadSavedVariants(),
  );
  const initialCachedSession = sessionId
    ? queryClient.getQueryData<ChatSessionDetailResponse>(["chat-session", workspaceId, sessionId])
    : undefined;
  const [localMessages, setLocalMessages] = useState<ChatMessageSpec[]>(
    () => initialCachedSession?.messages ?? [],
  );
  const [optimisticMessage, setOptimisticMessage] = useState<ChatMessageSpec | null>(null);

  const [liveSteps, setLiveSteps] = useState<LiveActivityStep[]>([]);
  const [liveReplyText, setLiveReplyText] = useState("");
  const [localApprovals, setLocalApprovals] = useState<ToolApprovalSpec[]>(
    () => initialCachedSession?.pending_approvals ?? [],
  );
  const [localMeter, setLocalMeter] = useState<ContextWindowMeter | null>(
    () => initialCachedSession?.meter ?? null,
  );
  const [errorBanner, setErrorBanner] = useState<string | null>(null);
  const [draftText, setDraftText] = useState<string | null>(null);
  const [appliedProposals, setAppliedProposals] = useState<Set<string>>(() =>
    loadAppliedProposals(sessionId),
  );

  const profileInitializedRef = useRef(false);
  const modelInitializedRef = useRef(false);
  const sendingRef = useRef(false);
  const localMessagesRef = useRef<ChatMessageSpec[]>(localMessages);
  localMessagesRef.current = localMessages;
  const timelineEndRef = useRef<HTMLDivElement | null>(null);

  useEffect(() => {
    setActiveSessionId(sessionId);
    setAppliedProposals(loadAppliedProposals(sessionId));
    if (!sessionId) {
      setLocalMessages([]);
      setOptimisticMessage(null);

      setLiveSteps([]);
      setLiveReplyText("");
      setLocalApprovals([]);
      setLocalMeter(null);
      setErrorBanner(null);
      profileInitializedRef.current = false;
      modelInitializedRef.current = false;
    }
  }, [sessionId]);

  const settingsQuery = useQuery({
    queryKey: ["agent-settings", workspaceId],
    queryFn: () => api.getAgentSettings(workspaceId),
  });
  const bindingsQuery = useQuery({
    queryKey: ["provider-bindings", workspaceId],
    queryFn: () => api.getModelBindings(workspaceId),
  });
  const profilesQuery = useQuery({
    queryKey: ["agent-profiles", workspaceId],
    queryFn: () => api.listAgentProfiles(workspaceId),
  });
  const skillsQuery = useQuery({
    queryKey: ["agent-skills", workspaceId],
    queryFn: () => api.listAgentSkills(workspaceId),
  });
  const commandsQuery = useQuery({
    queryKey: ["agent-commands", workspaceId],
    queryFn: () => api.listAgentCommands(workspaceId),
  });
  const connectionsQuery = useQuery({
    queryKey: ["provider-connections", workspaceId],
    queryFn: () => api.listProviderConnections(workspaceId),
  });
  const catalogQuery = useQuery({
    queryKey: ["provider-catalog", workspaceId, "llm"],
    queryFn: () => api.listProviderCatalog(workspaceId, "llm"),
  });
  const casesQuery = useQuery({
    queryKey: ["cases", workspaceId],
    queryFn: () => api.listCases(workspaceId),
  });
  const requirementsQuery = useQuery({
    queryKey: ["requirements", workspaceId],
    queryFn: () => api.listRequirements(workspaceId),
  });
  const suitesQuery = useQuery({
    queryKey: ["suites", workspaceId],
    queryFn: () => api.listSuites(workspaceId),
  });
  const sessionQuery = useQuery({
    queryKey: ["chat-session", workspaceId, activeSessionId],
    queryFn: () => api.getChatSession(workspaceId, activeSessionId!),
    enabled: Boolean(activeSessionId),
    staleTime: 10_000,
    refetchInterval: (query) =>
      query.state.data?.session.status === "running" && !sendingRef.current ? 2500 : false,
  });

  useEffect(() => {
    if (sendingRef.current) {
      return;
    }
    if (sessionQuery.data) {
      setLocalMessages(sessionQuery.data.messages);
      setLocalApprovals(sessionQuery.data.pending_approvals);
      setLocalMeter(sessionQuery.data.meter);
      setSelectedProfile(sessionQuery.data.session.profile_slug);
      setSelectedConnectionId(
        sessionQuery.data.session.llm_connection_id ??
          bindingsQuery.data?.llm_connection_id ??
          null,
      );
      setSelectedModelId(
        sessionQuery.data.session.llm_model_id ?? bindingsQuery.data?.llm_model_id ?? null,
      );
      profileInitializedRef.current = true;
      modelInitializedRef.current = true;
      return;
    }
    if (!activeSessionId && settingsQuery.data && !profileInitializedRef.current) {
      setSelectedProfile(settingsQuery.data.default_profile_slug || "build");
      profileInitializedRef.current = true;
    }
    if (!activeSessionId && bindingsQuery.data && !modelInitializedRef.current) {
      setSelectedConnectionId(bindingsQuery.data.llm_connection_id ?? null);
      setSelectedModelId(bindingsQuery.data.llm_model_id ?? null);
      modelInitializedRef.current = true;
    }
  }, [activeSessionId, bindingsQuery.data, sessionQuery.data, settingsQuery.data]);

  const activeSession = sessionQuery.data?.session ?? null;

  const handleStreamEvent = useCallback(
    (event: { eventType: string; payload: Record<string, unknown> }) => {
      if (!activeSessionId) {
        return;
      }
      const payload = event.payload ?? {};
      if (event.eventType === "agent.thinking") {
        const turn = Number(payload.turn ?? 1);
        const label =
          typeof payload.label === "string" && payload.label
            ? payload.label
            : `Đang suy nghĩ (bước ${turn})…`;
        setLiveReplyText("");
        setLiveSteps((prev) => {
          const id = `thinking-${turn}`;
          const next = prev.map((item) =>
            item.kind === "thinking" && item.status === "running"
              ? { ...item, status: "done" as const, durationMs: Date.now() - item.startedAt }
              : item,
          );
          if (next.some((item) => item.id === id)) {
            return next;
          }
          return [
            ...next,
            {
              id,
              kind: "thinking",
              status: "running",
              label,
              startedAt: Date.now(),
              reasoningText: "",
            },
          ];
        });
        return;
      }
      if (event.eventType === "agent.reasoning_delta") {
        const turn = Number(payload.turn ?? 1);
        const delta = typeof payload.delta === "string" ? payload.delta : "";
        if (!delta) {
          return;
        }
        setLiveSteps((prev) => {
          const id = `thinking-${turn}`;
          const exists = prev.some((item) => item.id === id);
          if (!exists) {
            return [
              ...prev,
              {
                id,
                kind: "thinking",
                status: "running",
                label: "Đang suy nghĩ",
                startedAt: Date.now(),
                reasoningText: delta,
              },
            ];
          }
          return prev.map((item) =>
            item.id === id
              ? { ...item, reasoningText: `${item.reasoningText ?? ""}${delta}` }
              : item,
          );
        });
        return;
      }
      if (event.eventType === "agent.text_delta") {
        const delta = typeof payload.delta === "string" ? payload.delta : "";
        if (!delta) {
          return;
        }
        setLiveSteps((prev) =>
          prev.map((item) =>
            item.kind === "thinking" && item.status === "running"
              ? { ...item, status: "done" as const, durationMs: Date.now() - item.startedAt }
              : item,
          ),
        );
        setLiveReplyText((prev) => `${prev}${delta}`);
        return;
      }
      if (event.eventType === "agent.reasoning") {
        const turn = Number(payload.turn ?? 1);
        const text = typeof payload.text === "string" ? payload.text : "";
        const durationMs =
          typeof payload.duration_ms === "number" ? payload.duration_ms : undefined;
        setLiveSteps((prev) => {
          const id = `thinking-${turn}`;
          const exists = prev.some((item) => item.id === id);
          if (!exists) {
            return [
              ...prev,
              {
                id,
                kind: "thinking",
                status: "done",
                label: "Suy nghĩ",
                startedAt: Date.now(),
                durationMs,
                reasoningText: text,
              },
            ];
          }
          return prev.map((item) =>
            item.id === id
              ? {
                  ...item,
                  status: "done",
                  durationMs: durationMs ?? Date.now() - item.startedAt,
                  reasoningText: text,
                }
              : item,
          );
        });
        return;
      }
      if (event.eventType === "tool.started") {
        const toolCallId = String(payload.tool_call_id ?? `tool-${Date.now()}`);
        const toolName = String(payload.tool_name ?? "tool");
        const args =
          payload.arguments && typeof payload.arguments === "object"
            ? (payload.arguments as Record<string, unknown>)
            : undefined;
        setLiveReplyText("");
        setLiveSteps((prev) => {
          const closed = prev.map((item) =>
            item.kind === "thinking" && item.status === "running"
              ? { ...item, status: "done" as const, durationMs: Date.now() - item.startedAt }
              : item,
          );
          if (closed.some((item) => item.id === toolCallId)) {
            return closed;
          }
          return [
            ...closed,
            {
              id: toolCallId,
              kind: "tool",
              status: "running",
              label: "Công cụ:",
              startedAt: Date.now(),
              toolName,
              arguments: args,
            },
          ];
        });
        return;
      }
      if (event.eventType === "tool.completed" || event.eventType === "tool.denied") {
        const toolCallId = String(payload.tool_call_id ?? "");
        const toolName = String(payload.tool_name ?? "tool");
        const ok = event.eventType === "tool.completed" && payload.ok !== false;
        const preview =
          typeof payload.preview === "string"
            ? payload.preview
            : typeof payload.reason === "string"
              ? payload.reason
              : undefined;
        const args =
          payload.arguments && typeof payload.arguments === "object"
            ? (payload.arguments as Record<string, unknown>)
            : undefined;
        setLiveSteps((prev) => {
          if (toolCallId && prev.some((item) => item.id === toolCallId)) {
            return prev.map((item) =>
              item.id === toolCallId
                ? {
                    ...item,
                    status: ok ? "done" : "error",
                    durationMs: Date.now() - item.startedAt,
                    outputPreview: preview,
                    arguments: args ?? item.arguments,
                  }
                : item,
            );
          }
          return [
            ...prev,
            {
              id: toolCallId || `tool-${Date.now()}`,
              kind: "tool",
              status: ok ? "done" : "error",
              label: "Công cụ:",
              startedAt: Date.now(),
              toolName,
              arguments: args,
              outputPreview: preview,
            },
          ];
        });
        if (!sendingRef.current) {
          void queryClient.invalidateQueries({
            queryKey: ["chat-session", workspaceId, activeSessionId],
          });
        }
        return;
      }
      if (
        event.eventType === "approval.required" ||
        event.eventType === "approval.decided" ||
        event.eventType === "compaction.completed"
      ) {
        void queryClient.invalidateQueries({
          queryKey: ["chat-session", workspaceId, activeSessionId],
        });
        return;
      }
      if (
        event.eventType === "turn.completed" ||
        event.eventType === "session.cancelled" ||
        event.eventType === "stream.resync" ||
        event.eventType === "turn.failed" ||
        event.eventType === "message.created"
      ) {
        if (!sendingRef.current) {
          if (event.eventType !== "message.created") {
            setLiveSteps([]);
            setLiveReplyText("");
          }
          void queryClient.invalidateQueries({
            queryKey: ["chat-session", workspaceId, activeSessionId],
          });
        }
      }
    },
    [activeSessionId, queryClient, workspaceId],
  );

  useChatStream({
    workspaceId,
    sessionId: activeSessionId,
    enabled: Boolean(activeSessionId),
    onEvent: handleStreamEvent,
  });

  const displayedMessages = useMemo(() => {
    if (!optimisticMessage) {
      return localMessages;
    }
    const alreadyPersisted = localMessages.some(
      (msg) => msg.message_id === optimisticMessage.message_id,
    );
    if (alreadyPersisted) {
      return localMessages;
    }
    return [...localMessages, optimisticMessage];
  }, [localMessages, optimisticMessage]);

  useEffect(() => {
    timelineEndRef.current?.scrollIntoView({
      behavior: sendingRef.current ? "auto" : "smooth",
      block: "end",
    });
  }, [displayedMessages.length, localApprovals.length, liveSteps.length, liveReplyText.length]);

  useEffect(() => {
    const allParts: ChatMessagePart[] = localMessages.flatMap((m) =>
      Array.isArray(m.parts) ? m.parts : [],
    );
    const diffProposals = allParts.filter((p) => p.type === "diff_proposal");
    const verdictCards = allParts.filter((p) => p.type === "verdict_card");
    const runCards = allParts.filter((p) => p.type === "run_card");
    const latestRunPart = runCards[runCards.length - 1];
    const activeRunId =
      latestRunPart && typeof latestRunPart.data?.run_id === "string"
        ? latestRunPart.data.run_id
        : null;

    setInspectorState({
      workspaceId,
      session: activeSession,
      meter: localMeter,
      instructionsMarkdown: settingsQuery.data?.instructions_markdown ?? "",
      activeRunId,
      diffProposals,
      verdictCards,
    });
  }, [
    activeSession,
    localMessages,
    localMeter,
    setInspectorState,
    settingsQuery.data?.instructions_markdown,
    workspaceId,
  ]);

  const mentionCandidates = useMemo<MentionCandidate[]>(() => {
    const items: MentionCandidate[] = [];
    for (const c of casesQuery.data ?? []) {
      items.push({ kind: "case", refId: c.logical_key, label: `Ca kiểm thử ${c.logical_key}` });
    }
    for (const r of requirementsQuery.data ?? []) {
      items.push({ kind: "req", refId: r.logical_key, label: `Yêu cầu ${r.logical_key}` });
    }
    for (const s of suitesQuery.data ?? []) {
      items.push({ kind: "suite", refId: s.logical_key, label: `Bộ ca ${s.logical_key}` });
    }
    return items;
  }, [casesQuery.data, requirementsQuery.data, suitesQuery.data]);

  const sendMutation = useMutation({
    mutationFn: async ({
      content,
      attachments,
      pins,
    }: {
      content: string;
      attachments: ChatAttachment[];
      pins: ContextPin[];
    }) => {
      sendingRef.current = true;
      setErrorBanner(null);
      setLiveSteps([]);
      setLiveReplyText("");
      let sid = activeSessionId;
      let createdNewSession = false;
      if (!sid) {
        const created = await api.createChatSession(workspaceId, {
          title: content.slice(0, 60),
          profile_slug: selectedProfile,
          llm_connection_id: selectedConnectionId,
          llm_model_id: selectedModelId,
          pinned_context: pins,
        });
        sid = created.session_id;
        createdNewSession = true;
        setActiveSessionId(sid);
      }
      const messageId = crypto.randomUUID();
      setOptimisticMessage({
        message_id: messageId,
        session_id: sid,
        workspace_id: workspaceId,
        seq: localMessages.length + 1,
        role: "user",
        parts: [
          { type: "text", text: content, data: {} },
          ...attachments.map((att) => ({
            type: "attachment" as const,
            text: att.name,
            data: {
              name: att.name,
              media_type: att.media_type,
              is_image: att.is_image,
              data_url: att.data_url,
            },
          })),
        ],
      });
      try {
        const turn = await api.sendChatMessage(workspaceId, sid, {
          messageId,
          content,
          attachments,
          pins,
          reasoning_variant: activeVariant,
        });
        return { sid, turn, createdNewSession };
      } catch (error) {
        const detail = await api.getChatSession(workspaceId, sid).catch(() => null);
        if (detail?.messages.some((m) => m.message_id === messageId)) {
          queryClient.setQueryData(["chat-session", workspaceId, sid], detail);
          setLocalMessages(detail.messages);
          setLocalApprovals(detail.pending_approvals);
          setOptimisticMessage(null);
          setLiveSteps([]);
          setLiveReplyText("");
          setErrorBanner(
            "Tin đã được lưu. " + formatErrorMessage(error, "Không nhận được phản hồi."),
          );
          return null;
        }
        if (!detail && !(error instanceof ApiClientError && error.status < 500)) {
          setErrorBanner("Chưa xác định được trạng thái gửi. Tải lại phiên trước khi gửi tiếp.");
          setOptimisticMessage(null);
          return null;
        }
        throw error;
      }
    },
    onSuccess: (result) => {
      if (!result) return;
      const { sid, turn, createdNewSession } = result;
      sendingRef.current = false;
      const prevMessages = createdNewSession ? [] : localMessagesRef.current;
      const seen = new Set(prevMessages.map((m) => m.message_id));
      const mergedMessages = [...prevMessages];
      for (const msg of turn.messages) {
        if (!seen.has(msg.message_id)) {
          mergedMessages.push(msg);
        }
      }
      const nextApprovals = turn.pending_approval ? [turn.pending_approval] : [];
      const existingCached = queryClient.getQueryData<ChatSessionDetailResponse>([
        "chat-session",
        workspaceId,
        sid,
      ]);
      const nextMeter: ContextWindowMeter = turn.meter ??
        existingCached?.meter ??
        localMeter ?? {
          tokens_used: turn.session.context_tokens_used,
          tokens_limit: turn.session.context_tokens_limit,
          usage_pct:
            turn.session.context_tokens_limit > 0
              ? (turn.session.context_tokens_used / turn.session.context_tokens_limit) * 100
              : 0,
          threshold_pct: 80,
          should_compact: false,
        };
      queryClient.setQueryData<ChatSessionDetailResponse>(["chat-session", workspaceId, sid], {
        session: turn.session,
        messages: mergedMessages,
        pending_approvals: nextApprovals,
        meter: nextMeter,
      });
      setLocalMessages(mergedMessages);
      setOptimisticMessage(null);
      setLiveSteps([]);
      setLiveReplyText("");
      setLocalApprovals(nextApprovals);
      setLocalMeter(nextMeter);
      setErrorBanner(null);
      if (createdNewSession && mounted.current) {
        setActiveSessionId(sid);
        void navigate({
          to: "/w/$workspaceId/chat/$sessionId",
          params: { workspaceId, sessionId: sid },
          replace: true,
        });
      }
      void queryClient.invalidateQueries({ queryKey: ["chat-sessions", workspaceId] }).catch(() => {
        return;
      });
    },
    onError: (error) => {
      sendingRef.current = false;
      setOptimisticMessage(null);
      setLiveSteps([]);
      setLiveReplyText("");
      setErrorBanner(formatErrorMessage(error, "Gửi tin nhắn thất bại"));
    },
  });
  sendingRef.current = sendMutation.isPending;

  const approvalMutation = useMutation({
    mutationFn: async ({
      approvalId,
      decision,
    }: {
      approvalId: string;
      decision: ApprovalDecision;
    }) => {
      if (!activeSessionId) {
        throw new Error("Thiếu phiên chat");
      }
      return api.resolveChatApproval(workspaceId, activeSessionId, approvalId, decision);
    },
    onSuccess: async (turn) => {
      setErrorBanner(null);
      setLocalMessages((prev) => {
        const seen = new Set(prev.map((m) => m.message_id));
        const merged = [...prev];
        for (const msg of turn.messages) {
          if (!seen.has(msg.message_id)) {
            merged.push(msg);
          }
        }
        return merged;
      });
      setLocalApprovals(turn.pending_approval ? [turn.pending_approval] : []);
      if (turn.meter) {
        setLocalMeter(turn.meter);
      }
      await queryClient.invalidateQueries({
        queryKey: ["chat-session", workspaceId, activeSessionId],
      });
    },
    onError: (error) => {
      setErrorBanner(formatErrorMessage(error, "Không thể xử lý phê duyệt"));
      void queryClient.invalidateQueries({
        queryKey: ["chat-session", workspaceId, activeSessionId],
      });
    },
  });

  const compactMutation = useMutation({
    mutationFn: async () => {
      if (!activeSessionId) {
        throw new Error("Chưa có phiên chat để nén");
      }
      return api.compactChatSession(workspaceId, activeSessionId);
    },
    onSuccess: async () => {
      setErrorBanner(null);
      await queryClient.invalidateQueries({
        queryKey: ["chat-session", workspaceId, activeSessionId],
      });
    },
    onError: (error) => {
      setErrorBanner(formatErrorMessage(error, "Nén ngữ cảnh thất bại"));
    },
  });

  async function handleSelectProfile(slug: string) {
    setSelectedProfile(slug);
    profileInitializedRef.current = true;
    if (activeSessionId) {
      try {
        await api.updateChatSession(workspaceId, activeSessionId, { profile_slug: slug });
        await queryClient.invalidateQueries({
          queryKey: ["chat-session", workspaceId, activeSessionId],
        });
      } catch (error) {
        setErrorBanner(formatErrorMessage(error, "Không thể đổi profile"));
      }
    }
  }

  async function handleSelectModel(connId: string | null, modId: string | null) {
    setSelectedConnectionId(connId);
    setSelectedModelId(modId);
    modelInitializedRef.current = true;
    if (activeSessionId) {
      try {
        await api.updateChatSession(workspaceId, activeSessionId, {
          llm_connection_id: connId,
          llm_model_id: modId,
        });
      } catch (error) {
        setErrorBanner(formatErrorMessage(error, "Không thể đổi model"));
      }
    }
  }

  async function handleApplyProposal(
    proposalKey: string,
    kind: string,
    payload: Record<string, unknown>,
    expectedEditVersion: number | null,
  ) {
    if (!activeSessionId) {
      return;
    }
    await api.applyChatProposal(
      workspaceId,
      activeSessionId,
      { kind, payload, expected_edit_version: expectedEditVersion },
      expectedEditVersion,
    );
    setAppliedProposals((prev) => {
      const next = new Set(prev);
      next.add(proposalKey);
      try {
        window.sessionStorage.setItem(
          `agentqa.applied.${activeSessionId}`,
          JSON.stringify(Array.from(next)),
        );
      } catch {
        return next;
      }
      return next;
    });
    await queryClient.invalidateQueries({ queryKey: ["cases", workspaceId] });
  }

  async function handleCancel() {
    if (!activeSessionId) {
      return;
    }
    try {
      await api.cancelChatSession(workspaceId, activeSessionId);
    } catch (error) {
      setErrorBanner(formatErrorMessage(error, "Không thể dừng lượt Chat"));
    }
  }

  const isEmpty = displayedMessages.length === 0 && localApprovals.length === 0;
  const activeProfileObj = (profilesQuery.data ?? []).find((p) => p.slug === selectedProfile);
  const activeConnectionObj = (connectionsQuery.data ?? []).find(
    (c) => c.connection_id === selectedConnectionId,
  );
  const activeProviderDef = (catalogQuery.data ?? []).find(
    (p) => p.provider_id === activeConnectionObj?.provider_id,
  );
  const activeCatalogModel = activeProviderDef?.curated_models.find(
    (m) => m.model_id === selectedModelId,
  );
  const availableVariants = useMemo(() => {
    if (!selectedModelId) {
      return [];
    }
    if (
      activeCatalogModel?.supported_variants &&
      activeCatalogModel.supported_variants.length > 0
    ) {
      return activeCatalogModel.supported_variants;
    }
    if (selectedConnectionId) {
      return ["low", "medium", "high", "max"];
    }
    return [];
  }, [activeCatalogModel, selectedConnectionId, selectedModelId]);
  const activeVariantKey =
    selectedConnectionId && selectedModelId ? `${selectedConnectionId}:${selectedModelId}` : "";
  const rawSavedVariant = activeVariantKey ? (variantMap[activeVariantKey] ?? null) : null;
  const activeVariant =
    rawSavedVariant && availableVariants.includes(rawSavedVariant) ? rawSavedVariant : null;

  function handleSelectVariant(next: string | null) {
    if (!activeVariantKey) return;
    saveModelVariant(activeVariantKey, next);
    setVariantMap((prev) => {
      const copy = { ...prev };
      if (next === null) {
        delete copy[activeVariantKey];
      } else {
        copy[activeVariantKey] = next;
      }
      return copy;
    });
  }

  const composerElement = (
    <ChatComposer
      key="composer"
      draftSessionId={activeSessionId}
      workspaceId={workspaceId}
      profiles={profilesQuery.data ?? []}
      activeProfileSlug={selectedProfile}
      onSelectProfile={(slug) => void handleSelectProfile(slug)}
      connections={connectionsQuery.data ?? []}
      catalog={catalogQuery.data ?? []}
      connectionId={selectedConnectionId}
      modelId={selectedModelId}
      variant={activeVariant}
      availableVariants={availableVariants}
      onSelectModel={(connId, modId) => void handleSelectModel(connId, modId)}
      onSelectVariant={handleSelectVariant}
      skills={skillsQuery.data ?? []}
      commands={commandsQuery.data ?? []}
      mentionCandidates={mentionCandidates}
      meter={localMeter}
      sending={sendMutation.isPending || approvalMutation.isPending}
      compacting={compactMutation.isPending}
      draftText={draftText}
      onConsumeDraft={() => setDraftText(null)}
      onSend={async (content, attachments, pins) => {
        await sendMutation.mutateAsync({ content, attachments, pins });
      }}
      onCancel={() => void handleCancel()}
      onCompact={() => compactMutation.mutate()}
      onOpenProviders={() =>
        void navigate({
          to: "/w/$workspaceId/settings/$section",
          params: { workspaceId, section: "providers" },
        })
      }
    />
  );

  if (isEmpty) {
    return (
      <div className="oc-new-session" data-testid="chat-page">
        <div key="dock" className="oc-new-session__inner" data-testid="chat-empty-state">
          <div className="oc-new-session__hero">
            <div className="oc-new-session__brand">
              <span className="oc-new-session__mark" aria-hidden="true">
                <svg width="20" height="20" viewBox="0 0 24 24" fill="none">
                  <rect
                    x="3"
                    y="3"
                    width="18"
                    height="18"
                    rx="5"
                    stroke="currentColor"
                    strokeWidth="1.8"
                  />
                  <path
                    d="M8.5 12.2L10.9 14.6L15.8 9.6"
                    stroke="currentColor"
                    strokeWidth="1.8"
                    strokeLinecap="round"
                    strokeLinejoin="round"
                  />
                </svg>
              </span>
              <h1 className="oc-new-session__wordmark">AgentQA</h1>
            </div>
            <p className="oc-new-session__subtitle">Bạn muốn kiểm thử điều gì hôm nay?</p>
          </div>

          {errorBanner ? (
            <div role="alert" className="oc-alert oc-alert--danger">
              {errorBanner}
            </div>
          ) : null}

          {composerElement}

          <div className="oc-new-session__suggestions">
            {QUICK_PROMPTS.map((item) => (
              <button
                key={item.title}
                type="button"
                data-variant="ghost"
                className="oc-suggestion-pill"
                onClick={() => setDraftText(item.prompt)}
              >
                {item.title}
              </button>
            ))}
          </div>
        </div>
      </div>
    );
  }

  return (
    <div className="oc-chat-layout" data-testid="chat-page">
      <header className="oc-chat-header">
        <div className="oc-chat-header__title-wrap">
          <h2 className="oc-chat-header__title">{activeSession?.title ?? "Phiên chat"}</h2>
          {activeProfileObj ? (
            <span className="badge mono" data-mode={activeProfileObj.base_mode}>
              {activeProfileObj.name}
            </span>
          ) : null}
        </div>
      </header>

      {errorBanner ? (
        <div role="alert" className="oc-alert oc-alert--danger">
          {errorBanner}
        </div>
      ) : null}

      <div className="oc-chat-scroll">
        <ChatTimeline
          workspaceId={workspaceId}
          messages={displayedMessages}
          pendingApprovals={localApprovals}
          resolvingApproval={approvalMutation.isPending}
          sending={sendMutation.isPending || approvalMutation.isPending}
          liveSteps={liveSteps}
          liveReplyText={liveReplyText}
          appliedProposals={appliedProposals}
          onDecideApproval={(approvalId, decision) =>
            approvalMutation.mutate({ approvalId, decision })
          }
          onApplyProposal={handleApplyProposal}
        />
        <div ref={timelineEndRef} />
      </div>

      <div key="dock" className="oc-chat-dock">
        {composerElement}
      </div>
    </div>
  );
}
