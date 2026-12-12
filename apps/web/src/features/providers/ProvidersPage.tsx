import { useMemo, useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";

import { ApiClientError } from "../../api/client";
import { useApi } from "../../api/context";
import type { ProviderConnectionSpec, ProviderDefinition, ProviderRole } from "../../api/types";
import { ConnectProviderDialog } from "./ConnectProviderDialog";
import { CustomProviderForm } from "./CustomProviderForm";
import { DecisionModeBadge, ModelPicker } from "./ModelPicker";

type RoleFilter = "all" | ProviderRole;

function errorMessage(error: unknown): string {
  return error instanceof ApiClientError ? error.message : "Thao tác provider thất bại";
}

function connectionStatusLabel(status: ProviderConnectionSpec["status"]): string {
  switch (status) {
    case "active":
      return "Sẵn sàng";
    case "degraded":
      return "Suy giảm";
    case "error":
      return "Lỗi";
    case "disabled":
      return "Đã thu hồi";
  }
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
  const [statusMessage, setStatusMessage] = useState<string | null>(null);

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
  });

  const updateBindingsMutation = useMutation({
    mutationFn: (patch: {
      llm_connection_id?: string | null;
      llm_model_id?: string | null;
      decision_connection_id?: string | null;
      decision_model_id?: string | null;
    }) => api.updateModelBindings(workspaceId, patch),
    onSuccess: async () => {
      setStatusMessage("Đã cập nhật model mặc định cho workspace.");
      await queryClient.invalidateQueries({ queryKey: ["provider-bindings", workspaceId] });
    },
    onError: (error) => setStatusMessage(errorMessage(error)),
  });

  const probeMutation = useMutation({
    mutationFn: (connectionId: string) => api.probeProviderConnection(workspaceId, connectionId),
    onSuccess: async ({ receipt }) => {
      setStatusMessage(
        receipt.ok
          ? `Kiểm tra thành công (${receipt.latency_ms ?? 0}ms, phát hiện ${receipt.discovered_models.length} model).`
          : `Kiểm tra thất bại: ${receipt.error ?? "không rõ lỗi"}`,
      );
      await queryClient.invalidateQueries({ queryKey: ["provider-connections", workspaceId] });
    },
    onError: (error) => setStatusMessage(errorMessage(error)),
  });

  const rotateMutation = useMutation({
    mutationFn: ({ connectionId, key }: { connectionId: string; key: string }) =>
      api.rotateProviderConnection(workspaceId, connectionId, key),
    onSuccess: async () => {
      setRotateId(null);
      setRotateKey("");
      setStatusMessage("Đã xoay API key thành công.");
      await queryClient.invalidateQueries({ queryKey: ["provider-connections", workspaceId] });
    },
    onError: (error) => setStatusMessage(errorMessage(error)),
  });

  const revokeMutation = useMutation({
    mutationFn: (connectionId: string) =>
      api.revokeProviderConnection(workspaceId, connectionId, "owner revoke"),
    onSuccess: async () => {
      setStatusMessage("Đã thu hồi kết nối provider.");
      await queryClient.invalidateQueries({ queryKey: ["provider-connections", workspaceId] });
    },
    onError: (error) => setStatusMessage(errorMessage(error)),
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

  const searchLower = search.trim().toLowerCase();

  const filteredConnections = useMemo(
    () =>
      connections.filter((conn) => {
        if (roleFilter !== "all" && !conn.roles.includes(roleFilter)) return false;
        if (!searchLower) return true;
        return `${conn.label} ${conn.provider_id} ${conn.default_model ?? ""} ${conn.enabled_models.join(" ")}`
          .toLowerCase()
          .includes(searchLower);
      }),
    [connections, roleFilter, searchLower],
  );

  const filteredCatalog = useMemo(
    () =>
      catalog.filter((provider) => {
        if (provider.is_custom) return false;
        if (roleFilter !== "all" && !provider.roles.includes(roleFilter)) return false;
        if (!searchLower) return true;
        const models = provider.curated_models
          .map((m) => `${m.model_id} ${m.display_name}`)
          .join(" ");
        return `${provider.display_name} ${provider.provider_id} ${models}`
          .toLowerCase()
          .includes(searchLower);
      }),
    [catalog, roleFilter, searchLower],
  );

  function isProviderLegacyReady(provider: ProviderDefinition): boolean {
    if (activeConnectedProviderIds.has(provider.provider_id)) return true;
    if (activeLegacyRefs.has(provider.provider_id)) return true;
    if (provider.legacy_route && activeLegacyRefs.has(provider.legacy_route)) return true;
    if (
      (provider.provider_id === "commandcode" || provider.provider_id === "commandcode_decision") &&
      activeLegacyRefs.has("commandcode")
    ) {
      return true;
    }
    return false;
  }

  return (
    <div className="stack" data-testid="settings-providers">
      <section className="panel provider-binding-bar" data-testid="provider-binding-bar">
        <div className="provider-binding-bar__head">
          <div>
            <h3 className="panel__title">Model mặc định đang dùng</h3>
            <p className="muted">
              Chọn kết nối và model cho tác vụ LLM (Chat / Authoring / Chẩn đoán) và Decision (Chạy
              tự động / Healing).
            </p>
          </div>
          {canManage ? (
            <button
              type="button"
              className="btn-primary"
              data-testid="add-custom-provider"
              onClick={() => setCustomOpen(true)}
            >
              + Custom Provider (BYOK)
            </button>
          ) : null}
        </div>
        <div className="provider-binding-bar__grid">
          <div className="provider-binding-slot">
            <span className="provider-binding-slot__label">LLM mặc định</span>
            <ModelPicker
              role="llm"
              label="LLM"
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
          <div className="provider-binding-slot">
            <span className="provider-binding-slot__label">Decision mặc định</span>
            <ModelPicker
              role="decision"
              label="Decision"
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
        {statusMessage ? <p role="status">{statusMessage}</p> : null}
      </section>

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
        <input
          type="search"
          aria-label="Tìm provider"
          placeholder="Tìm provider hoặc model…"
          value={search}
          onChange={(event) => setSearch(event.target.value)}
          className="provider-search"
        />
      </div>

      <section className="panel" data-testid="providers-connected">
        <h3 className="panel__title">Đã kết nối ({filteredConnections.length})</h3>
        {connectionsQuery.isLoading ? <p className="muted">Đang tải danh sách kết nối…</p> : null}
        {!connectionsQuery.isLoading && filteredConnections.length === 0 ? (
          <p className="muted">
            Chưa có kết nối provider nào trong nhóm này. Chọn một provider bên dưới hoặc thêm Custom
            Provider (BYOK).
          </p>
        ) : (
          <div className="provider-grid">
            {filteredConnections.map((conn) => (
              <article
                key={conn.connection_id}
                className="provider-card"
                data-connection-status={conn.status}
                data-readiness={conn.status === "active" ? "ready" : "missing"}
              >
                <div className="provider-card__head">
                  <div>
                    <div className="provider-card__name">{conn.label}</div>
                    <div className="muted mono" style={{ fontSize: "var(--font-xs)" }}>
                      {conn.provider_id} · {conn.driver}
                      {conn.key_hint ? ` · ${conn.key_hint}` : ""}
                    </div>
                  </div>
                  <span
                    className={`badge ${conn.status === "active" ? "badge--success" : conn.status === "error" ? "badge--danger" : ""}`}
                  >
                    {connectionStatusLabel(conn.status)}
                  </span>
                </div>

                <div className="row" style={{ gap: "6px", flexWrap: "wrap" }}>
                  {conn.roles.map((r) => (
                    <span key={r} className="badge">
                      {r === "llm" ? "LLM" : "Decision"}
                    </span>
                  ))}
                  {conn.decision_mode ? <DecisionModeBadge mode={conn.decision_mode} /> : null}
                  {conn.default_model ? (
                    <span className="badge mono">{conn.default_model}</span>
                  ) : null}
                </div>

                {conn.capabilities_receipt ? (
                  <div className="muted" style={{ fontSize: "var(--font-xs)" }}>
                    Probe:{" "}
                    {conn.capabilities_receipt.ok
                      ? `OK · ${conn.capabilities_receipt.latency_ms ?? 0}ms`
                      : `Lỗi (${conn.capabilities_receipt.error ?? "không rõ"})`}
                    {conn.capabilities_receipt.tool_calling ? " · tools" : ""}
                    {conn.capabilities_receipt.structured_output ? " · structured" : ""}
                    {conn.capabilities_receipt.vision ? " · vision" : ""}
                  </div>
                ) : null}

                {canManage ? (
                  <div className="row" style={{ justifyContent: "flex-end", gap: "6px" }}>
                    <button
                      type="button"
                      className="btn-ghost"
                      disabled={probeMutation.isPending || conn.status === "disabled"}
                      onClick={() => probeMutation.mutate(conn.connection_id)}
                    >
                      Kiểm tra
                    </button>
                    <button
                      type="button"
                      className="btn-ghost"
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
                        className="btn-ghost text-danger"
                        disabled={revokeMutation.isPending}
                        onClick={() => revokeMutation.mutate(conn.connection_id)}
                      >
                        Thu hồi
                      </button>
                    ) : null}
                  </div>
                ) : null}

                {rotateId === conn.connection_id ? (
                  <div className="row" style={{ marginTop: "6px" }}>
                    <input
                      type="password"
                      aria-label={`API key mới cho ${conn.label}`}
                      placeholder="API key mới…"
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
            ))}
          </div>
        )}
      </section>

      <section className="panel" data-testid="providers-available">
        <h3 className="panel__title">Khả dụng ({filteredCatalog.length})</h3>
        {catalogQuery.isLoading ? <p className="muted">Đang tải danh mục provider…</p> : null}
        <div className="provider-grid">
          {filteredCatalog.map((provider) => {
            const ready = isProviderLegacyReady(provider);
            return (
              <article
                key={provider.provider_id}
                className="provider-card"
                data-readiness={ready ? "ready" : "missing"}
                data-testid={`provider-card-${provider.provider_id}`}
              >
                <div className="provider-card__head">
                  <div>
                    <div className="provider-card__name">{provider.display_name}</div>
                    <div className="muted mono" style={{ fontSize: "var(--font-xs)" }}>
                      {provider.provider_id} · {provider.default_driver}
                    </div>
                  </div>
                  <span className={`badge ${ready ? "badge--success" : ""}`}>
                    {ready ? "Sẵn sàng" : "Chưa kết nối"}
                  </span>
                </div>

                <div className="row" style={{ gap: "6px", flexWrap: "wrap" }}>
                  {provider.roles.map((r) => (
                    <span key={r} className="badge">
                      {r === "llm" ? "LLM" : "Decision"}
                    </span>
                  ))}
                  {provider.decision_mode ? (
                    <DecisionModeBadge mode={provider.decision_mode} />
                  ) : null}
                </div>

                {provider.curated_models.length > 0 ? (
                  <div className="provider-card__models">
                    {provider.curated_models.map((m) => (
                      <span key={m.model_id} className="mono provider-card__model-chip">
                        {m.model_id}
                      </span>
                    ))}
                  </div>
                ) : null}

                {canManage ? (
                  <div className="row" style={{ justifyContent: "flex-end" }}>
                    <button
                      type="button"
                      data-testid={`connect-provider-${provider.provider_id}`}
                      onClick={() => setConnectingProvider(provider)}
                    >
                      Kết nối
                    </button>
                  </div>
                ) : null}
              </article>
            );
          })}
        </div>
      </section>

      <ConnectProviderDialog
        open={connectingProvider !== null}
        onOpenChange={(next) => {
          if (!next) setConnectingProvider(null);
        }}
        provider={connectingProvider}
        workspaceId={workspaceId}
        onConnected={(conn) => setStatusMessage(`Đã kết nối ${conn.label}.`)}
      />

      <CustomProviderForm
        open={customOpen}
        onOpenChange={setCustomOpen}
        workspaceId={workspaceId}
        onCreated={(conn) => setStatusMessage(`Đã tạo custom provider ${conn.label}.`)}
      />
    </div>
  );
}
