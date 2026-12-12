import { useEffect, useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Link } from "@tanstack/react-router";

import { ApiClientError } from "../../api/client";
import { useApi } from "../../api/context";
import { canManageSettings } from "../../app/permissions";
import { useWorkspaceRole } from "../../app/use-role";
import { ProvidersPage } from "../providers/ProvidersPage";

function errorMessage(error: unknown): string {
  return error instanceof ApiClientError ? error.message : "Thao tác thất bại";
}

const SECTIONS = [
  { key: "providers", label: "Providers" },
  { key: "agent", label: "Agent & Skills" },
  { key: "mcp", label: "MCP & Quyền" },
  { key: "references", label: "Credentials" },
  { key: "workers", label: "Workers & Health" },
  { key: "retention", label: "Retention" },
] as const;

export function SettingsPage({ workspaceId, section }: { workspaceId: string; section: string }) {
  const role = useWorkspaceRole(workspaceId);
  const canManage = canManageSettings(role);
  const active = SECTIONS.some((item) => item.key === section) ? section : "providers";

  return (
    <div className="stack">
      <section className="panel">
        <div className="page-header">
          <div>
            <h2 className="panel__title">Cài đặt Workspace</h2>
            <p className="muted">
              Quản lý nhà cung cấp AI, cấu hình agent, credentials và trạng thái vận hành.
            </p>
          </div>
        </div>
        <nav className="settings-tabs" aria-label="Mục cài đặt">
          {SECTIONS.map((item) => (
            <Link
              key={item.key}
              to="/w/$workspaceId/settings/$section"
              params={{ workspaceId, section: item.key }}
              className="settings-tabs__link"
              data-status={active === item.key ? "active" : undefined}
              data-testid={`settings-tab-${item.key}`}
            >
              {item.label}
            </Link>
          ))}
        </nav>
      </section>
      {active === "providers" ? (
        <ProvidersPage workspaceId={workspaceId} canManage={canManage} />
      ) : null}
      {active === "agent" ? <AgentSkillsSection /> : null}
      {active === "mcp" ? <McpPermissionsSection /> : null}
      {active === "references" ? (
        <ReferencesSection workspaceId={workspaceId} canManage={canManage} />
      ) : null}
      {active === "workers" ? <WorkersSection /> : null}
      {active === "retention" ? <RetentionSection /> : null}
    </div>
  );
}

function AgentSkillsSection() {
  return (
    <section className="panel" data-testid="settings-agent">
      <h3 className="panel__title">Agent & Skills</h3>
      <p className="muted">
        Cấu hình vai trò Agent (QA Planner, QA Executor, QA Diagnostician, QA Reviewer), system
        prompt tùy biến và quản lý Skills sẽ sẵn sàng cùng Workspace Chat trong Wave 10C.
      </p>
    </section>
  );
}

function McpPermissionsSection() {
  return (
    <section className="panel" data-testid="settings-mcp">
      <h3 className="panel__title">MCP & Quyền</h3>
      <p className="muted">
        Cấu hình máy chủ MCP (stdio / Streamable HTTP) và chính sách xác nhận tool theo workspace sẽ
        được kích hoạt trong Wave 10C.
      </p>
    </section>
  );
}

function ReferencesSection({
  workspaceId,
  canManage,
}: {
  workspaceId: string;
  canManage: boolean;
}) {
  const api = useApi();
  const queryClient = useQueryClient();
  const [credentialRef, setCredentialRef] = useState("opencode_go");
  const [envVarName, setEnvVarName] = useState("OPENCODE_GO_API_KEY");
  const [rotateValue, setRotateValue] = useState("");
  const [rotateTarget, setRotateTarget] = useState("");
  const [message, setMessage] = useState<string | null>(null);

  const referencesQuery = useQuery({
    queryKey: ["credential-references", workspaceId],
    queryFn: () => api.listCredentialReferences(workspaceId),
  });

  const createMutation = useMutation({
    mutationFn: () => api.createCredentialReference(workspaceId, credentialRef, envVarName),
    onSuccess: async () => {
      setMessage("Đã tạo credential reference (không hiển thị giá trị)");
      await queryClient.invalidateQueries({ queryKey: ["credential-references", workspaceId] });
    },
    onError: (error) => setMessage(errorMessage(error)),
  });

  const rotateMutation = useMutation({
    mutationFn: () => api.rotateCredentialReference(workspaceId, rotateTarget, rotateValue),
    onSuccess: async () => {
      setRotateValue("");
      setMessage("Đã tạo version mới; grant/admission của version cũ bị vô hiệu");
      await queryClient.invalidateQueries({ queryKey: ["credential-references", workspaceId] });
    },
    onError: (error) => setMessage(errorMessage(error)),
  });

  const revokeMutation = useMutation({
    mutationFn: (ref: string) => api.revokeCredentialReference(workspaceId, ref, "owner revoke"),
    onSuccess: async () => {
      setMessage("Đã thu hồi credential reference; grant đang hoạt động bị vô hiệu");
      await queryClient.invalidateQueries({ queryKey: ["credential-references", workspaceId] });
    },
    onError: (error) => setMessage(errorMessage(error)),
  });

  const references = referencesQuery.data ?? [];

  return (
    <section className="panel" data-testid="settings-references">
      <h3 className="panel__title">Credential references</h3>
      <p className="muted">
        Chỉ metadata được hiển thị; không có endpoint đọc giá trị credential. Rotation tạo version
        mới và vô hiệu grant cũ.
      </p>
      {referencesQuery.isLoading ? <p className="muted">Đang tải credential references…</p> : null}
      {referencesQuery.isError && canManage ? (
        <p className="muted">Không tải được credential references.</p>
      ) : null}
      {referencesQuery.isError && !canManage ? (
        <p className="muted" data-testid="settings-permission-note">
          Vai trò hiện tại không có quyền xem cấu hình credential; liên hệ chủ sở hữu workspace.
        </p>
      ) : null}
      {referencesQuery.isSuccess && references.length === 0 ? (
        <p className="muted">Chưa có credential reference nào.</p>
      ) : null}
      {referencesQuery.isSuccess && references.length > 0 ? (
        <table>
          <thead>
            <tr>
              <th>Reference</th>
              <th>Version</th>
              <th>Kind</th>
              <th>Status</th>
              <th />
            </tr>
          </thead>
          <tbody>
            {references.map((item) => (
              <tr key={`${item.credential_ref}-${item.version}`}>
                <td className="mono">{item.credential_ref}</td>
                <td className="mono">v{item.version}</td>
                <td>{item.kind}</td>
                <td data-credential-status={item.status}>{item.status}</td>
                <td>
                  {canManage && item.status === "active" ? (
                    <button
                      type="button"
                      onClick={() => revokeMutation.mutate(item.credential_ref)}
                      disabled={revokeMutation.isPending}
                    >
                      Thu hồi
                    </button>
                  ) : null}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      ) : null}
      {canManage ? (
        <div className="stack">
          <div className="row">
            <label className="stack" style={{ flex: 1 }}>
              Reference mới
              <input
                aria-label="Credential reference"
                value={credentialRef}
                onChange={(event) => setCredentialRef(event.target.value)}
              />
            </label>
            <label className="stack" style={{ flex: 1 }}>
              Env var (local bind)
              <input
                aria-label="Env var"
                value={envVarName}
                onChange={(event) => setEnvVarName(event.target.value)}
              />
            </label>
            <button
              type="button"
              disabled={createMutation.isPending || credentialRef.trim() === ""}
              onClick={() => createMutation.mutate()}
            >
              Thêm reference
            </button>
          </div>
          <div className="row">
            <label className="stack" style={{ flex: 1 }}>
              Reference cần rotate
              <input
                aria-label="Rotate reference"
                value={rotateTarget}
                onChange={(event) => setRotateTarget(event.target.value)}
              />
            </label>
            <label className="stack" style={{ flex: 1 }}>
              Giá trị mới (không hiển thị lại)
              <input
                aria-label="Giá trị mới"
                type="password"
                value={rotateValue}
                onChange={(event) => setRotateValue(event.target.value)}
              />
            </label>
            <button
              type="button"
              disabled={
                rotateMutation.isPending || rotateTarget.trim() === "" || rotateValue === ""
              }
              onClick={() => rotateMutation.mutate()}
            >
              Rotate
            </button>
          </div>
          {message ? <p role="status">{message}</p> : null}
        </div>
      ) : referencesQuery.isError ? null : (
        <p className="muted">Vai trò hiện tại chỉ đọc cấu hình credential.</p>
      )}
    </section>
  );
}

function WorkersSection() {
  const [health, setHealth] = useState<{ status: string; version: string } | null>(null);
  const [error, setError] = useState<string | null>(null);
  useEffect(() => {
    let cancelled = false;
    fetch("/health/live")
      .then((response) => (response.ok ? response.json() : Promise.reject(new Error("health lỗi"))))
      .then((body: { status: string; version: string }) => {
        if (!cancelled) {
          setHealth(body);
        }
      })
      .catch(() => {
        if (!cancelled) {
          setError("Không đọc được health");
        }
      });
    return () => {
      cancelled = true;
    };
  }, []);
  return (
    <section className="panel" data-testid="settings-workers">
      <h3 className="panel__title">Workers & health</h3>
      {error ? <p className="muted">{error}</p> : null}
      {health ? (
        <p>
          API: <strong>{health.status}</strong> · version {health.version}
        </p>
      ) : (
        <p className="muted">Đang đọc trạng thái API…</p>
      )}
      <p className="muted">
        Chi tiết readiness queue/worker/storage theo capability vận hành sẽ hiển thị khi API tương
        ứng được bật; UI không suy diễn trạng thái thay backend.
      </p>
    </section>
  );
}

function RetentionSection() {
  return (
    <section className="panel" data-testid="settings-retention">
      <h3 className="panel__title">Retention</h3>
      <p className="muted">
        Chưa có capability cấu hình retention trong phiên bản này; artifact lifecycle và tombstone
        được quản lý bởi dịch vụ vận hành. UI không hiển thị thao tác không được backend hỗ trợ.
      </p>
    </section>
  );
}
