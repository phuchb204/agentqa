import { useEffect, useMemo, useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";

import { normalizeVietnameseSearch } from "../../app/search";

import { ApiClientError } from "../../api/client";
import { useApi } from "../../api/context";
import type { ProviderConnectionSpec, ProviderDefinition, ProviderRole } from "../../api/types";
import { CheckIcon, PlusIcon, SearchIcon } from "../../components/Icons";
import { ConnectProviderDialog } from "./ConnectProviderDialog";
import { CustomProviderForm } from "./CustomProviderForm";
import { ModelPicker } from "./ModelPicker";

type RoleFilter = "all" | ProviderRole;

const PROVIDER_DESCRIPTIONS: Record<string, string> = {
  opencode_go: "Mô hình chuẩn cho Chat, biên soạn ca kiểm thử và chẩn đoán",
  opencode_go_decision:
    "3 mô hình Decision gốc trong gói OpenCode Go (Jev 1.14, Gemini Decision 1, GPT-6 Luna Decision)",
  opencode_zen:
    "Mô hình Decision gốc trên OpenCode Zen/Console (Jev 1.13 Free, Jev 1.14, Gemini Decision 1, GPT-6 Luna Decision)",
  commandcode: "Các mô hình Chat và suy luận qua Command Code API",
  commandcode_decision: "Mô hình Decision gốc (System One) qua Command Code",
  jev_direct: "Mô hình Decision gốc (Jev) trực tiếp từ TypeSafe System One",
  google_gemini_decision:
    "Mô hình Decision gốc (Gemini Decision 1) cho điều phối trình duyệt tự động",
  google_gemini: "Các mô hình Gemini tốc độ cao cho văn bản, hình ảnh và công cụ",
  openai: "Các mô hình GPT nhanh và mạnh mẽ cho tác vụ AI đa dụng",
  anthropic: "Truy cập trực tiếp các mô hình Claude bằng khóa API",
  openrouter: "Truy cập tất cả các mô hình được hỗ trợ từ một nhà cung cấp",
  deepseek: "Các mô hình DeepSeek tối ưu suy luận và phân tích kỹ thuật",
  ollama: "Chạy mô hình cục bộ trên máy không cần gửi dữ liệu ra ngoài",
};

const HIDDEN_CATALOG_PROVIDERS = new Set(["openrouter_decision"]);

function displayConnectionModel(conn: ProviderConnectionSpec): string | null {
  if (
    conn.provider_id === "google_gemini_decision" &&
    (!conn.default_model || !conn.default_model.toLowerCase().startsWith("gemini-decision"))
  ) {
    return "gemini-decision-1";
  }
  return conn.default_model ?? null;
}

function errorMessage(error: unknown): string {
  return error instanceof ApiClientError ? error.message : "Thao tác provider thất bại";
}

function connectionStatusLabel(status: ProviderConnectionSpec["status"]): string {
  switch (status) {
    case "active":
      return "Khóa API";
    case "degraded":
      return "Suy giảm";
    case "error":
      return "Lỗi";
    case "disabled":
      return "Đã thu hồi";
  }
}

function providerMonogram(name: string): string {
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

export function ProvidersPage({
  workspaceId,
  canManage,
}: {
  workspaceId: string;
  canManage: boolean;
}) {
  const api = useApi();
  const queryClient = useQueryClient();
  const [roleFilter, setRoleFilter] = useState<RoleFilter>("all");
  const [search, setSearch] = useState("");
  const [connectingProvider, setConnectingProvider] = useState<ProviderDefinition | null>(null);
  const [customOpen, setCustomOpen] = useState(false);
  const [rotateId, setRotateId] = useState<string | null>(null);
  const [rotateKey, setRotateKey] = useState("");
  const [toast, setToast] = useState<{ tone: "success" | "error"; text: string } | null>(null);

  useEffect(() => {
    if (!toast) return;
    const timer = window.setTimeout(() => setToast(null), 4500);
    return () => window.clearTimeout(timer);
  }, [toast]);

  const catalogQuery = useQuery({
    queryKey: ["provider-catalog", workspaceId],
    queryFn: () => api.listProviderCatalog(workspaceId),
  });

  const connectionsQuery = useQuery({
    queryKey: ["provider-connections", workspaceId],
    queryFn: () => api.listProviderConnections(workspaceId),
  });

  const bindingsQuery = useQuery({
    queryKey: ["provider-bindings", workspaceId],
    queryFn: () => api.getModelBindings(workspaceId),
  });

  const legacyRefsQuery = useQuery({
    queryKey: ["credential-references", workspaceId],
    queryFn: () => api.listCredentialReferences(workspaceId),
    enabled: canManage,
  });

  const updateBindingsMutation = useMutation({
    mutationFn: (patch: {
      llm_connection_id?: string | null;
      llm_model_id?: string | null;
      decision_connection_id?: string | null;
      decision_model_id?: string | null;
    }) => api.updateModelBindings(workspaceId, patch),
    onSuccess: async () => {
      setToast({ tone: "success", text: "Đã cập nhật model mặc định cho workspace." });
      await queryClient.invalidateQueries({ queryKey: ["provider-bindings", workspaceId] });
    },
    onError: (error) => setToast({ tone: "error", text: errorMessage(error) }),
  });

  const probeMutation = useMutation({
    mutationFn: (connectionId: string) => api.probeProviderConnection(workspaceId, connectionId),
    onSuccess: async ({ receipt }) => {
      setToast(
        receipt.ok
          ? {
              tone: "success",
              text:
                receipt.discovered_models.length > 0
                  ? `Kiểm tra thành công (${receipt.latency_ms ?? 0}ms, phát hiện ${receipt.discovered_models.length} model).`
                  : `Kiểm tra thành công (${receipt.latency_ms ?? 0}ms).`,
            }
          : {
              tone: "error",
              text: `Kiểm tra thất bại: ${receipt.error ?? "không rõ lỗi"}`,
            },
      );
      await queryClient.invalidateQueries({ queryKey: ["provider-connections", workspaceId] });
    },
    onError: (error) => setToast({ tone: "error", text: errorMessage(error) }),
  });

  const rotateMutation = useMutation({
    mutationFn: ({ connectionId, key }: { connectionId: string; key: string }) =>
      api.rotateProviderConnection(workspaceId, connectionId, key),
    onSuccess: async () => {
      setRotateId(null);
      setRotateKey("");
      setToast({ tone: "success", text: "Đã xoay API key thành công." });
      await queryClient.invalidateQueries({ queryKey: ["provider-connections", workspaceId] });
    },
    onError: (error) => setToast({ tone: "error", text: errorMessage(error) }),
  });

  const revokeMutation = useMutation({
    mutationFn: (connectionId: string) =>
      api.revokeProviderConnection(workspaceId, connectionId, "owner revoke"),
    onSuccess: async () => {
      setToast({ tone: "success", text: "Đã ngắt kết nối provider." });
      await queryClient.invalidateQueries({ queryKey: ["provider-connections", workspaceId] });
    },
    onError: (error) => setToast({ tone: "error", text: errorMessage(error) }),
  });

  const catalog = useMemo(() => catalogQuery.data ?? [], [catalogQuery.data]);
  const connections = useMemo(() => connectionsQuery.data ?? [], [connectionsQuery.data]);
  const bindings = bindingsQuery.data;

  const activeLegacyRefs = useMemo(
    () =>
      new Set(
        (legacyRefsQuery.data ?? [])
          .filter((item) => item.status === "active")
          .map((item) => item.credential_ref),
      ),
    [legacyRefsQuery.data],
  );

  const activeConnectedProviderIds = useMemo(
    () =>
      new Set(
        connections.filter((conn) => conn.status === "active").map((conn) => conn.provider_id),
      ),
    [connections],
  );

  const searchLower = normalizeVietnameseSearch(search);

  const filteredConnections = useMemo(
    () =>
      connections.filter((conn) => {
        if (roleFilter !== "all" && !conn.roles.includes(roleFilter)) return false;
        if (!searchLower) return true;
        return normalizeVietnameseSearch(
          `${conn.label} ${conn.provider_id} ${conn.default_model ?? ""} ${conn.enabled_models.join(" ")}`,
        ).includes(searchLower);
      }),
    [connections, roleFilter, searchLower],
  );

  const filteredCatalog = useMemo(
    () =>
      catalog.filter((provider) => {
        if (provider.is_custom || HIDDEN_CATALOG_PROVIDERS.has(provider.provider_id)) return false;
        if (roleFilter !== "all" && !provider.roles.includes(roleFilter)) return false;
        if (!searchLower) return true;
        return normalizeVietnameseSearch(
          `${provider.display_name} ${provider.provider_id}`,
        ).includes(searchLower);
      }),
    [catalog, roleFilter, searchLower],
  );

  function isProviderLegacyReady(provider: ProviderDefinition): boolean {
    if (activeConnectedProviderIds.has(provider.provider_id)) return true;
    if (activeLegacyRefs.has(provider.provider_id)) return true;
    if (provider.legacy_route && activeLegacyRefs.has(provider.legacy_route)) return true;
    if (
      (provider.provider_id === "opencode_go" || provider.provider_id === "opencode_go_decision") &&
      activeLegacyRefs.has("opencode_go")
    ) {
      return true;
    }
    if (
      (provider.provider_id === "commandcode" || provider.provider_id === "commandcode_decision") &&
      activeLegacyRefs.has("commandcode")
    ) {
      return true;
    }
    return false;
  }

  return (
    <div className="stack" data-testid="settings-providers" style={{ gap: 22 }}>
      <section className="oc-settings-section" data-testid="provider-binding-bar">
        <div className="oc-settings-section__head">
          <h3 className="oc-settings-section__title">Model mặc định</h3>
          {canManage ? (
            <button
              type="button"
              className="oc-connect-btn"
              data-testid="add-custom-provider"
              onClick={() => setCustomOpen(true)}
            >
              <PlusIcon size={12} />
              <span>Tùy chỉnh (BYOK)</span>
            </button>
          ) : null}
        </div>
        <div className="oc-settings-group">
          <div className="oc-settings-row">
            <div className="oc-settings-row__meta">
              <span className="oc-settings-row__label">LLM mặc định</span>
              <span className="oc-settings-row__desc">
                Dùng cho Chat, biên soạn ca kiểm thử và chẩn đoán lỗi.
              </span>
            </div>
            <ModelPicker
              workspaceId={workspaceId}
              role="llm"
              label="LLM"
              compact
              connections={connections}
              catalog={catalog}
              selectedConnectionId={bindings?.llm_connection_id}
              selectedModelId={bindings?.llm_model_id}
              disabled={!canManage || updateBindingsMutation.isPending}
              testId="model-picker-llm"
              onSelect={(connectionId, modelId) =>
                updateBindingsMutation.mutate({
                  llm_connection_id: connectionId,
                  llm_model_id: modelId,
                  decision_connection_id: bindings?.decision_connection_id ?? null,
                  decision_model_id: bindings?.decision_model_id ?? null,
                })
              }
            />
          </div>
          <div className="oc-settings-row">
            <div className="oc-settings-row__meta">
              <span className="oc-settings-row__label">Decision mặc định</span>
              <span className="oc-settings-row__desc">
                Dùng cho điều phối trình duyệt tự động và tự phục hồi (healing).
              </span>
            </div>
            <ModelPicker
              workspaceId={workspaceId}
              role="decision"
              label="Decision"
              compact
              connections={connections}
              catalog={catalog}
              selectedConnectionId={bindings?.decision_connection_id}
              selectedModelId={bindings?.decision_model_id}
              disabled={!canManage || updateBindingsMutation.isPending}
              testId="model-picker-decision"
              onSelect={(connectionId, modelId) =>
                updateBindingsMutation.mutate({
                  llm_connection_id: bindings?.llm_connection_id ?? null,
                  llm_model_id: bindings?.llm_model_id ?? null,
                  decision_connection_id: connectionId,
                  decision_model_id: modelId,
                })
              }
            />
          </div>
        </div>
      </section>

      {toast ? (
        <div
          role="status"
          aria-live="polite"
          className={`oc-toast oc-toast--${toast.tone}`}
          data-testid="provider-status-toast"
        >
          {toast.tone === "success" ? <CheckIcon size={14} className="oc-toast__icon" /> : null}
          <span className="oc-toast__text">{toast.text}</span>
          <button
            type="button"
            data-variant="ghost"
            className="oc-toast__close"
            aria-label="Đóng thông báo"
            onClick={() => setToast(null)}
          >
            ✕
          </button>
        </div>
      ) : null}

      <div className="provider-toolbar">
        <div className="provider-filters" role="group" aria-label="Lọc theo vai trò provider">
          {(
            [
              { id: "all", label: "Tất cả" },
              { id: "llm", label: "LLM" },
              { id: "decision", label: "Decision" },
            ] as const
          ).map((item) => (
            <button
              key={item.id}
              type="button"
              className="provider-filter-btn"
              data-active={roleFilter === item.id ? "true" : "false"}
              data-testid={`provider-filter-${item.id}`}
              onClick={() => setRoleFilter(item.id)}
            >
              {item.label}
            </button>
          ))}
        </div>
        <div className="oc-settings__search provider-search-box">
          <SearchIcon size={13} className="muted" />
          <input
            type="search"
            aria-label="Tìm provider"
            placeholder="Tìm nhà cung cấp hoặc model…"
            value={search}
            onChange={(event) => setSearch(event.target.value)}
          />
        </div>
      </div>

      <section className="oc-settings-section" data-testid="providers-connected">
        <h3 className="oc-settings-section__title">Nhà cung cấp được kết nối</h3>
        <div className="oc-settings-group">
          {connectionsQuery.isLoading ? (
            <div className="oc-settings-row">
              <span className="oc-settings-row__desc">Đang tải danh sách kết nối…</span>
            </div>
          ) : filteredConnections.length === 0 ? (
            <div className="oc-settings-row">
              <span className="oc-settings-row__desc">
                Chưa có kết nối nào. Chọn một nhà cung cấp phổ biến bên dưới để kết nối.
              </span>
            </div>
          ) : (
            filteredConnections.map((conn) => (
              <article
                key={conn.connection_id}
                className="oc-settings-row oc-settings-row--stack"
                data-connection-status={conn.status}
                data-readiness={conn.status === "active" ? "ready" : "missing"}
              >
                <div className="oc-provider-row">
                  <span className="oc-provider-glyph mono" aria-hidden="true">
                    {providerMonogram(conn.label)}
                  </span>
                  <div className="oc-settings-row__meta">
                    <div className="row" style={{ gap: 8 }}>
                      <span className="oc-settings-row__label">{conn.label}</span>
                      <span
                        className={`oc-subtle-tag ${conn.status === "error" ? "oc-subtle-tag--danger" : ""}`}
                      >
                        {conn.provider_id === "custom"
                          ? "Tùy chỉnh"
                          : connectionStatusLabel(conn.status)}
                      </span>
                    </div>
                    {displayConnectionModel(conn) || conn.capabilities_receipt ? (
                      <span className="oc-settings-row__desc mono">
                        {[
                          displayConnectionModel(conn),
                          conn.key_hint,
                          conn.capabilities_receipt
                            ? conn.capabilities_receipt.ok
                              ? `Đã kết nối (${conn.capabilities_receipt.latency_ms ?? 0} ms)`
                              : `Lỗi: ${conn.capabilities_receipt.error ?? "không rõ"}`
                            : null,
                        ]
                          .filter(Boolean)
                          .join(", ")}
                      </span>
                    ) : null}
                  </div>
                  {canManage ? (
                    <div className="oc-provider-row__actions">
                      <button
                        type="button"
                        className="oc-inline-action"
                        disabled={probeMutation.isPending || conn.status === "disabled"}
                        onClick={() => probeMutation.mutate(conn.connection_id)}
                      >
                        Kiểm tra
                      </button>
                      <button
                        type="button"
                        className="oc-inline-action"
                        disabled={conn.status === "disabled"}
                        onClick={() => {
                          setRotateId(rotateId === conn.connection_id ? null : conn.connection_id);
                          setRotateKey("");
                        }}
                      >
                        Xoay khóa
                      </button>
                      {conn.status !== "disabled" ? (
                        <button
                          type="button"
                          className="oc-inline-action oc-inline-action--danger"
                          disabled={revokeMutation.isPending}
                          onClick={() => revokeMutation.mutate(conn.connection_id)}
                        >
                          Ngắt kết nối
                        </button>
                      ) : null}
                    </div>
                  ) : null}
                </div>

                {rotateId === conn.connection_id ? (
                  <div className="row" style={{ width: "100%", paddingLeft: 32, gap: 8 }}>
                    <input
                      type="password"
                      aria-label={`API key mới cho ${conn.label}`}
                      placeholder="Nhập API key mới…"
                      value={rotateKey}
                      onChange={(event) => setRotateKey(event.target.value)}
                      style={{ flex: 1 }}
                    />
                    <button
                      type="button"
                      className="btn-primary"
                      disabled={rotateMutation.isPending || rotateKey.trim() === ""}
                      onClick={() =>
                        rotateMutation.mutate({
                          connectionId: conn.connection_id,
                          key: rotateKey.trim(),
                        })
                      }
                    >
                      Lưu khóa
                    </button>
                  </div>
                ) : null}
              </article>
            ))
          )}
        </div>
      </section>

      <section className="oc-settings-section" data-testid="providers-available">
        <h3 className="oc-settings-section__title">Nhà cung cấp phổ biến</h3>
        <div className="oc-settings-group">
          {catalogQuery.isLoading ? (
            <div className="oc-settings-row">
              <span className="oc-settings-row__desc">Đang tải danh mục nhà cung cấp…</span>
            </div>
          ) : (
            filteredCatalog.map((provider) => {
              const ready = isProviderLegacyReady(provider);
              const firstModelId = provider.curated_models[0]?.model_id ?? null;
              const description =
                PROVIDER_DESCRIPTIONS[provider.provider_id] ??
                (provider.roles.includes("decision")
                  ? "Mô hình Decision gốc cho điều phối trình duyệt tự động"
                  : "Kết nối qua khóa API để sử dụng trong workspace");
              return (
                <article
                  key={provider.provider_id}
                  className="oc-settings-row"
                  data-readiness={ready ? "ready" : "missing"}
                  data-testid={`provider-card-${provider.provider_id}`}
                >
                  <div className="oc-provider-row" style={{ width: "100%" }}>
                    <span className="oc-provider-glyph mono" aria-hidden="true">
                      {providerMonogram(provider.display_name)}
                    </span>
                    <div className="oc-settings-row__meta">
                      <div className="row" style={{ gap: 8 }}>
                        <span className="oc-settings-row__label">{provider.display_name}</span>
                        {provider.provider_id === "opencode_go" ? (
                          <span className="oc-subtle-tag">Đề xuất</span>
                        ) : null}
                        {ready ? (
                          <span className="oc-subtle-tag oc-subtle-tag--ok">Môi trường</span>
                        ) : null}
                      </div>
                      <span className="oc-settings-row__desc">
                        {description}
                        {firstModelId &&
                        (provider.provider_id === "opencode_go" ||
                          provider.provider_id === "opencode_zen") ? (
                          <span className="sr-only"> {firstModelId}</span>
                        ) : null}
                      </span>
                    </div>
                    {canManage ? (
                      <div className="oc-provider-row__actions">
                        <button
                          type="button"
                          className="oc-connect-btn"
                          data-testid={`connect-provider-${provider.provider_id}`}
                          onClick={() => setConnectingProvider(provider)}
                        >
                          <PlusIcon size={12} />
                          <span>Kết nối</span>
                        </button>
                      </div>
                    ) : null}
                  </div>
                </article>
              );
            })
          )}
        </div>
      </section>

      <ConnectProviderDialog
        open={connectingProvider !== null}
        onOpenChange={(next) => {
          if (!next) setConnectingProvider(null);
        }}
        provider={connectingProvider}
        workspaceId={workspaceId}
        onConnected={(conn) => setToast({ tone: "success", text: `Đã kết nối ${conn.label}.` })}
      />

      <CustomProviderForm
        open={customOpen}
        onOpenChange={setCustomOpen}
        workspaceId={workspaceId}
        onCreated={(conn) =>
          setToast({ tone: "success", text: `Đã tạo custom provider ${conn.label}.` })
        }
      />
    </div>
  );
}
