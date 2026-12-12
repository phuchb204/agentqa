import { useMemo, useState } from "react";
import * as Dialog from "@radix-ui/react-dialog";

import type {
  DecisionMode,
  ProviderConnectionSpec,
  ProviderDefinition,
  ProviderRole,
} from "../../api/types";

interface ModelOption {
  key: string;
  connectionId: string;
  connectionLabel: string;
  providerId: string;
  modelId: string;
  displayName: string;
  decisionMode: DecisionMode | null;
}

export function ModelPicker({
  role,
  label,
  connections,
  catalog,
  selectedConnectionId,
  selectedModelId,
  disabled = false,
  onSelect,
  testId,
}: {
  role: ProviderRole;
  label: string;
  connections: ProviderConnectionSpec[];
  catalog: ProviderDefinition[];
  selectedConnectionId?: string | null;
  selectedModelId?: string | null;
  disabled?: boolean;
  onSelect: (connectionId: string, modelId: string) => void;
  testId?: string;
}) {
  const [open, setOpen] = useState(false);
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
      const modelIds = new Set<string>();
      for (const m of conn.enabled_models) modelIds.add(m);
      for (const m of conn.capabilities_receipt?.discovered_models ?? []) modelIds.add(m);
      if (conn.default_model) modelIds.add(conn.default_model);
      for (const m of def?.curated_models ?? []) {
        if (m.roles.includes(role)) modelIds.add(m.model_id);
      }
      for (const modelId of modelIds) {
        const curated = curatedMap.get(modelId);
        const decisionMode =
          curated?.decision_mode ?? conn.decision_mode ?? def?.decision_mode ?? null;
        items.push({
          key: `${conn.connection_id}:${modelId}`,
          connectionId: conn.connection_id,
          connectionLabel: conn.label,
          providerId: conn.provider_id,
          modelId,
          displayName: curated?.display_name ?? modelId,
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
          className="model-picker__trigger"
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
                <span className="mono">{selectedModelId}</span>
              </>
            ) : (
              <span className="muted">Chưa chọn model</span>
            )}
          </span>
          {role === "decision" && currentOption?.decisionMode ? (
            <DecisionModeBadge mode={currentOption.decisionMode} />
          ) : null}
        </button>
      </Dialog.Trigger>
      <Dialog.Portal>
        <Dialog.Overlay className="modal__overlay" />
        <Dialog.Content
          className="modal__content modal__content--compact"
          aria-describedby={undefined}
        >
          <div className="modal__header">
            <Dialog.Title className="modal__title">Chọn model · {label}</Dialog.Title>
            <Dialog.Close asChild>
              <button type="button" className="btn-ghost" aria-label="Đóng">
                ✕
              </button>
            </Dialog.Close>
          </div>
          <div className="stack">
            <input
              type="search"
              aria-label={`Tìm model ${label}`}
              placeholder="Tìm theo tên model hoặc provider…"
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
            <div
              className="model-picker__list"
              role="listbox"
              aria-label={`Danh sách model ${label}`}
            >
              {grouped.length === 0 ? (
                <p className="muted">
                  Chưa có kết nối khả dụng cho vai trò {role === "llm" ? "LLM" : "Decision"}. Hãy
                  kết nối một provider trước.
                </p>
              ) : (
                grouped.map(([groupLabel, items]) => (
                  <div key={groupLabel} className="model-picker__group">
                    <div className="model-picker__group-title">{groupLabel}</div>
                    {items.map((opt) => {
                      const flatIdx = filtered.indexOf(opt);
                      const isSelected =
                        opt.connectionId === selectedConnectionId &&
                        opt.modelId === selectedModelId;
                      return (
                        <button
                          key={opt.key}
                          type="button"
                          role="option"
                          aria-selected={isSelected}
                          className="model-picker__item"
                          data-active={flatIdx === boundedIndex ? "true" : "false"}
                          data-selected={isSelected ? "true" : "false"}
                          onMouseEnter={() => setActiveIndex(flatIdx)}
                          onClick={() => choose(opt)}
                        >
                          <span className="model-picker__item-main">
                            <span className="mono">{opt.modelId}</span>
                            {opt.displayName !== opt.modelId ? (
                              <span className="muted">{opt.displayName}</span>
                            ) : null}
                          </span>
                          <span className="row" style={{ gap: "6px" }}>
                            {role === "decision" && opt.decisionMode ? (
                              <DecisionModeBadge mode={opt.decisionMode} />
                            ) : null}
                            {isSelected ? (
                              <span className="badge badge--accent">Đang dùng</span>
                            ) : null}
                          </span>
                        </button>
                      );
                    })}
                  </div>
                ))
              )}
            </div>
          </div>
        </Dialog.Content>
      </Dialog.Portal>
    </Dialog.Root>
  );
}

export function DecisionModeBadge({ mode }: { mode: DecisionMode }) {
  return mode === "native_systemone" ? (
    <span className="badge badge--accent" data-decision-mode="native">
      native
    </span>
  ) : (
    <span className="badge" data-decision-mode="structured">
      structured
    </span>
  );
}
