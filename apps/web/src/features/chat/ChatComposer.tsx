import { useEffect, useMemo, useRef, useState } from "react";

import type {
  AgentProfileSpec,
  ChatAttachment,
  ContextPin,
  ContextWindowMeter,
  MentionKind,
  ProviderConnectionSpec,
  ProviderDefinition,
  SkillSpec,
  SlashCommandSpec,
} from "../../api/types";
import { useInspectorState } from "../../app/shell/inspector-context";
import { ModelPicker } from "../providers/ModelPicker";
import { ContextMeter } from "./ContextMeter";

export interface MentionCandidate {
  kind: MentionKind;
  ref: string;
  label: string;
}

export function ChatComposer({
  profiles,
  activeProfileSlug,
  onSelectProfile,
  connections,
  catalog,
  connectionId,
  modelId,
  onSelectModel,
  skills,
  commands,
  mentionCandidates,
  meter,
  sending,
  compacting,
  onSend,
  onCancel,
  onCompact,
}: {
  profiles: AgentProfileSpec[];
  activeProfileSlug: string;
  onSelectProfile: (slug: string) => void;
  connections: ProviderConnectionSpec[];
  catalog: ProviderDefinition[];
  connectionId: string | null;
  modelId: string | null;
  onSelectModel: (connectionId: string | null, modelId: string | null) => void;
  skills: SkillSpec[];
  commands: SlashCommandSpec[];
  mentionCandidates: MentionCandidate[];
  meter: ContextWindowMeter | null | undefined;
  sending: boolean;
  compacting: boolean;
  onSend: (content: string, attachments: ChatAttachment[], pins: ContextPin[]) => Promise<void>;
  onCancel: () => void;
  onCompact: () => void;
}) {
  const [text, setText] = useState("");
  const [attachments, setAttachments] = useState<ChatAttachment[]>([]);
  const [pins, setPins] = useState<ContextPin[]>([]);
  const [showMentions, setShowMentions] = useState(false);
  const [showCommands, setShowCommands] = useState(false);
  const fileInputRef = useRef<HTMLInputElement | null>(null);
  const { pendingInsertion, consumeInsertion } = useInspectorState();

  useEffect(() => {
    if (!pendingInsertion) {
      return;
    }
    setText((prev) => `${prev}${prev && !prev.endsWith(" ") ? " " : ""}${pendingInsertion} `);
    consumeInsertion();
  }, [pendingInsertion, consumeInsertion]);

  const allMentions = useMemo<MentionCandidate[]>(() => {
    const skillItems: MentionCandidate[] = skills
      .filter((s) => s.enabled)
      .map((s) => ({ kind: "skill", ref: s.slug, label: `${s.name} (@skill:${s.slug})` }));
    return [...skillItems, ...mentionCandidates];
  }, [mentionCandidates, skills]);

  const activeProfile = profiles.find((p) => p.slug === activeProfileSlug);

  function handleTextChange(next: string) {
    setText(next);
    if (next.endsWith("@")) {
      setShowMentions(true);
      setShowCommands(false);
    } else if (next === "/") {
      setShowCommands(true);
      setShowMentions(false);
    } else if (!next.includes("@")) {
      setShowMentions(false);
    }
    if (!next.startsWith("/")) {
      setShowCommands(false);
    }
  }

  function insertMention(candidate: MentionCandidate) {
    const token = `@${candidate.kind}:${candidate.ref}`;
    setText((prev) => {
      const cleaned = prev.endsWith("@") ? prev.slice(0, -1) : prev;
      return `${cleaned}${cleaned && !cleaned.endsWith(" ") ? " " : ""}${token} `;
    });
    setPins((prev) =>
      prev.some((p) => p.kind === candidate.kind && p.ref === candidate.ref)
        ? prev
        : [...prev, { kind: candidate.kind, ref: candidate.ref, label: candidate.label }],
    );
    setShowMentions(false);
  }

  function insertCommand(cmd: SlashCommandSpec) {
    setText(`/${cmd.slug} `);
    setShowCommands(false);
  }

  async function handleFileSelect(files: FileList | null) {
    if (!files || files.length === 0) {
      return;
    }
    const added: ChatAttachment[] = [];
    for (const file of Array.from(files)) {
      let excerpt: string | null = null;
      if (
        file.type.startsWith("text/") ||
        file.name.endsWith(".json") ||
        file.name.endsWith(".md")
      ) {
        excerpt = (await file.text()).slice(0, 2000);
      }
      added.push({
        name: file.name,
        media_type: file.type || "application/octet-stream",
        size_bytes: file.size,
        text_excerpt: excerpt,
      });
    }
    setAttachments((prev) => [...prev, ...added]);
  }

  async function handleSubmit() {
    const trimmed = text.trim();
    if (!trimmed || sending) {
      return;
    }
    const currentAttachments = attachments;
    const currentPins = pins;
    setText("");
    setAttachments([]);
    setPins([]);
    setShowMentions(false);
    setShowCommands(false);
    await onSend(trimmed, currentAttachments, currentPins);
  }

  return (
    <section className="panel" data-testid="chat-composer" style={{ padding: 12 }}>
      <div className="stack" style={{ gap: 8 }}>
        <div
          className="row"
          style={{
            justifyContent: "space-between",
            alignItems: "center",
            flexWrap: "wrap",
            gap: 8,
          }}
        >
          <div className="row" style={{ alignItems: "center", gap: 8, flexWrap: "wrap" }}>
            <label className="row" style={{ alignItems: "center", gap: 6 }}>
              <span className="muted" style={{ fontSize: "0.82rem" }}>
                Profile
              </span>
              <select
                aria-label="Chọn Agent Profile"
                data-testid="chat-profile-select"
                value={activeProfileSlug}
                onChange={(event) => onSelectProfile(event.target.value)}
              >
                {profiles.map((profile) => (
                  <option key={profile.slug} value={profile.slug}>
                    {profile.name} ({profile.base_mode})
                  </option>
                ))}
              </select>
            </label>
            {activeProfile?.base_mode === "plan" ? (
              <span
                className="mono"
                data-testid="plan-mode-badge"
                style={{
                  fontSize: "0.75rem",
                  padding: "2px 6px",
                  borderRadius: 4,
                  border: "1px solid var(--warning, #f59e0b)",
                }}
              >
                Chỉ đọc (Plan)
              </span>
            ) : null}
            <ModelPicker
              role="llm"
              label="Model"
              connections={connections}
              catalog={catalog}
              selectedConnectionId={connectionId}
              selectedModelId={modelId}
              onSelect={(connId, modId) => onSelectModel(connId, modId)}
              testId="chat-model-picker"
            />
          </div>
          <ContextMeter meter={meter} compacting={compacting} onCompact={onCompact} />
        </div>

        {pins.length > 0 || attachments.length > 0 ? (
          <div className="row" style={{ gap: 6, flexWrap: "wrap" }}>
            {pins.map((pin) => (
              <button
                key={`${pin.kind}:${pin.ref}`}
                type="button"
                data-variant="ghost"
                onClick={() =>
                  setPins((prev) => prev.filter((p) => !(p.kind === pin.kind && p.ref === pin.ref)))
                }
                style={{ fontSize: "0.78rem", padding: "2px 8px" }}
              >
                @{pin.kind}:{pin.ref} ×
              </button>
            ))}
            {attachments.map((att, idx) => (
              <button
                key={`${att.name}-${idx}`}
                type="button"
                data-variant="ghost"
                onClick={() => setAttachments((prev) => prev.filter((_, i) => i !== idx))}
                style={{ fontSize: "0.78rem", padding: "2px 8px" }}
              >
                📎 {att.name} ×
              </button>
            ))}
          </div>
        ) : null}

        {showMentions ? (
          <div
            className="panel"
            data-testid="mention-popover"
            style={{ padding: 8, maxHeight: 180, overflowY: "auto" }}
          >
            <strong style={{ fontSize: "0.8rem" }}>Chèn ngữ cảnh (@)</strong>
            <div className="stack" style={{ gap: 4, marginTop: 6 }}>
              {allMentions.map((item) => (
                <button
                  key={`${item.kind}:${item.ref}`}
                  type="button"
                  data-variant="ghost"
                  onClick={() => insertMention(item)}
                  style={{ textAlign: "left", justifyContent: "flex-start", padding: "4px 8px" }}
                >
                  <span className="mono">
                    @{item.kind}:{item.ref}
                  </span>{" "}
                  — {item.label}
                </button>
              ))}
            </div>
          </div>
        ) : null}

        {showCommands ? (
          <div
            className="panel"
            data-testid="slash-command-menu"
            style={{ padding: 8, maxHeight: 180, overflowY: "auto" }}
          >
            <strong style={{ fontSize: "0.8rem" }}>Lệnh nhanh (/)</strong>
            <div className="stack" style={{ gap: 4, marginTop: 6 }}>
              {commands
                .filter((cmd) => cmd.enabled)
                .map((cmd) => (
                  <button
                    key={cmd.slug}
                    type="button"
                    data-variant="ghost"
                    onClick={() => insertCommand(cmd)}
                    style={{ textAlign: "left", justifyContent: "flex-start", padding: "4px 8px" }}
                  >
                    <span className="mono">/{cmd.slug}</span> — {cmd.description}
                  </button>
                ))}
            </div>
          </div>
        ) : null}

        <textarea
          aria-label="Nhập tin nhắn cho Agent"
          data-testid="chat-input"
          rows={3}
          placeholder="Nhập yêu cầu QA... Dùng @ để gắn @case/@req/@skill, / để mở lệnh nhanh"
          value={text}
          onChange={(event) => handleTextChange(event.target.value)}
          onKeyDown={(event) => {
            if (event.key === "Enter" && !event.shiftKey) {
              event.preventDefault();
              void handleSubmit();
            }
          }}
        />

        <div className="row" style={{ justifyContent: "space-between", alignItems: "center" }}>
          <div className="row" style={{ gap: 6 }}>
            <button
              type="button"
              data-variant="ghost"
              data-testid="open-mentions-button"
              onClick={() => {
                setShowMentions((prev) => !prev);
                setShowCommands(false);
              }}
            >
              @ Ngữ cảnh
            </button>
            <button
              type="button"
              data-variant="ghost"
              data-testid="open-commands-button"
              onClick={() => {
                setShowCommands((prev) => !prev);
                setShowMentions(false);
              }}
            >
              / Lệnh
            </button>
            <button
              type="button"
              data-variant="ghost"
              data-testid="attach-file-button"
              onClick={() => fileInputRef.current?.click()}
            >
              📎 Đính kèm
            </button>
            <input
              ref={fileInputRef}
              type="file"
              multiple
              style={{ display: "none" }}
              onChange={(event) => void handleFileSelect(event.target.files)}
            />
          </div>
          <div className="row" style={{ gap: 8 }}>
            {sending ? (
              <button
                type="button"
                data-variant="ghost"
                data-testid="chat-stop-button"
                onClick={onCancel}
              >
                Dừng
              </button>
            ) : null}
            <button
              type="button"
              data-variant="primary"
              data-testid="chat-send-button"
              disabled={sending || text.trim() === ""}
              onClick={() => void handleSubmit()}
            >
              {sending ? "Đang xử lý…" : "Gửi"}
            </button>
          </div>
        </div>
      </div>
    </section>
  );
}
