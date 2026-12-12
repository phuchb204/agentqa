import { useState } from "react";
import * as Dialog from "@radix-ui/react-dialog";
import { useMutation, useQueryClient } from "@tanstack/react-query";

import { ApiClientError } from "../../api/client";
import { useApi } from "../../api/context";
import type {
  AuthScheme,
  DecisionMode,
  ProviderConnectionSpec,
  ProviderRole,
  WireProtocol,
} from "../../api/types";

function errorMessage(error: unknown): string {
  return error instanceof ApiClientError ? error.message : "Không thể tạo custom provider";
}

export function CustomProviderForm({
  open,
  onOpenChange,
  workspaceId,
  onCreated,
}: {
  open: boolean;
  onOpenChange: (open: boolean) => void;
  workspaceId: string;
  onCreated?: (connection: ProviderConnectionSpec) => void;
}) {
  const api = useApi();
  const queryClient = useQueryClient();
  const [label, setLabel] = useState("");
  const [baseUrl, setBaseUrl] = useState("");
  const [driver, setDriver] = useState<WireProtocol>("openai_chat");
  const [allowLlm, setAllowLlm] = useState(true);
  const [allowDecision, setAllowDecision] = useState(true);
  const [decisionMode, setDecisionMode] = useState<DecisionMode>("structured_llm");
  const [authScheme, setAuthScheme] = useState<AuthScheme>("bearer");
  const [authHeaderName, setAuthHeaderName] = useState("");
  const [apiKey, setApiKey] = useState("");
  const [modelsText, setModelsText] = useState("");
  const [defaultModel, setDefaultModel] = useState("");
  const [autoProbe, setAutoProbe] = useState(true);
  const [errorText, setErrorText] = useState<string | null>(null);

  const createMutation = useMutation({
    mutationFn: async () => {
      const roles: ProviderRole[] = [];
      if (allowLlm) roles.push("llm");
      if (allowDecision) roles.push("decision");
      const parsedModels = modelsText
        .split(",")
        .map((item) => item.trim())
        .filter((item) => item.length > 0);
      const chosenDefault = defaultModel.trim() || parsedModels[0] || null;
      const enabledModels = Array.from(
        new Set([...parsedModels, ...(chosenDefault ? [chosenDefault] : [])]),
      );

      const created = await api.createProviderConnection(workspaceId, {
        provider_id: "custom",
        label: label.trim(),
        api_key: apiKey.trim(),
        driver,
        roles: roles.length > 0 ? roles : ["llm"],
        base_url: baseUrl.trim(),
        auth_scheme: authScheme,
        auth_header_name: authScheme === "custom_header" ? authHeaderName.trim() || null : null,
        enabled_models: enabledModels,
        default_model: chosenDefault,
        decision_mode: allowDecision ? decisionMode : null,
      });

      if (autoProbe) {
        try {
          const probed = await api.probeProviderConnection(workspaceId, created.connection_id);
          return probed.connection;
        } catch {
          return created;
        }
      }
      return created;
    },
    onSuccess: async (connection) => {
      setErrorText(null);
      setLabel("");
      setBaseUrl("");
      setApiKey("");
      setModelsText("");
      setDefaultModel("");
      await queryClient.invalidateQueries({ queryKey: ["provider-connections", workspaceId] });
      await queryClient.invalidateQueries({ queryKey: ["provider-bindings", workspaceId] });
      onCreated?.(connection);
      onOpenChange(false);
    },
    onError: (error) => {
      setErrorText(errorMessage(error));
    },
  });

  const canSubmit =
    label.trim() !== "" &&
    baseUrl.trim() !== "" &&
    apiKey.trim() !== "" &&
    (allowLlm || allowDecision) &&
    !createMutation.isPending;

  return (
    <Dialog.Root open={open} onOpenChange={onOpenChange}>
      <Dialog.Portal>
        <Dialog.Overlay className="modal__overlay" />
        <Dialog.Content className="modal__content" aria-describedby={undefined}>
          <div className="modal__header">
            <Dialog.Title className="modal__title">Thêm Custom Provider (BYOK)</Dialog.Title>
            <Dialog.Close asChild>
              <button type="button" className="btn-ghost" aria-label="Đóng">
                ✕
              </button>
            </Dialog.Close>
          </div>
          <form
            className="stack"
            onSubmit={(event) => {
              event.preventDefault();
              createMutation.mutate();
            }}
          >
            <div className="row">
              <label className="stack" style={{ flex: 1 }}>
                <span>Tên kết nối</span>
                <input
                  aria-label="Tên custom provider"
                  placeholder="VD: Internal vLLM / Ollama"
                  value={label}
                  required
                  onChange={(event) => setLabel(event.target.value)}
                />
              </label>
              <label className="stack" style={{ flex: 1 }}>
                <span>Giao thức (Driver)</span>
                <select
                  aria-label="Giao thức driver"
                  value={driver}
                  onChange={(event) => {
                    const next = event.target.value as WireProtocol;
                    setDriver(next);
                    if (next === "systemone") {
                      setAllowDecision(true);
                      setAllowLlm(false);
                      setDecisionMode("native_systemone");
                      return;
                    }
                    setDecisionMode("structured_llm");
                  }}
                >
                  <option value="openai_chat">OpenAI-compatible (openai_chat)</option>
                  <option value="google_gemini">Google Gemini (google_gemini)</option>
                  <option value="anthropic_messages">Anthropic (anthropic_messages)</option>
                  <option value="systemone">SystemOne / Jev (systemone)</option>
                </select>
              </label>
            </div>

            <label className="stack">
              <span>Base URL</span>
              <input
                aria-label="Custom Base URL"
                className="mono"
                placeholder="https://api.example.com/v1"
                value={baseUrl}
                required
                onChange={(event) => setBaseUrl(event.target.value)}
              />
            </label>

            <div className="row">
              <label className="stack" style={{ flex: 1 }}>
                <span>Xác thực</span>
                <select
                  aria-label="Kiểu xác thực"
                  value={authScheme}
                  onChange={(event) => setAuthScheme(event.target.value as AuthScheme)}
                >
                  <option value="bearer">Authorization: Bearer</option>
                  <option value="x_api_key">x-api-key</option>
                  <option value="x_goog_api_key">x-goog-api-key</option>
                  <option value="custom_header">Custom Header</option>
                </select>
              </label>
              {authScheme === "custom_header" ? (
                <label className="stack" style={{ flex: 1 }}>
                  <span>Tên Header</span>
                  <input
                    aria-label="Tên Header xác thực"
                    className="mono"
                    placeholder="X-Custom-Key"
                    value={authHeaderName}
                    onChange={(event) => setAuthHeaderName(event.target.value)}
                  />
                </label>
              ) : null}
              <label className="stack" style={{ flex: 1 }}>
                <span>Chế độ Decision</span>
                <select
                  aria-label="Chế độ Decision"
                  value={decisionMode}
                  disabled={!allowDecision || driver === "systemone"}
                  onChange={(event) => setDecisionMode(event.target.value as DecisionMode)}
                >
                  <option value="structured_llm">structured (LLM JSON)</option>
                  <option value="native_systemone">native (SystemOne)</option>
                </select>
              </label>
            </div>

            <div className="row" style={{ gap: "16px" }}>
              <label className="row">
                <input
                  type="checkbox"
                  checked={allowLlm}
                  disabled={driver === "systemone"}
                  onChange={(event) => setAllowLlm(event.target.checked)}
                />
                Vai trò LLM
              </label>
              <label className="row">
                <input
                  type="checkbox"
                  checked={allowDecision}
                  onChange={(event) => setAllowDecision(event.target.checked)}
                />
                Vai trò Decision
              </label>
            </div>

            <label className="stack">
              <span>API Key</span>
              <input
                type="password"
                aria-label="Custom API Key"
                placeholder="sk-..."
                value={apiKey}
                required
                onChange={(event) => setApiKey(event.target.value)}
              />
            </label>

            <div className="row">
              <label className="stack" style={{ flex: 1 }}>
                <span>Danh sách Model (phân cách dấu phẩy)</span>
                <input
                  aria-label="Danh sách model"
                  className="mono"
                  placeholder="qwen-2.5-72b, deepseek-chat"
                  value={modelsText}
                  onChange={(event) => setModelsText(event.target.value)}
                />
              </label>
              <label className="stack" style={{ flex: 1 }}>
                <span>Model mặc định</span>
                <input
                  aria-label="Custom model mặc định"
                  className="mono"
                  placeholder="qwen-2.5-72b"
                  value={defaultModel}
                  onChange={(event) => setDefaultModel(event.target.value)}
                />
              </label>
            </div>

            <label className="row" style={{ fontSize: "var(--font-sm)" }}>
              <input
                type="checkbox"
                checked={autoProbe}
                onChange={(event) => setAutoProbe(event.target.checked)}
              />
              Kiểm tra kết nối (Probe) ngay sau khi tạo
            </label>

            {errorText ? (
              <p role="alert" className="text-danger">
                {errorText}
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
                disabled={!canSubmit}
                data-testid="submit-custom-provider"
              >
                {createMutation.isPending ? "Đang tạo…" : "Tạo Custom Provider"}
              </button>
            </div>
          </form>
        </Dialog.Content>
      </Dialog.Portal>
    </Dialog.Root>
  );
}
