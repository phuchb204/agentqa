import { useEffect, useMemo, useState } from "react";
import * as Dialog from "@radix-ui/react-dialog";
import { useMutation, useQueryClient } from "@tanstack/react-query";

import { ApiClientError } from "../../api/client";
import { useApi } from "../../api/context";
import type {
  ProviderAuthMethod,
  ProviderCapabilitiesReceipt,
  ProviderConnectionSpec,
  ProviderDefinition,
  ProviderOAuthFlow,
} from "../../api/types";
import { CheckIcon, PlusIcon, SearchIcon } from "../../components/Icons";
import { SelectMenu } from "../../components/SelectMenu";
import { CustomProviderForm } from "./CustomProviderForm";

type ModalStep = "list" | "accounts" | "methods" | "oauth" | "connect";

const POPULAR_PROVIDER_IDS = new Set([
  "opencode_go",
  "opencode_go_decision",
  "google_gemini",
  "openai",
  "anthropic",
  "openrouter",
  "deepseek",
  "ollama",
  "opencode_zen",
]);

function monogram(name: string): string {
  const parts = name
    .replace(/[^a-zA-Z0-9\s]/g, " ")
    .trim()
    .split(/\s+/)
    .filter(Boolean);
  if (parts.length >= 2) {
    return `${parts[0][0]}${parts[1][0]}`.toUpperCase();
  }
  return name.slice(0, 2).toUpperCase();
}

export function ProviderIntegrationsDialog({
  open,
  onOpenChange,
  workspaceId,
  catalog,
  connections,
  selectedConnectionId,
  onSelectConnection,
  onConnected,
}: {
  open: boolean;
  onOpenChange: (open: boolean) => void;
  workspaceId: string;
  catalog: ProviderDefinition[];
  connections: ProviderConnectionSpec[];
  selectedConnectionId?: string | null;
  onSelectConnection?: (connection: ProviderConnectionSpec) => void;
  onConnected?: (connection: ProviderConnectionSpec) => void;
}) {
  const api = useApi();
  const queryClient = useQueryClient();

  const [step, setStep] = useState<ModalStep>("list");
  const [query, setQuery] = useState("");
  const [activeProvider, setActiveProvider] = useState<ProviderDefinition | null>(null);
  const [customOpen, setCustomOpen] = useState(false);

  const [apiKey, setApiKey] = useState("");
  const [label, setLabel] = useState("");
  const [baseUrl, setBaseUrl] = useState("");
  const [defaultModel, setDefaultModel] = useState("");
  const [autoProbe, setAutoProbe] = useState(true);
  const [showAdvanced, setShowAdvanced] = useState(false);
  const [errorText, setErrorText] = useState<string | null>(null);
  const [receipt, setReceipt] = useState<ProviderCapabilitiesReceipt | null>(null);
  const [oauthFlow, setOauthFlow] = useState<ProviderOAuthFlow | null>(null);

  const connectionsByProvider = useMemo(() => {
    const map = new Map<string, ProviderConnectionSpec[]>();
    for (const conn of connections) {
      if (conn.status === "disabled") continue;
      const list = map.get(conn.provider_id) ?? [];
      list.push(conn);
      map.set(conn.provider_id, list);
    }
    return map;
  }, [connections]);

  const term = query.trim().toLowerCase();

  const nonCustomCatalog = useMemo(
    () => catalog.filter((item) => !item.is_custom && item.provider_id !== "openrouter_decision"),
    [catalog],
  );

  const connectedProviders = useMemo(() => {
    return nonCustomCatalog.filter((provider) => {
      const conns = connectionsByProvider.get(provider.provider_id) ?? [];
      if (conns.length === 0) return false;
      if (!term) return true;
      return `${provider.display_name} ${provider.provider_id} ${conns.map((c) => c.label).join(" ")}`
        .toLowerCase()
        .includes(term);
    });
  }, [connectionsByProvider, nonCustomCatalog, term]);

  const popularProviders = useMemo(() => {
    return nonCustomCatalog.filter((provider) => {
      if (!POPULAR_PROVIDER_IDS.has(provider.provider_id)) return false;
      if (!term) return true;
      return `${provider.display_name} ${provider.provider_id}`.toLowerCase().includes(term);
    });
  }, [nonCustomCatalog, term]);

  const otherProviders = useMemo(() => {
    return nonCustomCatalog.filter((provider) => {
      if (POPULAR_PROVIDER_IDS.has(provider.provider_id)) return false;
      if (!term) return true;
      return `${provider.display_name} ${provider.provider_id}`.toLowerCase().includes(term);
    });
  }, [nonCustomCatalog, term]);

  useEffect(() => {
    if (step !== "oauth" || !oauthFlow || oauthFlow.status !== "pending") {
      return;
    }
    let cancelled = false;
    const timer = setInterval(() => {
      void (async () => {
        try {
          const next = await api.getProviderOAuthStatus(workspaceId, oauthFlow.flow_id);
          if (cancelled) return;
          setOauthFlow(next);
          if (next.status === "completed") {
            await queryClient.invalidateQueries({
              queryKey: ["provider-connections", workspaceId],
            });
            await queryClient.invalidateQueries({ queryKey: ["provider-bindings", workspaceId] });
            if (next.connection) {
              onConnected?.(next.connection);
            }
            onOpenChange(false);
            resetAll();
          } else if (next.status === "failed") {
            setErrorText(next.error ?? "Đăng nhập OAuth thất bại");
          }
        } catch {
          return;
        }
      })();
    }, 1500);
    return () => {
      cancelled = true;
      clearInterval(timer);
    };
  }, [api, oauthFlow, onConnected, onOpenChange, queryClient, step, workspaceId]);

  function resetAll() {
    setStep("list");
    setQuery("");
    setActiveProvider(null);
    setApiKey("");
    setLabel("");
    setBaseUrl("");
    setDefaultModel("");
    setAutoProbe(true);
    setShowAdvanced(false);
    setErrorText(null);
    setReceipt(null);
    setOauthFlow(null);
  }

  function prepareConnectFields(provider: ProviderDefinition) {
    const existingCount = (connectionsByProvider.get(provider.provider_id) ?? []).length;
    setActiveProvider(provider);
    setApiKey("");
    setLabel(
      existingCount > 0 ? `${provider.display_name} ${existingCount + 1}` : provider.display_name,
    );
    setBaseUrl(provider.default_base_url ?? "");
    setDefaultModel(provider.curated_models[0]?.model_id ?? "");
    setAutoProbe(true);
    setShowAdvanced(false);
    setErrorText(null);
    setReceipt(null);
    setOauthFlow(null);
  }

  function openConnectChoice(provider: ProviderDefinition) {
    prepareConnectFields(provider);
    const methods = provider.auth_methods ?? [];
    if (methods.length > 1) {
      setStep("methods");
      return;
    }
    setStep("connect");
  }

  function openProvider(provider: ProviderDefinition) {
    const existing = connectionsByProvider.get(provider.provider_id) ?? [];
    if (existing.length > 0) {
      setActiveProvider(provider);
      setStep("accounts");
      return;
    }
    openConnectChoice(provider);
  }

  const connectMutation = useMutation({
    mutationFn: async (overrideAuthNone?: boolean) => {
      if (!activeProvider) throw new Error("Thiếu thông tin provider");
      const trimmedModel = defaultModel.trim();
      const enabledModels = Array.from(
        new Set([
          ...activeProvider.curated_models.map((item) => item.model_id),
          ...(trimmedModel ? [trimmedModel] : []),
        ]),
      );
      const authScheme = overrideAuthNone ? "none" : activeProvider.auth_scheme;
      const created = await api.createProviderConnection(workspaceId, {
        provider_id: activeProvider.provider_id,
        label: label.trim() || activeProvider.display_name,
        api_key: overrideAuthNone ? "" : apiKey.trim(),
        driver: activeProvider.default_driver,
        roles: activeProvider.roles,
        base_url: baseUrl.trim() || activeProvider.default_base_url || null,
        auth_scheme: authScheme,
        default_model: trimmedModel || null,
        enabled_models: enabledModels,
        decision_mode: activeProvider.decision_mode ?? null,
      });
      if (autoProbe) {
        try {
          const probed = await api.probeProviderConnection(workspaceId, created.connection_id);
          return { connection: probed.connection, receipt: probed.receipt };
        } catch {
          return { connection: created, receipt: null };
        }
      }
      return { connection: created, receipt: null };
    },
    onSuccess: async ({ connection, receipt: probeReceipt }) => {
      setErrorText(null);
      setApiKey("");
      setReceipt(probeReceipt);
      await queryClient.invalidateQueries({ queryKey: ["provider-connections", workspaceId] });
      await queryClient.invalidateQueries({ queryKey: ["provider-bindings", workspaceId] });
      onConnected?.(connection);
      if (!probeReceipt || probeReceipt.ok) {
        onOpenChange(false);
        resetAll();
      }
    },
    onError: (error) => {
      setErrorText(error instanceof ApiClientError ? error.message : "Không thể kết nối provider");
    },
  });

  const oauthStartMutation = useMutation({
    mutationFn: async (method: ProviderAuthMethod) => {
      if (!activeProvider) throw new Error("Thiếu provider");
      return api.startProviderOAuth(workspaceId, {
        provider_id: activeProvider.provider_id,
        method_id: method.method_id,
        label: label.trim() || `${activeProvider.display_name} (${method.label})`,
      });
    },
    onSuccess: (flow) => {
      setErrorText(null);
      setOauthFlow(flow);
      setStep("oauth");
      if (flow.mode === "browser" && flow.authorize_url && typeof window !== "undefined") {
        window.open(flow.authorize_url, "_blank", "noopener,noreferrer");
      }
    },
    onError: (error) => {
      setErrorText(error instanceof ApiClientError ? error.message : "Không thể bắt đầu OAuth");
    },
  });

  function handleSelectMethod(method: ProviderAuthMethod) {
    setErrorText(null);
    if (method.type === "api_key") {
      setStep("connect");
      return;
    }
    if (method.type === "none") {
      connectMutation.mutate(true);
      return;
    }
    if (method.type === "oauth_browser" || method.type === "oauth_device") {
      oauthStartMutation.mutate(method);
    }
  }

  const activeConnections = activeProvider
    ? (connectionsByProvider.get(activeProvider.provider_id) ?? [])
    : [];

  return (
    <>
      <Dialog.Root
        open={open}
        onOpenChange={(next) => {
          if (!next && oauthFlow && oauthFlow.status === "pending") {
            void api.cancelProviderOAuth(workspaceId, oauthFlow.flow_id).catch(() => undefined);
          }
          onOpenChange(next);
          if (!next) resetAll();
        }}
      >
        <Dialog.Portal>
          <Dialog.Overlay className="modal__overlay" />
          <Dialog.Content
            className="modal__content modal__content--compact oc-integrations-dialog"
            data-testid="provider-integrations-dialog"
            aria-describedby={undefined}
          >
            {step === "list" ? (
              <>
                <div className="oc-integrations-dialog__head">
                  <div>
                    <Dialog.Title className="modal__title">Tích hợp</Dialog.Title>
                    <p className="muted oc-integrations-dialog__sub">
                      Kết nối dịch vụ để AgentQA có thể sử dụng.
                    </p>
                  </div>
                  <Dialog.Close asChild>
                    <button type="button" className="v2-icon-btn" aria-label="Đóng">
                      ✕
                    </button>
                  </Dialog.Close>
                </div>

                <div className="oc-model-dialog__search-bar">
                  <SearchIcon size={14} className="muted" />
                  <input
                    type="search"
                    className="oc-model-dialog__search"
                    aria-label="Tìm kiếm tích hợp"
                    placeholder="Tìm kiếm…"
                    value={query}
                    autoFocus
                    onChange={(event) => setQuery(event.target.value)}
                  />
                </div>

                <div className="oc-integrations-dialog__list">
                  {connectedProviders.length > 0 ? (
                    <div className="model-picker__group">
                      <div className="model-picker__group-title">Đã kết nối</div>
                      {connectedProviders.map((provider) => {
                        const conns = connectionsByProvider.get(provider.provider_id) ?? [];
                        const first = conns[0];
                        return (
                          <button
                            key={provider.provider_id}
                            type="button"
                            className="oc-integrations-row"
                            onClick={() => openProvider(provider)}
                          >
                            <span className="oc-integrations-row__icon mono" aria-hidden="true">
                              {monogram(provider.display_name)}
                            </span>
                            <span className="oc-integrations-row__name">
                              {provider.display_name}
                            </span>
                            {first ? (
                              <span className="oc-env-pill mono">
                                {conns.length > 1
                                  ? `${conns.length} tài khoản`
                                  : first.label !== provider.display_name
                                    ? first.label
                                    : first.key_hint || provider.key_env || "Đã kết nối"}
                              </span>
                            ) : null}
                          </button>
                        );
                      })}
                    </div>
                  ) : null}

                  {popularProviders.length > 0 ? (
                    <div className="model-picker__group">
                      <div className="model-picker__group-title">Phổ biến</div>
                      {popularProviders.map((provider) => (
                        <button
                          key={provider.provider_id}
                          type="button"
                          className="oc-integrations-row"
                          onClick={() => openProvider(provider)}
                        >
                          <span className="oc-integrations-row__icon mono" aria-hidden="true">
                            {monogram(provider.display_name)}
                          </span>
                          <span className="oc-integrations-row__name">{provider.display_name}</span>
                          {provider.key_env ? (
                            <span className="oc-env-pill mono">${provider.key_env}</span>
                          ) : null}
                        </button>
                      ))}
                    </div>
                  ) : null}

                  {otherProviders.length > 0 ? (
                    <div className="model-picker__group">
                      <div className="model-picker__group-title">Dịch vụ</div>
                      {otherProviders.map((provider) => (
                        <button
                          key={provider.provider_id}
                          type="button"
                          className="oc-integrations-row"
                          onClick={() => openProvider(provider)}
                        >
                          <span className="oc-integrations-row__icon mono" aria-hidden="true">
                            {monogram(provider.display_name)}
                          </span>
                          <span className="oc-integrations-row__name">{provider.display_name}</span>
                        </button>
                      ))}
                    </div>
                  ) : null}

                  <div className="model-picker__group">
                    <div className="model-picker__group-title">Tùy chỉnh</div>
                    <button
                      type="button"
                      className="oc-integrations-row"
                      onClick={() => {
                        onOpenChange(false);
                        setCustomOpen(true);
                      }}
                    >
                      <span className="oc-integrations-row__icon" aria-hidden="true">
                        <PlusIcon size={13} />
                      </span>
                      <span className="oc-integrations-row__name">Custom Provider (BYOK)</span>
                    </button>
                  </div>
                </div>
              </>
            ) : step === "accounts" && activeProvider ? (
              <>
                <div className="oc-integrations-dialog__breadcrumb">
                  <div className="row" style={{ gap: 6 }}>
                    <button
                      type="button"
                      data-variant="ghost"
                      className="oc-integrations-dialog__back"
                      onClick={() => setStep("list")}
                    >
                      Kết nối
                    </button>
                    <span className="muted">›</span>
                    <span className="oc-integrations-row__icon mono" aria-hidden="true">
                      {monogram(activeProvider.display_name)}
                    </span>
                    <Dialog.Title className="modal__title">
                      {activeProvider.display_name}
                    </Dialog.Title>
                  </div>
                  <Dialog.Close asChild>
                    <button type="button" className="v2-icon-btn" aria-label="Đóng">
                      ✕
                    </button>
                  </Dialog.Close>
                </div>

                <div className="oc-integrations-dialog__list">
                  {activeConnections.map((conn) => {
                    const isCurrent = conn.connection_id === selectedConnectionId;
                    return (
                      <button
                        key={conn.connection_id}
                        type="button"
                        className="oc-integrations-row"
                        onClick={() => {
                          onSelectConnection?.(conn);
                          onOpenChange(false);
                          resetAll();
                        }}
                      >
                        <span className="model-picker__check" aria-hidden="true">
                          {isCurrent ? <CheckIcon size={13} /> : null}
                        </span>
                        <span className="oc-integrations-row__name">{conn.label}</span>
                        {conn.key_hint ? (
                          <span className="oc-env-pill mono">{conn.key_hint}</span>
                        ) : null}
                      </button>
                    );
                  })}
                  <button
                    type="button"
                    className="oc-integrations-row oc-integrations-row--add"
                    onClick={() => openConnectChoice(activeProvider)}
                  >
                    <PlusIcon size={13} />
                    <span>Thêm tài khoản</span>
                  </button>
                </div>
              </>
            ) : step === "methods" && activeProvider ? (
              <>
                <div className="oc-integrations-dialog__breadcrumb">
                  <div className="row" style={{ gap: 6 }}>
                    <button
                      type="button"
                      data-variant="ghost"
                      className="oc-integrations-dialog__back"
                      onClick={() => setStep(activeConnections.length > 0 ? "accounts" : "list")}
                    >
                      Kết nối
                    </button>
                    <span className="muted">›</span>
                    <span className="oc-integrations-row__icon mono" aria-hidden="true">
                      {monogram(activeProvider.display_name)}
                    </span>
                    <Dialog.Title className="modal__title">
                      {activeProvider.display_name}
                    </Dialog.Title>
                  </div>
                  <Dialog.Close asChild>
                    <button type="button" className="v2-icon-btn" aria-label="Đóng">
                      ✕
                    </button>
                  </Dialog.Close>
                </div>

                <div className="oc-integrations-dialog__form stack" style={{ gap: 8 }}>
                  <p className="muted" style={{ margin: "0 0 4px", fontSize: "13px" }}>
                    Chọn cách kết nối {activeProvider.display_name}.
                  </p>
                  {(activeProvider.auth_methods ?? []).map((method) => (
                    <button
                      key={method.method_id}
                      type="button"
                      className="oc-integrations-row"
                      disabled={oauthStartMutation.isPending || connectMutation.isPending}
                      onClick={() => handleSelectMethod(method)}
                    >
                      <span className="oc-integrations-row__name">{method.label}</span>
                      <span className="muted" style={{ marginLeft: "auto" }}>
                        ›
                      </span>
                    </button>
                  ))}
                  {errorText ? (
                    <p
                      role="alert"
                      className="text-danger"
                      style={{ margin: "4px 0 0", fontSize: "12.5px" }}
                    >
                      {errorText}
                    </p>
                  ) : null}
                </div>
              </>
            ) : step === "oauth" && activeProvider && oauthFlow ? (
              <>
                <div className="oc-integrations-dialog__breadcrumb">
                  <div className="row" style={{ gap: 6 }}>
                    <button
                      type="button"
                      data-variant="ghost"
                      className="oc-integrations-dialog__back"
                      onClick={() => {
                        if (oauthFlow.status === "pending") {
                          void api
                            .cancelProviderOAuth(workspaceId, oauthFlow.flow_id)
                            .catch(() => undefined);
                        }
                        setStep("methods");
                      }}
                    >
                      Kết nối
                    </button>
                    <span className="muted">›</span>
                    <span className="oc-integrations-row__icon mono" aria-hidden="true">
                      {monogram(activeProvider.display_name)}
                    </span>
                    <Dialog.Title className="modal__title">
                      {activeProvider.display_name}
                    </Dialog.Title>
                  </div>
                  <Dialog.Close asChild>
                    <button type="button" className="v2-icon-btn" aria-label="Đóng">
                      ✕
                    </button>
                  </Dialog.Close>
                </div>

                <div className="oc-integrations-dialog__form stack" style={{ gap: 12 }}>
                  <p className="muted" style={{ margin: 0, fontSize: "13px" }}>
                    {oauthFlow.instructions}
                  </p>
                  {oauthFlow.user_code ? (
                    <div className="oc-settings-group" style={{ padding: "12px 16px" }}>
                      <div className="row" style={{ justifyContent: "space-between" }}>
                        <span className="muted" style={{ fontSize: "12px" }}>
                          Mã thiết bị
                        </span>
                        <strong
                          className="mono"
                          style={{ fontSize: "18px", letterSpacing: "0.08em" }}
                        >
                          {oauthFlow.user_code}
                        </strong>
                      </div>
                    </div>
                  ) : null}
                  {errorText ? (
                    <p
                      role="alert"
                      className="text-danger"
                      style={{ margin: 0, fontSize: "12.5px" }}
                    >
                      {errorText}
                    </p>
                  ) : (
                    <p className="muted" style={{ margin: 0, fontSize: "12.5px" }}>
                      Đang chờ xác nhận từ {activeProvider.display_name}…
                    </p>
                  )}
                  <div className="row" style={{ justifyContent: "space-between", marginTop: 4 }}>
                    <a
                      href={oauthFlow.authorize_url}
                      target="_blank"
                      rel="noopener noreferrer"
                      className="oc-connect-btn"
                      style={{ textDecoration: "none" }}
                    >
                      Mở trang đăng nhập
                    </a>
                    <button
                      type="button"
                      data-variant="ghost"
                      onClick={() => {
                        void api
                          .cancelProviderOAuth(workspaceId, oauthFlow.flow_id)
                          .catch(() => undefined);
                        setStep("methods");
                      }}
                    >
                      Quay lại
                    </button>
                  </div>
                </div>
              </>
            ) : activeProvider ? (
              <>
                <div className="oc-integrations-dialog__breadcrumb">
                  <div className="row" style={{ gap: 6 }}>
                    <button
                      type="button"
                      data-variant="ghost"
                      className="oc-integrations-dialog__back"
                      onClick={() =>
                        setStep(
                          (activeProvider.auth_methods?.length ?? 0) > 1
                            ? "methods"
                            : activeConnections.length > 0
                              ? "accounts"
                              : "list",
                        )
                      }
                    >
                      Kết nối
                    </button>
                    <span className="muted">›</span>
                    <span className="oc-integrations-row__icon mono" aria-hidden="true">
                      {monogram(activeProvider.display_name)}
                    </span>
                    <Dialog.Title className="modal__title">
                      {activeProvider.display_name}
                    </Dialog.Title>
                  </div>
                  <Dialog.Close asChild>
                    <button type="button" className="v2-icon-btn" aria-label="Đóng">
                      ✕
                    </button>
                  </Dialog.Close>
                </div>

                <form
                  className="oc-integrations-dialog__form stack"
                  onSubmit={(event) => {
                    event.preventDefault();
                    connectMutation.mutate(false);
                  }}
                >
                  <p className="muted" style={{ margin: 0, fontSize: "13px" }}>
                    Nhập khóa API {activeProvider.display_name} để kết nối tài khoản và sử dụng các
                    mô hình trong AgentQA.
                  </p>

                  <label className="stack" style={{ gap: 6 }}>
                    <span style={{ fontWeight: 600, fontSize: "13px" }}>
                      Khóa API {activeProvider.display_name}
                    </span>
                    <input
                      type="password"
                      aria-label="API Key"
                      placeholder="khóa API"
                      value={apiKey}
                      autoFocus
                      required
                      onChange={(event) => setApiKey(event.target.value)}
                    />
                  </label>

                  <div>
                    <button
                      type="button"
                      data-variant="ghost"
                      style={{ padding: "2px 4px", fontSize: "12px" }}
                      onClick={() => setShowAdvanced((prev) => !prev)}
                    >
                      {showAdvanced ? "▾ Ẩn tùy chọn nâng cao" : "▸ Tùy chọn nâng cao"}
                    </button>
                  </div>

                  {showAdvanced ? (
                    <div className="stack" style={{ gap: 8 }}>
                      <label className="stack" style={{ gap: 4 }}>
                        <span className="muted" style={{ fontSize: "12px" }}>
                          Tên tài khoản / kết nối
                        </span>
                        <input
                          aria-label="Tên kết nối"
                          value={label}
                          onChange={(event) => setLabel(event.target.value)}
                        />
                      </label>
                      <label className="stack" style={{ gap: 4 }}>
                        <span className="muted" style={{ fontSize: "12px" }}>
                          Base URL
                        </span>
                        <input
                          aria-label="Base URL"
                          className="mono"
                          value={baseUrl}
                          onChange={(event) => setBaseUrl(event.target.value)}
                        />
                      </label>
                      {activeProvider.curated_models.length > 0 ? (
                        <div className="stack" style={{ gap: 4 }}>
                          <span className="muted" style={{ fontSize: "12px" }}>
                            Model mặc định
                          </span>
                          <SelectMenu
                            ariaLabel="Model mặc định"
                            value={defaultModel}
                            options={activeProvider.curated_models.map((m) => ({
                              value: m.model_id,
                              label: m.display_name,
                              description: m.model_id,
                            }))}
                            onChange={(next) => setDefaultModel(next)}
                          />
                        </div>
                      ) : null}
                      <label className="row" style={{ fontSize: "12.5px" }}>
                        <input
                          type="checkbox"
                          checked={autoProbe}
                          onChange={(event) => setAutoProbe(event.target.checked)}
                        />
                        Tự động kiểm tra kết nối (Probe) sau khi lưu
                      </label>
                    </div>
                  ) : null}

                  {errorText ? (
                    <p
                      role="alert"
                      className="text-danger"
                      style={{ margin: 0, fontSize: "12.5px" }}
                    >
                      {errorText}
                    </p>
                  ) : null}

                  {receipt && !receipt.ok ? (
                    <p
                      role="status"
                      className="text-warning"
                      style={{ margin: 0, fontSize: "12.5px" }}
                    >
                      Đã lưu kết nối nhưng kiểm tra thất bại:{" "}
                      {receipt.error ?? "không rõ nguyên nhân"}
                    </p>
                  ) : null}

                  <div className="row" style={{ justifyContent: "flex-end", marginTop: 4 }}>
                    <button
                      type="submit"
                      className="btn-primary"
                      disabled={connectMutation.isPending || apiKey.trim() === ""}
                    >
                      {connectMutation.isPending ? "Đang kết nối…" : "Tiếp tục"}
                    </button>
                  </div>
                </form>
              </>
            ) : null}
          </Dialog.Content>
        </Dialog.Portal>
      </Dialog.Root>

      <CustomProviderForm
        open={customOpen}
        onOpenChange={setCustomOpen}
        workspaceId={workspaceId}
        onCreated={(conn) => onConnected?.(conn)}
      />
    </>
  );
}
