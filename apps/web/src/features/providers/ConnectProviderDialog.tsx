import { useEffect, useState } from "react";
import * as Dialog from "@radix-ui/react-dialog";
import { useMutation, useQueryClient } from "@tanstack/react-query";

import { ApiClientError } from "../../api/client";
import { useApi } from "../../api/context";
import type {
  ProviderCapabilitiesReceipt,
  ProviderConnectionSpec,
  ProviderDefinition,
} from "../../api/types";

function errorMessage(error: unknown): string {
  return error instanceof ApiClientError ? error.message : "Không thể kết nối provider";
}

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
  const [label, setLabel] = useState("");
  const [apiKey, setApiKey] = useState("");
  const [baseUrl, setBaseUrl] = useState("");
  const [defaultModel, setDefaultModel] = useState("");
  const [autoProbe, setAutoProbe] = useState(true);
  const [errorText, setErrorText] = useState<string | null>(null);
  const [receipt, setReceipt] = useState<ProviderCapabilitiesReceipt | null>(null);

  useEffect(() => {
    if (!provider || !open) return;
    setLabel(provider.display_name);
    setApiKey("");
    setBaseUrl(provider.default_base_url ?? "");
    setDefaultModel(provider.curated_models[0]?.model_id ?? "");
    setAutoProbe(true);
    setErrorText(null);
    setReceipt(null);
  }, [provider, open]);

  const connectMutation = useMutation({
    mutationFn: async () => {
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
        api_key: apiKey.trim(),
        driver: provider.default_driver,
        roles: provider.roles,
        base_url: baseUrl.trim() || provider.default_base_url || null,
        auth_scheme: provider.auth_scheme,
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

  return (
    <Dialog.Root open={open} onOpenChange={onOpenChange}>
      <Dialog.Portal>
        <Dialog.Overlay className="modal__overlay" />
        <Dialog.Content className="modal__content" aria-describedby={undefined}>
          <div className="modal__header">
            <Dialog.Title className="modal__title">
              Kết nối {provider?.display_name ?? "Provider"}
            </Dialog.Title>
            <Dialog.Close asChild>
              <button type="button" className="btn-ghost" aria-label="Đóng">
                ✕
              </button>
            </Dialog.Close>
          </div>
          {provider ? (
            <form
              className="stack"
              onSubmit={(event) => {
                event.preventDefault();
                connectMutation.mutate();
              }}
            >
              <div className="row" style={{ gap: "6px" }}>
                {provider.roles.map((role) => (
                  <span key={role} className="badge">
                    {role === "llm" ? "LLM" : "Decision"}
                  </span>
                ))}
                <span className="badge mono">{provider.default_driver}</span>
                {provider.key_env ? (
                  <span className="muted mono" style={{ fontSize: "var(--font-xs)" }}>
                    {provider.key_env}
                  </span>
                ) : null}
              </div>

              <label className="stack">
                <span>API Key</span>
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

              <label className="stack">
                <span>Tên kết nối</span>
                <input
                  aria-label="Tên kết nối"
                  value={label}
                  required
                  onChange={(event) => setLabel(event.target.value)}
                />
              </label>

              <label className="stack">
                <span>Base URL</span>
                <input
                  aria-label="Base URL"
                  className="mono"
                  placeholder="https://..."
                  value={baseUrl}
                  onChange={(event) => setBaseUrl(event.target.value)}
                />
              </label>

              <label className="stack">
                <span>Model mặc định</span>
                {provider.curated_models.length > 0 ? (
                  <select
                    aria-label="Model mặc định"
                    value={defaultModel}
                    onChange={(event) => setDefaultModel(event.target.value)}
                  >
                    {provider.curated_models.map((item) => (
                      <option key={item.model_id} value={item.model_id}>
                        {item.display_name} ({item.model_id})
                      </option>
                    ))}
                  </select>
                ) : (
                  <input
                    aria-label="Model mặc định"
                    className="mono"
                    placeholder="model-id"
                    value={defaultModel}
                    onChange={(event) => setDefaultModel(event.target.value)}
                  />
                )}
              </label>

              <label className="row" style={{ fontSize: "var(--font-sm)" }}>
                <input
                  type="checkbox"
                  checked={autoProbe}
                  onChange={(event) => setAutoProbe(event.target.checked)}
                />
                Tự động kiểm tra kết nối (Probe) sau khi lưu
              </label>

              {errorText ? (
                <p role="alert" className="text-danger">
                  {errorText}
                </p>
              ) : null}

              {receipt && !receipt.ok ? (
                <p role="status" className="text-warning">
                  Đã lưu kết nối nhưng kiểm tra thất bại: {receipt.error ?? "không rõ nguyên nhân"}
                </p>
              ) : null}

              <div className="row" style={{ justifyContent: "flex-end" }}>
                <Dialog.Close asChild>
                  <button type="button" className="btn-ghost">
                    Hủy
                  </button>
                </Dialog.Close>
                <button
                  type="submit"
                  className="btn-primary"
                  disabled={connectMutation.isPending || apiKey.trim() === ""}
                  data-testid="confirm-connect-provider"
                >
                  {connectMutation.isPending ? "Đang kết nối…" : "Lưu & Kết nối"}
                </button>
              </div>
            </form>
          ) : null}
        </Dialog.Content>
      </Dialog.Portal>
    </Dialog.Root>
  );
}
