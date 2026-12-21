import { useMemo, useState } from "react";
import * as Dialog from "@radix-ui/react-dialog";

import type {
  DecisionMode,
  ProviderConnectionSpec,
  ProviderDefinition,
  ProviderRole,
} from "../../api/types";
import { CheckIcon, ChevronDownIcon, PlusIcon, SearchIcon } from "../../components/Icons";
import { ProviderIntegrationsDialog } from "./ProviderIntegrationsDialog";

interface ModelOption {
  key: string;
  connectionId: string;
  connectionLabel: string;
  providerId: string;
  modelId: string;
  displayName: string;
  decisionMode: DecisionMode | null;
}

function isHiddenDiscoveredModel(modelId: string): boolean {
  const lower = modelId.toLowerCase();
  return (
    lower.includes("-tts") ||
    lower.includes("embedding") ||
    lower.includes("imagen") ||
    lower.includes("veo-") ||
    lower.includes("lyria") ||
    lower.includes("aqa") ||
    lower.includes("audio-preview")
  );
}

export function ModelPicker({
  workspaceId,
  role,
  label,
  connections,
  catalog,
  selectedConnectionId,
  selectedModelId,
  disabled = false,
  compact = false,
  onSelect,
  onOpenProviders,
  testId,
}: {
  workspaceId?: string;
  role: ProviderRole;
  label: string;
  connections: ProviderConnectionSpec[];
  catalog: ProviderDefinition[];
  selectedConnectionId?: string | null;
  selectedModelId?: string | null;
  disabled?: boolean;
  compact?: boolean;
  onSelect: (connectionId: string, modelId: string) => void;
  onOpenProviders?: () => void;
  testId?: string;
}) {
  const [open, setOpen] = useState(false);
  const [integrationsOpen, setIntegrationsOpen] = useState(false);
  const [query, setQuery] = useState("");
  const [activeIndex, setActiveIndex] = useState(0);

  const catalogById = useMemo(
    () => new Map(catalog.map((item) => [item.provider_id, item])),
    [catalog],
  );

  const options = useMemo(() => {
    const items: ModelOption[] = [];
    for (const conn of connections) {
      if (conn.status === "disabled") continue;
      if (!conn.roles.includes(role)) continue;
      const def = catalogById.get(conn.provider_id);
      const curatedMap = new Map((def?.curated_models ?? []).map((m) => [m.model_id, m]));
      const isNativeGeminiDecision =
        role === "decision" && conn.provider_id === "google_gemini_decision";
      const modelIds = new Set<string>();
      for (const m of def?.curated_models ?? []) {
        if (!m.roles.includes(role)) continue;
        if (isNativeGeminiDecision && !m.model_id.toLowerCase().startsWith("gemini-decision")) {
          continue;
        }
        modelIds.add(m.model_id);
      }
      if (!isNativeGeminiDecision) {
        if (conn.default_model) modelIds.add(conn.default_model);
        for (const m of conn.enabled_models) modelIds.add(m);
        for (const m of conn.capabilities_receipt?.discovered_models ?? []) {
          if (!isHiddenDiscoveredModel(m)) {
            modelIds.add(m);
          }
        }
      } else {
        if (conn.default_model && conn.default_model.toLowerCase().startsWith("gemini-decision")) {
          modelIds.add(conn.default_model);
        }
        for (const m of conn.enabled_models) {
          if (m.toLowerCase().startsWith("gemini-decision")) {
            modelIds.add(m);
          }
        }
        if (modelIds.size === 0) {
          modelIds.add("gemini-decision-1");
        }
      }
      for (const modelId of modelIds) {
        const curated = curatedMap.get(modelId);
        const decisionMode: DecisionMode | null = modelId
          .toLowerCase()
          .startsWith("gemini-decision")
          ? "native_systemone"
          : (curated?.decision_mode ?? conn.decision_mode ?? def?.decision_mode ?? null);
        items.push({
          key: `${conn.connection_id}:${modelId}`,
          connectionId: conn.connection_id,
          connectionLabel: conn.label,
          providerId: conn.provider_id,
          modelId,
          displayName:
            modelId === "gemini-decision-1"
              ? "Gemini Decision 1"
              : (curated?.display_name ?? modelId),
          decisionMode,
        });
      }
    }
    return items;
  }, [catalogById, connections, role]);

  const filtered = useMemo(() => {
    const term = query.trim().toLowerCase();
    if (!term) return options;
    return options.filter((opt) =>
      `${opt.connectionLabel} ${opt.providerId} ${opt.modelId} ${opt.displayName}`
        .toLowerCase()
        .includes(term),
    );
  }, [options, query]);

  const grouped = useMemo(() => {
    const map = new Map<string, ModelOption[]>();
    for (const opt of filtered) {
      const list = map.get(opt.connectionLabel) ?? [];
      list.push(opt);
      map.set(opt.connectionLabel, list);
    }
    return Array.from(map.entries());
  }, [filtered]);

  const currentConnection = connections.find((c) => c.connection_id === selectedConnectionId);
  const currentOption = options.find(
    (opt) => opt.connectionId === selectedConnectionId && opt.modelId === selectedModelId,
  );

  const boundedIndex = filtered.length === 0 ? 0 : Math.min(activeIndex, filtered.length - 1);

  function choose(option: ModelOption) {
    onSelect(option.connectionId, option.modelId);
    setOpen(false);
    setQuery("");
    setActiveIndex(0);
  }

  return (
    <Dialog.Root
      open={open}
      onOpenChange={(next) => {
        setOpen(next);
        if (next) {
          setQuery("");
          setActiveIndex(0);
        }
      }}
    >
      <Dialog.Trigger asChild>
        <button
          type="button"
          className={`model-picker__trigger${compact ? " model-picker__trigger--compact" : ""}`}
          disabled={disabled}
          data-testid={testId}
          aria-label={`Chọn model ${label}`}
        >
          <span className="model-picker__trigger-main">
            {selectedModelId ? (
              <>
                <span className="model-picker__trigger-conn">
                  {currentConnection?.label ?? selectedConnectionId ?? "Provider"}
                </span>
                <span className="model-picker__trigger-sep">/</span>
                <span className="mono">{currentOption?.displayName ?? selectedModelId}</span>
              </>
            ) : (
              <span className="muted">Chưa chọn model</span>
            )}
          </span>
          <span className="model-picker__trigger-end">
            <ChevronDownIcon size={13} className="muted" />
          </span>
        </button>
      </Dialog.Trigger>
      <Dialog.Portal>
        <Dialog.Overlay className="modal__overlay" />
        <Dialog.Content
          className="modal__content modal__content--compact oc-model-dialog"
          aria-describedby={undefined}
        >
          <Dialog.Title className="sr-only">Chọn mô hình cho {label}</Dialog.Title>
          <div className="oc-model-dialog__search-bar">
            <SearchIcon size={14} className="muted" />
            <input
              type="search"
              className="oc-model-dialog__search"
              aria-label={`Tìm model ${label}`}
              placeholder="Tìm kiếm mô hình…"
              value={query}
              autoFocus
              onChange={(event) => {
                setQuery(event.target.value);
                setActiveIndex(0);
              }}
              onKeyDown={(event) => {
                if (event.key === "ArrowDown" && filtered.length > 0) {
                  event.preventDefault();
                  setActiveIndex((prev) => (prev + 1) % filtered.length);
                } else if (event.key === "ArrowUp" && filtered.length > 0) {
                  event.preventDefault();
                  setActiveIndex((prev) => (prev - 1 + filtered.length) % filtered.length);
                } else if (event.key === "Enter" && filtered[boundedIndex]) {
                  event.preventDefault();
                  choose(filtered[boundedIndex]);
                }
              }}
            />
            {workspaceId || onOpenProviders ? (
              <button
                type="button"
                className="v2-icon-btn"
                title="Kết nối nhà cung cấp mới"
                aria-label="Kết nối nhà cung cấp mới"
                data-testid="model-picker-add-provider"
                onClick={() => {
                  setOpen(false);
                  if (workspaceId) {
                    setIntegrationsOpen(true);
                  } else {
                    onOpenProviders?.();
                  }
                }}
              >
                <PlusIcon size={14} />
              </button>
            ) : null}
            <Dialog.Close asChild>
              <button type="button" className="v2-icon-btn" aria-label="Đóng">
                ✕
              </button>
            </Dialog.Close>
          </div>
          <div
            className="model-picker__list"
            role="listbox"
            aria-label={`Danh sách model ${label}`}
          >
            {grouped.length === 0 ? (
              <div className="oc-model-dialog__empty">
                <p className="muted" style={{ margin: 0 }}>
                  Chưa có kết nối khả dụng cho vai trò {role === "llm" ? "LLM" : "Decision"}. Hãy
                  kết nối một provider trong mục Providers trước.
                </p>
              </div>
            ) : (
              grouped.map(([groupLabel, items]) => (
                <div key={groupLabel} className="model-picker__group">
                  <div className="model-picker__group-title">{groupLabel}</div>
                  {items.map((opt) => {
                    const flatIdx = filtered.indexOf(opt);
                    const isSelected =
                      opt.connectionId === selectedConnectionId && opt.modelId === selectedModelId;
                    return (
                      <button
                        key={opt.key}
                        type="button"
                        role="option"
                        aria-selected={isSelected}
                        className="model-picker__item"
                        data-active={flatIdx === boundedIndex ? "true" : "false"}
                        data-selected={isSelected ? "true" : "false"}
                        title={
                          opt.displayName !== opt.modelId
                            ? `${opt.displayName} (${opt.modelId})`
                            : opt.modelId
                        }
                        onMouseEnter={() => setActiveIndex(flatIdx)}
                        onClick={() => choose(opt)}
                      >
                        <span className="model-picker__item-lead">
                          <span className="model-picker__check" aria-hidden="true">
                            {isSelected ? <CheckIcon size={13} /> : null}
                          </span>
                          <span className="model-picker__item-main">
                            <span className="model-picker__item-name">{opt.displayName}</span>
                            {opt.displayName !== opt.modelId ? (
                              <span className="mono muted model-picker__item-id">
                                {opt.modelId}
                              </span>
                            ) : null}
                          </span>
                        </span>
                        {role === "decision" && opt.decisionMode ? (
                          <span className="model-picker__item-end">
                            <DecisionModeBadge mode={opt.decisionMode} />
                          </span>
                        ) : null}
                      </button>
                    );
                  })}
                </div>
              ))
            )}
          </div>
        </Dialog.Content>
      </Dialog.Portal>
      {workspaceId ? (
        <ProviderIntegrationsDialog
          open={integrationsOpen}
          onOpenChange={setIntegrationsOpen}
          workspaceId={workspaceId}
          catalog={catalog}
          connections={connections}
          selectedConnectionId={selectedConnectionId}
          onSelectConnection={(conn) => {
            const mod = conn.default_model ?? conn.enabled_models[0];
            if (mod) {
              onSelect(conn.connection_id, mod);
            }
          }}
          onConnected={(conn) => {
            const mod = conn.default_model ?? conn.enabled_models[0];
            if (mod) {
              onSelect(conn.connection_id, mod);
            }
          }}
        />
      ) : null}
    </Dialog.Root>
  );
}

export function DecisionModeBadge({ mode }: { mode: DecisionMode }) {
  return mode === "native_systemone" ? (
    <span className="sr-only" data-decision-mode="native">
      native
    </span>
  ) : (
    <span className="badge" data-decision-mode="structured">
      structured
    </span>
  );
}
