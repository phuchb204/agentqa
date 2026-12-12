import { useEffect, useState } from "react";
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
import { SelectMenu } from "../../components/SelectMenu";

function errorMessage(error: unknown): string {
  return error instanceof ApiClientError ? error.message : "Không thể kết nối provider";
}

type DialogStep = "methods" | "oauth" | "api_key";

export function ConnectProviderDialog({
  open,
  onOpenChange,
  provider,
  workspaceId,
  onConnected,
}: {
  open: boolean;
  onOpenChange: (open: boolean) => void;
  provider: ProviderDefinition | null;
  workspaceId: string;
  onConnected?: (connection: ProviderConnectionSpec) => void;
}) {
  const api = useApi();
  const queryClient = useQueryClient();
  const [step, setStep] = useState<DialogStep>("api_key");
  const [label, setLabel] = useState("");
  const [apiKey, setApiKey] = useState("");
  const [baseUrl, setBaseUrl] = useState("");
  const [defaultModel, setDefaultModel] = useState("");
  const [autoProbe, setAutoProbe] = useState(true);
  const [errorText, setErrorText] = useState<string | null>(null);
  const [receipt, setReceipt] = useState<ProviderCapabilitiesReceipt | null>(null);
  const [oauthFlow, setOauthFlow] = useState<ProviderOAuthFlow | null>(null);

  useEffect(() => {
    if (!provider || !open) return;
    setStep((provider.auth_methods?.length ?? 0) > 1 ? "methods" : "api_key");
    setLabel(provider.display_name);
    setApiKey("");
    setBaseUrl(provider.default_base_url ?? "");
    setDefaultModel(provider.curated_models[0]?.model_id ?? "");
    setAutoProbe(true);
    setErrorText(null);
    setReceipt(null);
    setOauthFlow(null);
  }, [provider, open]);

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

  const connectMutation = useMutation({
    mutationFn: async (overrideAuthNone?: boolean) => {
      if (!provider) throw new Error("Thiếu thông tin provider");
      const trimmedModel = defaultModel.trim();
      const enabledModels = Array.from(
        new Set([
          ...provider.curated_models.map((item) => item.model_id),
          ...(trimmedModel ? [trimmedModel] : []),
        ]),
      );
      const created = await api.createProviderConnection(workspaceId, {
        provider_id: provider.provider_id,
        label: label.trim() || provider.display_name,
        api_key: overrideAuthNone ? "" : apiKey.trim(),
        driver: provider.default_driver,
        roles: provider.roles,
        base_url: baseUrl.trim() || provider.default_base_url || null,
        auth_scheme: overrideAuthNone ? "none" : provider.auth_scheme,
        default_model: trimmedModel || null,
        enabled_models: enabledModels,
        decision_mode: provider.decision_mode ?? null,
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
      }
    },
    onError: (error) => {
      setErrorText(errorMessage(error));
    },
  });

  const oauthStartMutation = useMutation({
    mutationFn: async (method: ProviderAuthMethod) => {
      if (!provider) throw new Error("Thiếu provider");
      return api.startProviderOAuth(workspaceId, {
        provider_id: provider.provider_id,
        method_id: method.method_id,
        label: `${provider.display_name} (${method.label})`,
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
      setErrorText(errorMessage(error));
    },
  });

  function handleSelectMethod(method: ProviderAuthMethod) {
    setErrorText(null);
    if (method.type === "api_key") {
      setStep("api_key");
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

  return (
    <Dialog.Root
      open={open}
      onOpenChange={(next) => {
        if (!next && oauthFlow && oauthFlow.status === "pending") {
          void api.cancelProviderOAuth(workspaceId, oauthFlow.flow_id).catch(() => undefined);
        }
        onOpenChange(next);
      }}
    >
      <Dialog.Portal>
        <Dialog.Overlay className="modal__overlay" />
        <Dialog.Content
          className="modal__content modal__content--compact oc-integrations-dialog"
          aria-describedby={undefined}
        >
          <div className="oc-integrations-dialog__breadcrumb">
            <div className="row" style={{ gap: 6 }}>
              {step !== "methods" && (provider?.auth_methods?.length ?? 0) > 1 ? (
                <>
                  <button
                    type="button"
                    data-variant="ghost"
                    className="oc-integrations-dialog__back"
                    onClick={() => setStep("methods")}
                  >
                    Kết nối
                  </button>
                  <span className="muted">›</span>
                </>
              ) : (
                <>
                  <span className="muted" style={{ fontSize: "13px" }}>
                    Kết nối
                  </span>
                  <span className="muted">›</span>
                </>
              )}
              <Dialog.Title className="modal__title">
                {provider?.display_name ?? "Provider"}
              </Dialog.Title>
            </div>
            <Dialog.Close asChild>
              <button type="button" className="v2-icon-btn" aria-label="Đóng">
                ✕
              </button>
            </Dialog.Close>
          </div>

          {provider && step === "methods" ? (
            <div className="oc-integrations-dialog__form stack" style={{ gap: 8 }}>
              <p className="muted" style={{ margin: "0 0 4px", fontSize: "13px" }}>
                Chọn cách kết nối {provider.display_name}.
              </p>
              {(provider.auth_methods ?? []).map((method) => (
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
          ) : provider && step === "oauth" && oauthFlow ? (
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
                    <strong className="mono" style={{ fontSize: "18px", letterSpacing: "0.08em" }}>
                      {oauthFlow.user_code}
                    </strong>
                  </div>
                </div>
              ) : null}
              {errorText ? (
                <p role="alert" className="text-danger" style={{ margin: 0, fontSize: "12.5px" }}>
                  {errorText}
                </p>
              ) : (
                <p className="muted" style={{ margin: 0, fontSize: "12.5px" }}>
                  Đang chờ xác nhận từ {provider.display_name}…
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
          ) : provider ? (
            <form
              className="oc-integrations-dialog__form stack"
              onSubmit={(event) => {
                event.preventDefault();
                connectMutation.mutate(false);
              }}
            >
              <label className="stack" style={{ gap: 6 }}>
                <span style={{ fontWeight: 600, fontSize: "13px" }}>API Key</span>
                <input
                  type="password"
                  aria-label="API Key"
                  placeholder="Nhập API key (mã hóa phía máy chủ, không hiển thị lại)"
                  value={apiKey}
                  autoFocus
                  required
                  onChange={(event) => setApiKey(event.target.value)}
                />
              </label>

              <label className="stack" style={{ gap: 4 }}>
                <span className="muted" style={{ fontSize: "12px" }}>
                  Tên kết nối
                </span>
                <input
                  aria-label="Tên kết nối"
                  value={label}
                  required
                  onChange={(event) => setLabel(event.target.value)}
                />
              </label>

              <label className="stack" style={{ gap: 4 }}>
                <span className="muted" style={{ fontSize: "12px" }}>
                  Base URL
                </span>
                <input
                  aria-label="Base URL"
                  placeholder="https://api.example.com/v1"
                  value={baseUrl}
                  required={!provider.default_base_url}
                  onChange={(event) => setBaseUrl(event.target.value)}
                  className="mono"
                />
              </label>

              <div className="stack" style={{ gap: 4 }}>
                <span className="muted" style={{ fontSize: "12px" }}>
                  Model mặc định
                </span>
                {provider.curated_models.length > 0 ? (
                  <SelectMenu
                    ariaLabel="Model mặc định"
                    value={defaultModel}
                    options={provider.curated_models.map((item) => ({
                      value: item.model_id,
                      label: item.display_name,
                      description: item.model_id,
                    }))}
                    onChange={(next) => setDefaultModel(next)}
                  />
                ) : (
                  <input
                    aria-label="Model mặc định"
                    placeholder="model-id"
                    value={defaultModel}
                    onChange={(event) => setDefaultModel(event.target.value)}
                    className="mono"
                  />
                )}
              </div>

              <label className="row" style={{ fontSize: "12.5px" }}>
                <input
                  type="checkbox"
                  checked={autoProbe}
                  onChange={(event) => setAutoProbe(event.target.checked)}
                />
                Tự động kiểm tra kết nối (Probe) sau khi lưu
              </label>

              {errorText ? (
                <p role="alert" className="text-danger" style={{ margin: 0, fontSize: "12.5px" }}>
                  {errorText}
                </p>
              ) : null}

              {receipt ? (
                <div className="panel" data-testid="connect-probe-receipt">
                  <strong className={receipt.ok ? "text-success" : "text-danger"}>
                    {receipt.ok ? "Kết nối sẵn sàng" : "Probe báo lỗi"}
                  </strong>
                  <p className="muted" style={{ margin: "4px 0 0", fontSize: "12px" }}>
                    {receipt.ok
                      ? `Độ trễ ${receipt.latency_ms ?? 0}ms · ${receipt.discovered_models.length} model được phát hiện`
                      : (receipt.error ?? "Không kiểm tra được endpoint")}
                  </p>
                </div>
              ) : null}

              <div className="row" style={{ justifyContent: "flex-end", gap: "8px", marginTop: 4 }}>
                <Dialog.Close asChild>
                  <button type="button" data-variant="ghost">
                    Hủy
                  </button>
                </Dialog.Close>
                <button
                  type="submit"
                  className="btn-primary"
                  data-testid="confirm-connect-provider"
                  disabled={connectMutation.isPending || apiKey.trim() === ""}
                >
                  {connectMutation.isPending ? "Đang kết nối…" : "Kết nối"}
                </button>
              </div>
            </form>
          ) : null}
        </Dialog.Content>
      </Dialog.Portal>
    </Dialog.Root>
  );
}
