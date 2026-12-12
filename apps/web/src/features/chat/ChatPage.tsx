import { useEffect, useMemo, useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useNavigate } from "@tanstack/react-router";

import { ApiClientError } from "../../api/client";
import { useApi } from "../../api/context";
import type {
  ApprovalDecision,
  ChatAttachment,
  ChatMessagePart,
  ChatMessageSpec,
  ContextPin,
  ContextWindowMeter,
  ToolApprovalSpec,
} from "../../api/types";
import { useInspectorState } from "../../app/shell/inspector-context";
import { ChatComposer, type MentionCandidate } from "./ChatComposer";
import { ChatTimeline } from "./ChatTimeline";

export function ChatPage({ workspaceId, sessionId }: { workspaceId: string; sessionId?: string }) {
  const api = useApi();
  const navigate = useNavigate();
  const queryClient = useQueryClient();
  const { setState: setInspectorState } = useInspectorState();

  const [activeSessionId, setActiveSessionId] = useState<string | undefined>(sessionId);
  const [selectedProfile, setSelectedProfile] = useState<string>("build");
  const [selectedConnectionId, setSelectedConnectionId] = useState<string | null>(null);
  const [selectedModelId, setSelectedModelId] = useState<string | null>(null);
  const [localMessages, setLocalMessages] = useState<ChatMessageSpec[]>([]);
  const [localApprovals, setLocalApprovals] = useState<ToolApprovalSpec[]>([]);
  const [localMeter, setLocalMeter] = useState<ContextWindowMeter | null>(null);
  const [errorBanner, setErrorBanner] = useState<string | null>(null);

  useEffect(() => {
    setActiveSessionId(sessionId);
    if (!sessionId) {
      setLocalMessages([]);
      setLocalApprovals([]);
      setLocalMeter(null);
    }
  }, [sessionId]);

  const settingsQuery = useQuery({
    queryKey: ["agent-settings", workspaceId],
    queryFn: () => api.getAgentSettings(workspaceId),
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
  });

  useEffect(() => {
    if (sessionQuery.data) {
      setLocalMessages(sessionQuery.data.messages);
      setLocalApprovals(sessionQuery.data.pending_approvals);
      setLocalMeter(sessionQuery.data.meter);
      setSelectedProfile(sessionQuery.data.session.profile_slug);
      setSelectedConnectionId(sessionQuery.data.session.llm_connection_id ?? null);
      setSelectedModelId(sessionQuery.data.session.llm_model_id ?? null);
    } else if (settingsQuery.data && !activeSessionId) {
      setSelectedProfile(settingsQuery.data.default_profile_slug || "build");
    }
  }, [activeSessionId, sessionQuery.data, settingsQuery.data]);

  const activeSession = sessionQuery.data?.session ?? null;

  useEffect(() => {
    const allParts: ChatMessagePart[] = localMessages.flatMap((m) => m.parts);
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
      items.push({ kind: "case", ref: c.logical_key, label: `Ca kiểm thử ${c.logical_key}` });
    }
    for (const r of requirementsQuery.data ?? []) {
      items.push({ kind: "requirement", ref: r.logical_key, label: `Yêu cầu ${r.logical_key}` });
    }
    for (const s of suitesQuery.data ?? []) {
      items.push({ kind: "suite", ref: s.logical_key, label: `Bộ ca ${s.logical_key}` });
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
      let sid = activeSessionId;
      if (!sid) {
        const created = await api.createChatSession(workspaceId, {
          title: content.slice(0, 60),
          profile_slug: selectedProfile,
          llm_connection_id: selectedConnectionId,
          llm_model_id: selectedModelId,
          pinned_context: pins,
        });
        sid = created.session_id;
        setActiveSessionId(sid);
        void navigate({
          to: "/w/$workspaceId/chat/$sessionId",
          params: { workspaceId, sessionId: sid },
        });
      }
      const turn = await api.sendChatMessage(workspaceId, sid, { content, attachments, pins });
      return { sid, turn };
    },
    onSuccess: async ({ sid, turn }) => {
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
      await queryClient.invalidateQueries({ queryKey: ["chat-sessions", workspaceId] });
      await queryClient.invalidateQueries({ queryKey: ["chat-session", workspaceId, sid] });
    },
    onError: (error) => {
      setErrorBanner(error instanceof ApiClientError ? error.message : "Gửi tin nhắn thất bại");
    },
  });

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
      setErrorBanner(error instanceof ApiClientError ? error.message : "Không thể xử lý phê duyệt");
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
      setErrorBanner(error instanceof ApiClientError ? error.message : "Nén ngữ cảnh thất bại");
    },
  });

  async function handleSelectProfile(slug: string) {
    setSelectedProfile(slug);
    if (activeSessionId) {
      try {
        await api.updateChatSession(workspaceId, activeSessionId, { profile_slug: slug });
        await queryClient.invalidateQueries({
          queryKey: ["chat-session", workspaceId, activeSessionId],
        });
      } catch (error) {
        setErrorBanner(error instanceof ApiClientError ? error.message : "Không thể đổi profile");
      }
    }
  }

  async function handleSelectModel(connId: string | null, modId: string | null) {
    setSelectedConnectionId(connId);
    setSelectedModelId(modId);
    if (activeSessionId) {
      try {
        await api.updateChatSession(workspaceId, activeSessionId, {
          llm_connection_id: connId,
          llm_model_id: modId,
        });
      } catch (error) {
        setErrorBanner(error instanceof ApiClientError ? error.message : "Không thể đổi model");
      }
    }
  }

  async function handleApplyProposal(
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
    await queryClient.invalidateQueries({ queryKey: ["cases", workspaceId] });
  }

  async function handleCancel() {
    if (!activeSessionId) {
      return;
    }
    try {
      await api.cancelChatSession(workspaceId, activeSessionId);
    } catch {
      return;
    }
  }

  return (
    <div
      className="stack"
      data-testid="chat-page"
      style={{ gap: 12, maxWidth: 980, margin: "0 auto", width: "100%" }}
    >
      <header className="row" style={{ justifyContent: "space-between", alignItems: "center" }}>
        <div>
          <h2 style={{ margin: 0 }}>{activeSession?.title ?? "Phiên chat mới"}</h2>
          <p className="muted" style={{ margin: "2px 0 0", fontSize: "0.85rem" }}>
            AgentQA Runtime · mọi kết luận Pass/Fail đi qua RunCoordinator + Verify độc lập
          </p>
        </div>
      </header>

      {errorBanner ? (
        <div
          role="alert"
          className="panel"
          style={{ padding: 10, borderLeft: "3px solid var(--danger, #ef4444)" }}
        >
          {errorBanner}
        </div>
      ) : null}

      <ChatTimeline
        workspaceId={workspaceId}
        messages={localMessages}
        pendingApprovals={localApprovals}
        resolvingApproval={approvalMutation.isPending}
        onDecideApproval={(approvalId, decision) =>
          approvalMutation.mutate({ approvalId, decision })
        }
        onApplyProposal={handleApplyProposal}
      />

      <ChatComposer
        profiles={profilesQuery.data ?? []}
        activeProfileSlug={selectedProfile}
        onSelectProfile={(slug) => void handleSelectProfile(slug)}
        connections={connectionsQuery.data ?? []}
        catalog={catalogQuery.data ?? []}
        connectionId={selectedConnectionId}
        modelId={selectedModelId}
        onSelectModel={(connId, modId) => void handleSelectModel(connId, modId)}
        skills={skillsQuery.data ?? []}
        commands={commandsQuery.data ?? []}
        mentionCandidates={mentionCandidates}
        meter={localMeter}
        sending={sendMutation.isPending}
        compacting={compactMutation.isPending}
        onSend={async (content, attachments, pins) => {
          await sendMutation.mutateAsync({ content, attachments, pins });
        }}
        onCancel={() => void handleCancel()}
        onCompact={() => compactMutation.mutate()}
      />
    </div>
  );
}
