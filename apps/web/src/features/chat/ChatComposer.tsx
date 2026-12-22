import { useQueryClient } from "@tanstack/react-query";
import * as DropdownMenu from "@radix-ui/react-dropdown-menu";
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
import {
  ArrowUpIcon,
  AtSignIcon,
  PaperclipIcon,
  PlusIcon,
  SquareStopIcon,
  TerminalIcon,
} from "../../components/Icons";
import { SelectMenu } from "../../components/SelectMenu";
import { ModelPicker } from "../providers/ModelPicker";
import { ContextMeter } from "./ContextMeter";

const VARIANT_LABELS: Record<string, string> = {
  default: "Mặc định",
  none: "Tắt",
  minimal: "Tối thiểu",
  low: "Low",
  medium: "Medium",
  high: "High",
  xhigh: "XHigh",
  max: "Max",
};

function formatVariantLabel(variant: string): string {
  return VARIANT_LABELS[variant] ?? variant.charAt(0).toUpperCase() + variant.slice(1);
}

export interface MentionCandidate {
  kind: MentionKind;
  refId: string;
  label: string;
}

function readFileAsDataUrl(file: File): Promise<string> {
  return new Promise((resolve, reject) => {
    const reader = new FileReader();
    reader.onload = () => resolve(String(reader.result ?? ""));
    reader.onerror = () => reject(reader.error ?? new Error("Không đọc được tệp"));
    reader.readAsDataURL(file);
  });
}

export function ChatComposer({
  workspaceId,
  draftSessionId,
  profiles,
  activeProfileSlug,
  onSelectProfile,
  connections,
  catalog,
  connectionId,
  modelId,
  variant,
  availableVariants,
  onSelectModel,
  onSelectVariant,
  skills,
  commands,
  mentionCandidates,
  meter,
  sending,
  compacting,
  draftText,
  onConsumeDraft,
  onSend,
  onCancel,
  onCompact,
  onOpenProviders,
}: {
  workspaceId?: string;
  draftSessionId?: string;
  profiles: AgentProfileSpec[];
  activeProfileSlug: string;
  onSelectProfile: (slug: string) => void;
  connections: ProviderConnectionSpec[];
  catalog: ProviderDefinition[];
  connectionId: string | null;
  modelId: string | null;
  variant?: string | null;
  availableVariants?: string[];
  onSelectModel: (connectionId: string | null, modelId: string | null) => void;
  onSelectVariant?: (variant: string | null) => void;
  skills: SkillSpec[];
  commands: SlashCommandSpec[];
  mentionCandidates: MentionCandidate[];
  meter: ContextWindowMeter | null | undefined;
  sending: boolean;
  compacting: boolean;
  draftText?: string | null;
  onConsumeDraft?: () => void;
  onSend: (content: string, attachments: ChatAttachment[], pins: ContextPin[]) => Promise<void>;
  onCancel: () => void;
  onCompact: () => void;
  onOpenProviders?: () => void;
}) {
  const cache = useQueryClient();
  const draftKey = useMemo(
    () => ["composer", workspaceId, draftSessionId],
    [workspaceId, draftSessionId],
  );
  const [initial] = useState(() =>
    cache.getQueryData<{ text: string; attachments: ChatAttachment[]; pins: ContextPin[] }>(
      draftKey,
    ),
  );
  const [text, setText] = useState(initial?.text ?? "");
  const [attachments, setAttachments] = useState<ChatAttachment[]>(initial?.attachments ?? []);
  const [pins, setPins] = useState<ContextPin[]>(initial?.pins ?? []);
  useEffect(() => {
    if (draftSessionId) cache.setQueryData(draftKey, { text, attachments, pins });
  }, [draftKey, draftSessionId, cache, text, attachments, pins]);
  const [showMentions, setShowMentions] = useState(false);
  const [showCommands, setShowCommands] = useState(false);
  const [popoverIndex, setPopoverIndex] = useState(0);
  const fileInputRef = useRef<HTMLInputElement | null>(null);
  const textareaRef = useRef<HTMLTextAreaElement | null>(null);
  const submitInFlightRef = useRef(false);
  const newDraftRef = useRef(false);
  useEffect(() => {
    if (submitInFlightRef.current && (text || attachments.length || pins.length)) {
      newDraftRef.current = true;
    }
  }, [text, attachments, pins]);
  const { pendingInsertion, consumeInsertion } = useInspectorState();

  useEffect(() => {
    if (!pendingInsertion) {
      return;
    }
    setText((prev) => `${prev}${prev && !prev.endsWith(" ") ? " " : ""}${pendingInsertion} `);
    consumeInsertion();
    textareaRef.current?.focus();
  }, [pendingInsertion, consumeInsertion]);

  useEffect(() => {
    if (!draftText) {
      return;
    }
    setText(draftText);
    onConsumeDraft?.();
    textareaRef.current?.focus();
  }, [draftText, onConsumeDraft]);

  useEffect(() => {
    const el = textareaRef.current;
    if (!el) {
      return;
    }
    el.style.height = "auto";
    el.style.height = `${Math.min(220, Math.max(52, el.scrollHeight))}px`;
  }, [text]);

  const allMentions = useMemo<MentionCandidate[]>(() => {
    const skillItems: MentionCandidate[] = skills
      .filter((s) => s.enabled)
      .map((s) => ({ kind: "skill", refId: s.slug, label: s.name }));
    return [...skillItems, ...mentionCandidates];
  }, [mentionCandidates, skills]);

  const mentionQuery = useMemo(() => {
    const match = /(?:^|\s)@([^\s]*)$/.exec(text);
    return match ? match[1].toLowerCase() : "";
  }, [text]);

  const filteredMentions = useMemo(() => {
    if (!mentionQuery) {
      return allMentions;
    }
    return allMentions.filter((item) =>
      `${item.kind}:${item.refId} ${item.label}`.toLowerCase().includes(mentionQuery),
    );
  }, [allMentions, mentionQuery]);

  const commandQuery = useMemo(() => {
    const match = /^\/([^\s]*)$/.exec(text);
    return match ? match[1].toLowerCase() : "";
  }, [text]);

  const filteredCommands = useMemo(() => {
    const enabled = commands.filter((cmd) => cmd.enabled);
    if (!commandQuery) {
      return enabled;
    }
    return enabled.filter((cmd) =>
      `${cmd.slug} ${cmd.description}`.toLowerCase().includes(commandQuery),
    );
  }, [commands, commandQuery]);

  const activeProfile = profiles.find((p) => p.slug === activeProfileSlug);
  const activeMode = activeProfile?.base_mode ?? "build";

  function handleTextChange(next: string) {
    setText(next);
    setPopoverIndex(0);
    if (/(?:^|\s)@[^\s]*$/.test(next)) {
      setShowMentions(true);
      setShowCommands(false);
    } else if (/^\/[^\s]*$/.test(next)) {
      setShowCommands(true);
      setShowMentions(false);
    } else {
      setShowMentions(false);
      setShowCommands(false);
    }
  }

  function insertMention(candidate: MentionCandidate) {
    const token = `@${candidate.kind}:${candidate.refId}`;
    setText((prev) => {
      if (/(?:^|\s)@[^\s]*$/.test(prev)) {
        return prev.replace(/@[^\s]*$/, `${token} `);
      }
      return `${prev}${prev && !prev.endsWith(" ") ? " " : ""}${token} `;
    });
    setPins((prev) =>
      prev.some((p) => p.kind === candidate.kind && p.ref_id === candidate.refId)
        ? prev
        : [...prev, { kind: candidate.kind, ref_id: candidate.refId, label: candidate.label }],
    );
    setShowMentions(false);
    setPopoverIndex(0);
    textareaRef.current?.focus();
  }

  function insertCommand(cmd: SlashCommandSpec) {
    setText(`/${cmd.slug} `);
    setShowCommands(false);
    setPopoverIndex(0);
    textareaRef.current?.focus();
  }

  async function handleFileSelect(files: FileList | null) {
    if (!files || files.length === 0) {
      return;
    }
    const added: ChatAttachment[] = [];
    for (const file of Array.from(files)) {
      const isImage = file.type.startsWith("image/");
      let excerpt: string | null = null;
      let dataUrl: string | null = null;
      if (isImage && file.size <= 4 * 1024 * 1024) {
        try {
          dataUrl = await readFileAsDataUrl(file);
        } catch {
          dataUrl = null;
        }
      } else if (
        file.type.startsWith("text/") ||
        file.name.endsWith(".json") ||
        file.name.endsWith(".md") ||
        file.name.endsWith(".yaml") ||
        file.name.endsWith(".yml")
      ) {
        excerpt = (await file.text()).slice(0, 4000);
      }
      added.push({
        attachment_id: `att-${Date.now()}-${added.length}`,
        name: file.name,
        media_type: file.type || "application/octet-stream",
        size_bytes: file.size,
        excerpt,
        is_image: isImage,
        data_url: dataUrl,
      });
    }
    setAttachments((prev) => [...prev, ...added]);
    if (fileInputRef.current) {
      fileInputRef.current.value = "";
    }
  }

  async function handleSubmit() {
    const trimmed = text.trim();
    if (!trimmed || sending || submitInFlightRef.current) {
      return;
    }
    const currentAttachments = attachments;
    const currentPins = pins;
    submitInFlightRef.current = true;
    newDraftRef.current = false;
    setShowMentions(false);
    setShowCommands(false);
    setText("");
    setAttachments([]);
    setPins([]);
    try {
      await onSend(trimmed, currentAttachments, currentPins);
    } catch {
      if (newDraftRef.current) return;
      setText((current) => current || text);
      setAttachments((current) => (current.length > 0 ? current : currentAttachments));
      setPins((current) => (current.length > 0 ? current : currentPins));
    } finally {
      submitInFlightRef.current = false;
    }
  }

  function handleKeyDown(event: React.KeyboardEvent<HTMLTextAreaElement>) {
    if (event.nativeEvent.isComposing) return;
    if (showMentions && filteredMentions.length > 0) {
      if (event.key === "ArrowDown") {
        event.preventDefault();
        setPopoverIndex((prev) => (prev + 1) % filteredMentions.length);
        return;
      }
      if (event.key === "ArrowUp") {
        event.preventDefault();
        setPopoverIndex((prev) => (prev - 1 + filteredMentions.length) % filteredMentions.length);
        return;
      }
      if (event.key === "Enter" && !event.shiftKey) {
        event.preventDefault();
        const chosen = filteredMentions[Math.min(popoverIndex, filteredMentions.length - 1)];
        if (chosen) {
          insertMention(chosen);
        }
        return;
      }
      if (event.key === "Escape") {
        event.preventDefault();
        setShowMentions(false);
        return;
      }
    }

    if (showCommands && filteredCommands.length > 0) {
      if (event.key === "ArrowDown") {
        event.preventDefault();
        setPopoverIndex((prev) => (prev + 1) % filteredCommands.length);
        return;
      }
      if (event.key === "ArrowUp") {
        event.preventDefault();
        setPopoverIndex((prev) => (prev - 1 + filteredCommands.length) % filteredCommands.length);
        return;
      }
      if (event.key === "Enter" && !event.shiftKey) {
        event.preventDefault();
        const chosen = filteredCommands[Math.min(popoverIndex, filteredCommands.length - 1)];
        if (chosen) {
          insertCommand(chosen);
        }
        return;
      }
      if (event.key === "Escape") {
        event.preventDefault();
        setShowCommands(false);
        return;
      }
    }

    if (event.key === "Enter" && !event.shiftKey) {
      event.preventDefault();
      void handleSubmit();
    }
  }

  return (
    <section className="oc-composer" data-testid="chat-composer">
      {showMentions ? (
        <div className="oc-composer__popover" data-testid="mention-popover" role="listbox">
          <div className="oc-composer__popover-head">Chèn ngữ cảnh (@)</div>
          <div className="oc-composer__popover-list">
            {filteredMentions.length === 0 ? (
              <p className="muted" style={{ margin: "6px 8px", fontSize: "12px" }}>
                Không tìm thấy ngữ cảnh phù hợp.
              </p>
            ) : (
              filteredMentions.map((item, idx) => (
                <button
                  key={`${item.kind}:${item.refId}`}
                  type="button"
                  role="option"
                  aria-selected={idx === popoverIndex}
                  data-selected={idx === popoverIndex ? "true" : "false"}
                  className="oc-composer__popover-item"
                  onMouseEnter={() => setPopoverIndex(idx)}
                  onClick={() => insertMention(item)}
                >
                  <span className="mono oc-composer__popover-token">
                    @{item.kind}:{item.refId}
                  </span>
                  <span className="muted oc-composer__popover-desc">{item.label}</span>
                </button>
              ))
            )}
          </div>
        </div>
      ) : null}

      {showCommands ? (
        <div className="oc-composer__popover" data-testid="slash-command-menu" role="listbox">
          <div className="oc-composer__popover-head">Lệnh nhanh (/)</div>
          <div className="oc-composer__popover-list">
            {filteredCommands.length === 0 ? (
              <p className="muted" style={{ margin: "6px 8px", fontSize: "12px" }}>
                Không tìm thấy lệnh phù hợp.
              </p>
            ) : (
              filteredCommands.map((cmd, idx) => (
                <button
                  key={cmd.slug}
                  type="button"
                  role="option"
                  aria-selected={idx === popoverIndex}
                  data-selected={idx === popoverIndex ? "true" : "false"}
                  className="oc-composer__popover-item"
                  onMouseEnter={() => setPopoverIndex(idx)}
                  onClick={() => insertCommand(cmd)}
                >
                  <span className="mono oc-composer__popover-token">/{cmd.slug}</span>
                  <span className="muted oc-composer__popover-desc">{cmd.description}</span>
                </button>
              ))
            )}
          </div>
        </div>
      ) : null}

      {pins.length > 0 || attachments.length > 0 ? (
        <div className="oc-composer__chips">
          {pins.map((pin) => (
            <button
              key={`${pin.kind}:${pin.ref_id}`}
              type="button"
              data-variant="ghost"
              className="oc-composer__chip mono"
              onClick={() =>
                setPins((prev) =>
                  prev.filter((p) => !(p.kind === pin.kind && p.ref_id === pin.ref_id)),
                )
              }
            >
              @{pin.kind}:{pin.ref_id} <span aria-hidden="true">×</span>
            </button>
          ))}
          {attachments.map((att, idx) => (
            <button
              key={`${att.name}-${idx}`}
              type="button"
              data-variant="ghost"
              className="oc-composer__chip mono"
              onClick={() => setAttachments((prev) => prev.filter((_, i) => i !== idx))}
            >
              <PaperclipIcon size={12} /> {att.name} <span aria-hidden="true">×</span>
            </button>
          ))}
        </div>
      ) : null}

      <textarea
        ref={textareaRef}
        aria-label="Nhập tin nhắn cho Agent"
        data-testid="chat-input"
        className="oc-composer__input"
        rows={2}
        placeholder="Hỏi AgentQA bất cứ điều gì… Dùng @ gắn ngữ cảnh, / mở lệnh nhanh"
        value={text}
        onChange={(event) => handleTextChange(event.target.value)}
        onKeyDown={handleKeyDown}
      />

      <div className="oc-composer__toolbar">
        <div className="oc-composer__tools-left">
          <DropdownMenu.Root>
            <DropdownMenu.Trigger asChild>
              <button
                type="button"
                className="v2-icon-btn oc-composer__plus"
                data-testid="composer-plus-menu"
                aria-label="Thêm ngữ cảnh, lệnh hoặc tệp đính kèm"
                title="Ngữ cảnh, lệnh nhanh và đính kèm"
              >
                <PlusIcon size={15} />
              </button>
            </DropdownMenu.Trigger>
            <DropdownMenu.Portal>
              <DropdownMenu.Content
                className="oc-select-menu"
                side="top"
                align="start"
                sideOffset={6}
              >
                <DropdownMenu.Item
                  className="oc-select-item"
                  data-testid="open-mentions-button"
                  onSelect={() => {
                    setShowMentions(true);
                    setShowCommands(false);
                    setPopoverIndex(0);
                  }}
                >
                  <AtSignIcon size={13} />
                  <span>Gắn ngữ cảnh (@)</span>
                </DropdownMenu.Item>
                <DropdownMenu.Item
                  className="oc-select-item"
                  data-testid="open-commands-button"
                  onSelect={() => {
                    setShowCommands(true);
                    setShowMentions(false);
                    setPopoverIndex(0);
                  }}
                >
                  <TerminalIcon size={13} />
                  <span>Lệnh nhanh (/)</span>
                </DropdownMenu.Item>
                <DropdownMenu.Item
                  className="oc-select-item"
                  data-testid="attach-file-button"
                  onSelect={() => fileInputRef.current?.click()}
                >
                  <PaperclipIcon size={13} />
                  <span>Đính kèm tệp / ảnh</span>
                </DropdownMenu.Item>
              </DropdownMenu.Content>
            </DropdownMenu.Portal>
          </DropdownMenu.Root>

          <SelectMenu
            ariaLabel="Chọn Agent Profile"
            testId="chat-profile-select"
            variant="ghost"
            side="top"
            value={activeProfileSlug}
            placeholder="Profile"
            options={profiles.map((profile) => ({
              value: profile.slug,
              label: profile.name,
              description: profile.description,
              badge: profile.base_mode,
              dotColor: profile.base_mode === "plan" ? "plan" : "build",
            }))}
            onChange={(slug) => onSelectProfile(slug)}
          />

          {activeMode === "plan" ? (
            <span className="badge mono" data-testid="plan-mode-badge">
              Chỉ đọc (Plan)
            </span>
          ) : null}

          <div className="oc-composer__model">
            <ModelPicker
              workspaceId={workspaceId}
              role="llm"
              label="Model"
              connections={connections}
              catalog={catalog}
              selectedConnectionId={connectionId}
              selectedModelId={modelId}
              onSelect={(connId, modId) => onSelectModel(connId, modId)}
              onOpenProviders={onOpenProviders}
              testId="chat-model-picker"
              compact
            />
          </div>

          {availableVariants && availableVariants.length > 0 && onSelectVariant ? (
            <SelectMenu
              ariaLabel="Chọn mức suy luận (Variant)"
              testId="chat-variant-select"
              variant="ghost"
              side="top"
              value={variant ?? "default"}
              placeholder="Mặc định"
              options={[
                { value: "default", label: "Mặc định" },
                ...availableVariants.map((item) => ({
                  value: item,
                  label: formatVariantLabel(item),
                })),
              ]}
              onChange={(next) => onSelectVariant(next === "default" ? null : next)}
            />
          ) : null}

          <input
            ref={fileInputRef}
            type="file"
            multiple
            style={{ display: "none" }}
            onChange={(event) => void handleFileSelect(event.target.files)}
          />
        </div>

        <div className="oc-composer__tools-right">
          <ContextMeter meter={meter} compacting={compacting} onCompact={onCompact} />
          {sending ? (
            <button
              type="button"
              data-variant="ghost"
              className="oc-composer__stop"
              data-testid="chat-stop-button"
              aria-label="Dừng"
              title="Dừng phản hồi"
              onClick={onCancel}
            >
              <SquareStopIcon size={14} />
            </button>
          ) : null}
          <button
            type="button"
            data-variant="primary"
            className="oc-composer__send"
            data-testid="chat-send-button"
            aria-label={sending ? "Đang xử lý" : "Gửi tin nhắn"}
            title="Gửi (Enter)"
            disabled={sending || text.trim() === ""}
            onClick={() => void handleSubmit()}
          >
            <ArrowUpIcon size={15} />
          </button>
        </div>
      </div>
    </section>
  );
}
