import { useEffect, useMemo, useState } from "react";

import type {
  ApprovalDecision,
  ChatMessagePart,
  ChatMessageSpec,
  ToolApprovalSpec,
} from "../../api/types";
import { ApprovalCard } from "./ApprovalCard";
import { DiffProposalCard } from "./DiffProposalCard";
import { InlineRunCard } from "./InlineRunCard";
import { MarkdownContent } from "./MarkdownContent";
import { ToolStepCard } from "./ToolStepCard";

export interface LiveActivityStep {
  id: string;
  kind: "thinking" | "tool";
  status: "running" | "done" | "error";
  label: string;
  startedAt: number;
  durationMs?: number;
  reasoningText?: string;
  toolName?: string;
  arguments?: Record<string, unknown>;
  outputPreview?: string;
}

type ActivityEntry =
  | { kind: "reasoning"; key: string; text: string; durationMs?: number }
  | { kind: "tool"; key: string; part: ChatMessagePart; resultPart?: ChatMessagePart | null };

interface GroupedTurn {
  key: string;
  role: ChatMessageSpec["role"];
  activity: ActivityEntry[];
  bodyParts: Array<{ key: string; messageId: string; idx: number; part: ChatMessagePart }>;
  attachments: Array<{ key: string; part: ChatMessagePart }>;
}

function formatDuration(ms: number | undefined): string {
  if (typeof ms !== "number" || !Number.isFinite(ms) || ms <= 0) {
    return "";
  }
  const sec = Math.max(1, Math.round(ms / 1000));
  if (sec < 60) {
    return `${sec}s`;
  }
  const mins = Math.floor(sec / 60);
  const rem = sec % 60;
  return rem > 0 ? `${mins}m ${rem}s` : `${mins}m`;
}

function toolCategoryLabel(toolName: string): string {
  if (toolName === "browser_decide_action") return "Phân loại";
  if (toolName.startsWith("browser_")) return "Trình duyệt";
  if (toolName.startsWith("propose_")) return "Đề xuất";
  if (toolName.startsWith("start_") || toolName === "cancel_active_run") return "Thực thi";
  if (toolName === "load_skill") return "Skill";
  if (toolName.startsWith("get_") || toolName.startsWith("list_") || toolName.startsWith("read_")) {
    return "Đọc";
  }
  if (toolName === "compare_runs") return "So sánh";
  if (toolName.startsWith("mcp.")) return "MCP";
  return "Công cụ";
}

function formatVietnameseList(items: string[]): string {
  if (items.length <= 1) return items[0] ?? "";
  if (items.length === 2) return `${items[0]} và ${items[1]}`;
  return `${items.slice(0, -1).join(", ")} và ${items[items.length - 1]}`;
}

function ThoughtRow({
  parts,
  streaming = false,
}: {
  parts: Array<{ key: string; text: string; durationMs?: number }>;
  streaming?: boolean;
}) {
  const [open, setOpen] = useState(false);
  const hasText = parts.some((p) => p.text.trim().length > 0);
  const totalMs = parts.reduce((sum, p) => sum + (p.durationMs ?? 0), 0);
  const durationLabel = formatDuration(totalMs);

  return (
    <div
      className="oc-thought-row"
      data-open={open ? "true" : "false"}
      data-testid="chat-reasoning-block"
    >
      <button
        type="button"
        data-variant="ghost"
        className="oc-basic-tool__trigger"
        aria-expanded={open}
        disabled={!hasText}
        onClick={() => {
          if (hasText) {
            setOpen((prev) => !prev);
          }
        }}
      >
        <span className={`oc-thought-row__verb${streaming ? " oc-shimmer" : ""}`}>
          {streaming ? "Đang suy nghĩ" : "Suy nghĩ"}
        </span>
        {!streaming && durationLabel ? (
          <span className="oc-thought-row__elapsed">{durationLabel}</span>
        ) : null}
        {hasText ? (
          <span className="oc-basic-tool__arrow" aria-hidden="true">
            {open ? "▾" : "▸"}
          </span>
        ) : null}
      </button>
      {open && hasText ? (
        <div className="oc-thought-row__body">
          {parts.map((part) =>
            part.text.trim() ? (
              <div key={part.key} className="oc-thought-markdown">
                <MarkdownContent content={part.text} />
              </div>
            ) : null,
          )}
        </div>
      ) : null}
    </div>
  );
}

function summarizeActivity(entries: ActivityEntry[]): { prefix: string; strong: string } {
  const toolEntries = entries.filter(
    (e): e is Extract<ActivityEntry, { kind: "tool" }> => e.kind === "tool",
  );
  const categories: string[] = [];
  for (const entry of toolEntries) {
    const name = String(entry.part.data?.tool_name ?? "");
    const label = toolCategoryLabel(name);
    if (!categories.includes(label)) {
      categories.push(label);
    }
  }
  if (toolEntries.length > 0) {
    return {
      prefix: "Đã sử dụng",
      strong: `${toolEntries.length} ${formatVietnameseList(categories)}`,
    };
  }
  return { prefix: "Suy nghĩ", strong: `${entries.length} bước` };
}

function ContextGroup({ workspaceId, entries }: { workspaceId: string; entries: ActivityEntry[] }) {
  const [open, setOpen] = useState(false);

  const allThoughts = entries.every((entry) => entry.kind === "reasoning");
  if (allThoughts) {
    return (
      <ThoughtRow
        parts={entries.map((entry) => ({
          key: entry.key,
          text: entry.text,
          durationMs: entry.durationMs,
        }))}
      />
    );
  }

  if (entries.length === 1 && entries[0].kind === "tool") {
    return (
      <ToolStepCard
        workspaceId={workspaceId}
        part={entries[0].part}
        resultPart={entries[0].resultPart}
      />
    );
  }

  const collapsedItems: Array<
    | {
        kind: "thoughts";
        key: string;
        parts: Array<{ key: string; text: string; durationMs?: number }>;
      }
    | Extract<ActivityEntry, { kind: "tool" }>
  > = [];
  for (const entry of entries) {
    const prev = collapsedItems[collapsedItems.length - 1];
    if (entry.kind === "reasoning") {
      if (prev && prev.kind === "thoughts") {
        prev.parts.push({ key: entry.key, text: entry.text, durationMs: entry.durationMs });
      } else {
        collapsedItems.push({
          kind: "thoughts",
          key: entry.key,
          parts: [{ key: entry.key, text: entry.text, durationMs: entry.durationMs }],
        });
      }
    } else {
      collapsedItems.push(entry);
    }
  }

  const { prefix, strong } = summarizeActivity(entries);

  return (
    <div
      className="oc-context-group"
      data-open={open ? "true" : "false"}
      data-testid="chat-steps-group"
    >
      <button
        type="button"
        data-variant="ghost"
        className="oc-basic-tool__trigger oc-context-group__trigger"
        aria-expanded={open}
        data-testid="chat-steps-group-toggle"
        onClick={() => setOpen((prev) => !prev)}
      >
        <span className="oc-context-group__prefix">{prefix}</span>
        <span className="oc-context-group__strong">{strong}</span>
        <span className="oc-basic-tool__arrow" aria-hidden="true">
          {open ? "▾" : "▸"}
        </span>
      </button>
      {open ? (
        <div className="oc-context-group__list">
          {collapsedItems.map((item) =>
            item.kind === "thoughts" ? (
              <ThoughtRow key={item.key} parts={item.parts} />
            ) : (
              <ToolStepCard
                key={item.key}
                workspaceId={workspaceId}
                part={item.part}
                resultPart={item.resultPart}
              />
            ),
          )}
        </div>
      ) : null}
    </div>
  );
}

function LiveStepRow({ step, now }: { step: LiveActivityStep; now: number }) {
  const [userToggled, setUserToggled] = useState<boolean | null>(null);
  const elapsed = step.durationMs ?? Math.max(0, now - step.startedAt);
  const durLabel = formatDuration(elapsed);

  if (step.kind === "thinking") {
    const hasText = Boolean(step.reasoningText && step.reasoningText.trim());
    const isRunning = step.status === "running";
    const open = userToggled !== null ? userToggled : isRunning && hasText;
    return (
      <div
        className="oc-thought-row"
        data-open={open ? "true" : "false"}
        data-testid="chat-live-thinking"
      >
        <button
          type="button"
          data-variant="ghost"
          className="oc-basic-tool__trigger"
          aria-expanded={open}
          disabled={!hasText}
          onClick={() => {
            if (hasText) {
              setUserToggled((prev) => !(prev !== null ? prev : isRunning && hasText));
            }
          }}
        >
          <span className={`oc-thought-row__verb${isRunning ? " oc-shimmer" : ""}`}>
            {isRunning ? "Đang suy nghĩ" : "Suy nghĩ"}
          </span>
          {durLabel ? <span className="oc-thought-row__elapsed">{durLabel}</span> : null}
          {hasText ? (
            <span className="oc-basic-tool__arrow" aria-hidden="true">
              {open ? "▾" : "▸"}
            </span>
          ) : null}
        </button>
        {open && hasText ? (
          <div className="oc-thought-row__body">
            <div className="oc-thought-markdown">
              <MarkdownContent content={step.reasoningText ?? ""} />
            </div>
          </div>
        ) : null}
      </div>
    );
  }

  const hasDetail = Boolean(
    (step.arguments && Object.keys(step.arguments).length > 0) || step.outputPreview,
  );
  const open = userToggled ?? false;
  return (
    <div
      className={`oc-basic-tool ${step.status === "error" ? "oc-basic-tool--error" : ""}`}
      data-open={open ? "true" : "false"}
    >
      <button
        type="button"
        data-variant="ghost"
        className="oc-basic-tool__trigger"
        aria-expanded={open}
        disabled={!hasDetail}
        onClick={() => {
          if (hasDetail) {
            setUserToggled((prev) => !(prev ?? false));
          }
        }}
      >
        <span className="oc-basic-tool__verb">{toolCategoryLabel(step.toolName ?? "tool")}</span>
        <span
          className={`oc-basic-tool__title mono${step.status === "running" ? " oc-shimmer" : ""}`}
        >
          {step.toolName ?? "tool"}
        </span>
        {step.status === "error" ? <span className="oc-basic-tool__error-tag">Lỗi</span> : null}
        {hasDetail ? (
          <span className="oc-basic-tool__arrow" aria-hidden="true">
            {open ? "▾" : "▸"}
          </span>
        ) : null}
      </button>
      {open && hasDetail ? (
        <div className="oc-basic-tool__body stack">
          {step.arguments && Object.keys(step.arguments).length > 0 ? (
            <div className="stack" style={{ gap: 4 }}>
              <span className="oc-card__section-label">Tham số</span>
              <pre className="mono oc-card__pre">{JSON.stringify(step.arguments, null, 2)}</pre>
            </div>
          ) : null}
          {step.outputPreview ? (
            <div className="stack" style={{ gap: 4 }}>
              <span className="oc-card__section-label">Kết quả</span>
              <pre className="mono oc-card__pre">{step.outputPreview}</pre>
            </div>
          ) : null}
        </div>
      ) : null}
    </div>
  );
}

function groupMessagesIntoTurns(messages: ChatMessageSpec[]): GroupedTurn[] {
  const turns: GroupedTurn[] = [];
  for (const message of messages) {
    const parts = Array.isArray(message.parts) ? message.parts : [];
    const attachments = parts
      .filter((part) => part.type === "attachment")
      .map((part, idx) => ({ key: `${message.message_id}-att-${idx}`, part }));
    const contentParts = parts.filter((part) => part.type !== "attachment");

    const resultByCallId = new Map<string, ChatMessagePart>();
    const pairedResultIndices = new Set<number>();
    contentParts.forEach((part, idx) => {
      if (part.type === "tool_result") {
        const cid = typeof part.data?.tool_call_id === "string" ? part.data.tool_call_id : "";
        if (cid) {
          const hasMatchingCall = contentParts.some(
            (other) => other.type === "tool_call" && other.data?.tool_call_id === cid,
          );
          if (hasMatchingCall) {
            resultByCallId.set(cid, part);
            pairedResultIndices.add(idx);
          }
        }
      }
    });

    const activity: ActivityEntry[] = [];
    const bodyParts: Array<{ key: string; messageId: string; idx: number; part: ChatMessagePart }> =
      [];

    contentParts.forEach((part, idx) => {
      if (pairedResultIndices.has(idx)) {
        return;
      }
      const key = `${message.message_id}-${idx}`;
      if (message.role === "assistant" && part.type === "reasoning" && part.text) {
        const durationMs =
          typeof part.data?.duration_ms === "number" ? part.data.duration_ms : undefined;
        activity.push({ kind: "reasoning", key, text: part.text, durationMs });
        return;
      }
      if (message.role === "assistant" && part.type === "tool_call") {
        const cid = typeof part.data?.tool_call_id === "string" ? part.data.tool_call_id : "";
        activity.push({
          kind: "tool",
          key,
          part,
          resultPart: cid ? resultByCallId.get(cid) : undefined,
        });
        return;
      }
      if (message.role === "assistant" && part.type === "tool_result") {
        activity.push({ kind: "tool", key, part, resultPart: null });
        return;
      }
      bodyParts.push({ key, messageId: message.message_id, idx, part });
    });

    const prev = turns[turns.length - 1];
    if (
      message.role === "assistant" &&
      prev &&
      prev.role === "assistant" &&
      prev.bodyParts.length === 0
    ) {
      prev.activity.push(...activity);
      prev.bodyParts.push(...bodyParts);
      prev.attachments.push(...attachments);
    } else {
      turns.push({
        key: message.message_id,
        role: message.role,
        activity,
        bodyParts,
        attachments,
      });
    }
  }
  return turns;
}

export function ChatTimeline({
  workspaceId,
  messages,
  pendingApprovals,
  resolvingApproval,
  sending,
  liveSteps = [],
  liveReplyText = "",
  appliedProposals,
  onDecideApproval,
  onApplyProposal,
}: {
  workspaceId: string;
  messages: ChatMessageSpec[];
  pendingApprovals: ToolApprovalSpec[];
  resolvingApproval: boolean;
  sending?: boolean;
  liveSteps?: LiveActivityStep[];
  liveReplyText?: string;
  appliedProposals?: Set<string>;
  onDecideApproval: (approvalId: string, decision: ApprovalDecision) => void;
  onApplyProposal: (
    proposalKey: string,
    kind: string,
    payload: Record<string, unknown>,
    expectedEditVersion: number | null,
  ) => Promise<void>;
}) {
  const [now, setNow] = useState(() => Date.now());

  useEffect(() => {
    if (!sending) {
      return;
    }
    setNow(Date.now());
    const id = window.setInterval(() => setNow(Date.now()), 250);
    return () => window.clearInterval(id);
  }, [sending]);

  const turns = useMemo(() => groupMessagesIntoTurns(messages), [messages]);

  const activeLiveStep = liveSteps.find((s) => s.status === "running");
  const statusLabel = activeLiveStep
    ? activeLiveStep.kind === "tool" && activeLiveStep.toolName
      ? `Đang chạy ${activeLiveStep.toolName}…`
      : "Đang suy nghĩ…"
    : "Đang suy nghĩ…";

  return (
    <div className="oc-timeline" data-testid="chat-timeline">
      {turns.map((turn) => {
        const isUser = turn.role === "user";
        const isSystem = turn.role === "system";

        return (
          <article
            key={turn.key}
            className={`oc-turn ${isUser ? "oc-turn--user" : isSystem ? "oc-turn--system" : "oc-turn--assistant"}`}
            data-testid={`chat-message-${turn.role}`}
          >
            <div className="oc-turn__body">
              {turn.activity.length > 0 ? (
                <ContextGroup workspaceId={workspaceId} entries={turn.activity} />
              ) : null}

              {turn.bodyParts.map(({ key, messageId, idx, part }) => {
                if (part.type === "compaction_marker") {
                  return (
                    <div key={key} className="oc-compaction" data-testid="compaction-marker">
                      <strong>Đã nén ngữ cảnh</strong>
                      {part.text ? <p>{part.text}</p> : null}
                    </div>
                  );
                }
                if (part.type === "skill_loaded") {
                  const slug = String(part.data?.slug ?? part.text ?? "skill");
                  return (
                    <span key={key} className="oc-inline-chip mono">
                      @skill:{slug}
                    </span>
                  );
                }
                if (part.type === "context_chip") {
                  const label = String(part.data?.label ?? part.text ?? "");
                  return label ? (
                    <span key={key} className="oc-inline-chip mono">
                      {label}
                    </span>
                  ) : null;
                }
                if (part.type === "diff_proposal") {
                  const proposalKey = `${messageId}:${idx}`;
                  return (
                    <DiffProposalCard
                      key={key}
                      part={part}
                      initiallyApplied={appliedProposals?.has(proposalKey) ?? false}
                      onApply={(kind, payload, expectedEditVersion) =>
                        onApplyProposal(proposalKey, kind, payload, expectedEditVersion)
                      }
                    />
                  );
                }
                if (part.type === "run_card" || part.type === "verdict_card") {
                  return <InlineRunCard key={key} workspaceId={workspaceId} part={part} />;
                }
                if (part.type === "error") {
                  return (
                    <div
                      key={key}
                      className="oc-card oc-card--danger"
                      data-testid="chat-error-part"
                    >
                      <strong className="oc-card__title">Bị chặn / Lỗi</strong>
                      <p style={{ margin: "4px 0 0" }}>
                        {part.text ?? "Không thể thực hiện công cụ."}
                      </p>
                    </div>
                  );
                }
                if (part.type === "approval_card") {
                  return null;
                }
                const text = part.text ?? "";
                if (!text) {
                  return null;
                }
                if (isUser) {
                  return (
                    <div key={key} className="oc-user-text">
                      {text}
                    </div>
                  );
                }
                return <MarkdownContent key={key} content={text} />;
              })}

              {turn.attachments.length > 0 ? (
                <div className="oc-attachments">
                  {turn.attachments.map(({ key, part }) => {
                    const data = part.data ?? {};
                    const name = String(data.name ?? part.text ?? "tệp đính kèm");
                    const isImage = Boolean(data.is_image);
                    const dataUrl = typeof data.data_url === "string" ? data.data_url : null;
                    return (
                      <div key={key} className="oc-attachment-chip">
                        {isImage && dataUrl ? (
                          <img src={dataUrl} alt={name} className="oc-attachment-thumb" />
                        ) : null}
                        <span className="mono">{name}</span>
                      </div>
                    );
                  })}
                </div>
              ) : null}
            </div>
          </article>
        );
      })}

      {sending ? (
        <div
          className="oc-live-trace"
          role="status"
          aria-live="polite"
          data-testid="chat-live-trace"
        >
          {liveSteps.length > 0 ? (
            <div className="oc-context-group__list">
              {liveSteps.map((step) => (
                <LiveStepRow key={step.id} step={step} now={now} />
              ))}
            </div>
          ) : !liveReplyText ? (
            <div className="oc-status-lane">
              <span className="oc-shimmer">{statusLabel}</span>
            </div>
          ) : null}
          {liveReplyText ? (
            <div className="oc-live-reply">
              <MarkdownContent content={liveReplyText} />
            </div>
          ) : null}
        </div>
      ) : null}

      {pendingApprovals.map((approval) => (
        <ApprovalCard
          key={approval.approval_id}
          approval={approval}
          submitting={resolvingApproval}
          onDecide={onDecideApproval}
        />
      ))}
    </div>
  );
}
