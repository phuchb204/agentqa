import { useEffect, useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Link } from "@tanstack/react-router";

import { useSubmissionLock } from "../../app/use-submission-lock";
import { normalizeVietnameseSearch } from "../../app/search";

import { ApiClientError } from "../../api/client";
import { useApi } from "../../api/context";
import { canManageSettings } from "../../app/permissions";
import { useSession } from "../../app/session-context";
import { UserMenu } from "../../app/shell/Sidebar";
import { useTheme } from "../../app/theme";
import { useWorkspaceRole } from "../../app/use-role";
import {
  CheckIcon,
  CheckSquareIcon,
  LayersIcon,
  MessageSquareIcon,
  PlugIcon,
  SearchIcon,
  SettingsIcon,
  TerminalIcon,
} from "../../components/Icons";
import { AgentSkillsTab, McpPermissionsTab } from "../agent-config/AgentSettingsPage";
import { ProvidersPage } from "../providers/ProvidersPage";

function errorMessage(error: unknown): string {
  return error instanceof ApiClientError ? error.message : "Thao tác thất bại";
}

function readBoolPref(key: string, fallback = false): boolean {
  try {
    const raw = window.localStorage.getItem(key);
    if (raw === null) return fallback;
    return raw === "true";
  } catch {
    return fallback;
  }
}

function writeBoolPref(key: string, value: boolean): void {
  try {
    window.localStorage.setItem(key, value ? "true" : "false");
  } catch {
    return;
  }
}

const SECTIONS = [
  {
    key: "general",
    label: "Tùy chọn",
    subtitle: "Tùy chỉnh giao diện, chủ đề và hành vi mặc định của AgentQA.",
    group: "ai",
    Icon: SettingsIcon,
  },
  {
    key: "providers",
    label: "Nhà cung cấp",
    subtitle: "Cài đặt nhà cung cấp AI (BYOK) và model mặc định cho workspace.",
    group: "ai",
    Icon: PlugIcon,
  },
  {
    key: "agent",
    label: "Agent & Skills",
    subtitle: "Cấu hình Workspace Instructions, Skills, Agent Profiles và Slash Commands.",
    group: "ai",
    Icon: MessageSquareIcon,
  },
  {
    key: "mcp",
    label: "MCP & Quyền",
    subtitle: "Kết nối Remote MCP Server và thiết lập ma trận phân quyền công cụ.",
    group: "ai",
    Icon: TerminalIcon,
  },
  {
    key: "references",
    label: "Credentials",
    subtitle: "Quản lý metadata credential references, xoay vòng version và thu hồi an toàn.",
    group: "ops",
    Icon: CheckSquareIcon,
  },
  {
    key: "workers",
    label: "Workers & Health",
    subtitle: "Theo dõi trạng thái sẵn sàng của API và các tiến trình vận hành.",
    group: "ops",
    Icon: LayersIcon,
  },
  {
    key: "retention",
    label: "Retention",
    subtitle: "Chính sách lưu giữ artifact và vòng đời dữ liệu kiểm thử.",
    group: "ops",
    Icon: LayersIcon,
  },
] as const;

export function SettingsPage({ workspaceId, section }: { workspaceId: string; section: string }) {
  const { user } = useSession();
  const role = useWorkspaceRole(workspaceId);
  const canManage = canManageSettings(role);
  const [filter, setFilter] = useState("");
  const activeSection =
    SECTIONS.find((item) => item.key === section) ??
    SECTIONS.find((item) => item.key === "providers") ??
    SECTIONS[0];
  const active = activeSection.key;

  const query = normalizeVietnameseSearch(filter);
  const visibleSections = query
    ? SECTIONS.filter((item) =>
        normalizeVietnameseSearch(`${item.label} ${item.subtitle} ${item.key}`).includes(query),
      )
    : SECTIONS;

  const aiSections = visibleSections.filter((s) => s.group === "ai");
  const opsSections = visibleSections.filter((s) => s.group === "ops");

  return (
    <div className="oc-settings">
      <aside className="oc-settings__rail" aria-label="Mục cài đặt">
        <Link to="/w/$workspaceId" params={{ workspaceId }} className="oc-settings__back">
          ← Quay lại ứng dụng
        </Link>
        <div className="oc-settings__search">
          <SearchIcon size={13} className="muted" />
          <input
            type="search"
            aria-label="Tìm mục cài đặt"
            placeholder="Tìm kiếm"
            value={filter}
            onChange={(event) => setFilter(event.target.value)}
          />
        </div>
        <nav className="settings-tabs oc-settings__nav" aria-label="Điều hướng cài đặt">
          {aiSections.length > 0 ? (
            <div className="oc-settings__group">
              {aiSections.map(({ key, label, Icon }) => (
                <Link
                  key={key}
                  to="/w/$workspaceId/settings/$section"
                  params={{ workspaceId, section: key }}
                  className="settings-tabs__link oc-settings__link"
                  data-status={active === key ? "active" : undefined}
                  data-testid={`settings-tab-${key}`}
                >
                  <Icon size={15} />
                  <span>{label}</span>
                </Link>
              ))}
            </div>
          ) : null}
          {opsSections.length > 0 ? (
            <div className="oc-settings__group oc-settings__group--spaced">
              {opsSections.map(({ key, label, Icon }) => (
                <Link
                  key={key}
                  to="/w/$workspaceId/settings/$section"
                  params={{ workspaceId, section: key }}
                  className="settings-tabs__link oc-settings__link"
                  data-status={active === key ? "active" : undefined}
                  data-testid={`settings-tab-${key}`}
                >
                  <Icon size={15} />
                  <span>{label}</span>
                </Link>
              ))}
            </div>
          ) : null}
        </nav>
        {visibleSections.length === 0 ? (
          <p className="muted" role="status">
            Không tìm thấy mục cài đặt phù hợp.
          </p>
        ) : null}
        {!user.local_mode ? (
          <div className="oc-settings__group oc-settings__group--spaced">
            <UserMenu role={role} collapsed={false} />
          </div>
        ) : null}
      </aside>

      <div className="oc-settings__content stack">
        <header className="oc-settings__header">
          <h2 className="oc-settings__title">{activeSection.label}</h2>
          <p className="oc-settings__subtitle">{activeSection.subtitle}</p>
        </header>

        {active === "general" ? (
          <GeneralPreferencesSection workspaceId={workspaceId} canManage={canManage} />
        ) : null}
        {active === "providers" ? (
          <ProvidersPage workspaceId={workspaceId} canManage={canManage} />
        ) : null}
        {active === "agent" ? (
          <AgentSkillsTab workspaceId={workspaceId} canManage={canManage} />
        ) : null}
        {active === "mcp" ? (
          <McpPermissionsTab workspaceId={workspaceId} canManage={canManage} />
        ) : null}
        {active === "references" ? (
          <ReferencesSection workspaceId={workspaceId} canManage={canManage} />
        ) : null}
        {active === "workers" ? <WorkersSection /> : null}
        {active === "retention" ? (
          <RetentionSection workspaceId={workspaceId} canManage={canManage} />
        ) : null}
      </div>
    </div>
  );
}

function ToggleSwitch({
  checked,
  label,
  onChange,
}: {
  checked: boolean;
  label: string;
  onChange: (next: boolean) => void;
}) {
  return (
    <button
      type="button"
      role="switch"
      aria-checked={checked}
      aria-label={label}
      className="oc-switch"
      data-checked={checked ? "true" : "false"}
      onClick={() => onChange(!checked)}
    >
      <span className="oc-switch__thumb" />
    </button>
  );
}

function GeneralPreferencesSection({
  workspaceId,
  canManage,
}: {
  workspaceId: string;
  canManage: boolean;
}) {
  const api = useApi();
  const queryClient = useQueryClient();
  const { theme, contrast, setTheme, setContrast } = useTheme();
  const [keepInspector, setKeepInspector] = useState(() =>
    readBoolPref("agentqa.keepInspectorOpen", false),
  );
  const [resetNote, setResetNote] = useState<string | null>(null);
  const workspacesQuery = useQuery({
    queryKey: ["workspaces"],
    queryFn: () => api.listWorkspaces(),
  });
  const currentWorkspace = (workspacesQuery.data ?? []).find((item) => item.id === workspaceId);
  const [workspaceName, setWorkspaceName] = useState("");
  const [workspaceDraftDirty, setWorkspaceDraftDirty] = useState(false);
  const [workspaceStatus, setWorkspaceStatus] = useState<string | null>(null);
  const effectiveWorkspaceName = workspaceDraftDirty
    ? workspaceName
    : (currentWorkspace?.name ?? "");

  const renameMutation = useMutation({
    mutationFn: async () => {
      if (!api.renameWorkspace) {
        throw new Error("Không hỗ trợ đổi tên không gian làm việc");
      }
      return api.renameWorkspace(workspaceId, effectiveWorkspaceName.trim());
    },
    onSuccess: async () => {
      setWorkspaceDraftDirty(false);
      setWorkspaceStatus("Đã lưu tên không gian làm việc.");
      await queryClient.invalidateQueries({ queryKey: ["workspaces"] });
    },
    onError: (err) => {
      setWorkspaceStatus(
        err instanceof ApiClientError ? err.message : "Không thể đổi tên không gian làm việc.",
      );
    },
  });

  return (
    <div className="stack" style={{ gap: 22 }} data-testid="settings-general">
      {canManage && api.renameWorkspace ? (
        <section className="oc-settings-section">
          <h3 className="oc-settings-section__title">Không gian làm việc</h3>
          <div className="oc-settings-group">
            <div className="oc-settings-row">
              <div className="oc-settings-row__meta">
                <span className="oc-settings-row__label">Tên hiển thị</span>
                <span className="oc-settings-row__desc">
                  Tên không gian làm việc hiển thị trên thanh điều hướng và tiêu đề.
                </span>
              </div>
              <div className="row" style={{ gap: 8 }}>
                <input
                  aria-label="Tên không gian làm việc"
                  value={effectiveWorkspaceName}
                  onChange={(event) => {
                    setWorkspaceName(event.target.value);
                    setWorkspaceDraftDirty(true);
                  }}
                  placeholder="Tên không gian làm việc"
                  style={{ width: 220 }}
                />
                <button
                  type="button"
                  className="oc-inline-action"
                  disabled={renameMutation.isPending || !effectiveWorkspaceName.trim()}
                  onClick={() => renameMutation.mutate()}
                >
                  Lưu tên
                </button>
              </div>
            </div>
          </div>
          {workspaceStatus ? (
            <p role="status" className="muted" style={{ margin: "6px 2px 0", fontSize: "12.5px" }}>
              {workspaceStatus}
            </p>
          ) : null}
        </section>
      ) : null}
      <section className="oc-settings-section">
        <h3 className="oc-settings-section__title">Tổng quan</h3>
        <div className="oc-settings-group">
          <div className="oc-settings-row oc-settings-row--top">
            <div className="oc-settings-row__meta">
              <span className="oc-settings-row__label">Chủ đề hiển thị</span>
              <span className="oc-settings-row__desc">
                Chọn giao diện tối hoặc sáng cho toàn bộ workspace AgentQA.
              </span>
            </div>
            <div className="oc-theme-cards" role="radiogroup" aria-label="Chủ đề hiển thị">
              <button
                type="button"
                role="radio"
                aria-checked={theme === "dark"}
                className="oc-theme-card"
                data-active={theme === "dark" ? "true" : "false"}
                onClick={() => setTheme("dark")}
              >
                {theme === "dark" ? (
                  <span className="oc-theme-card__check" aria-hidden="true">
                    <CheckIcon size={10} />
                  </span>
                ) : null}
                <span className="oc-theme-card__preview oc-theme-card__preview--dark">
                  <span className="oc-theme-card__bar" />
                  <span className="oc-theme-card__body" />
                </span>
                <span className="oc-theme-card__name">Tối</span>
              </button>
              <button
                type="button"
                role="radio"
                aria-checked={theme === "light"}
                className="oc-theme-card"
                data-active={theme === "light" ? "true" : "false"}
                onClick={() => setTheme("light")}
              >
                {theme === "light" ? (
                  <span className="oc-theme-card__check" aria-hidden="true">
                    <CheckIcon size={10} />
                  </span>
                ) : null}
                <span className="oc-theme-card__preview oc-theme-card__preview--light">
                  <span className="oc-theme-card__bar" />
                  <span className="oc-theme-card__body" />
                </span>
                <span className="oc-theme-card__name">Sáng</span>
              </button>
            </div>
          </div>

          <div className="oc-settings-row">
            <div className="oc-settings-row__meta">
              <span className="oc-settings-row__label">Độ tương phản cao</span>
              <span className="oc-settings-row__desc">
                Tăng độ rõ của viền, chữ phụ và trạng thái tập trung cho khả năng đọc tốt hơn.
              </span>
            </div>
            <ToggleSwitch
              checked={contrast === "high"}
              label="Độ tương phản cao"
              onChange={(next) => setContrast(next ? "high" : "normal")}
            />
          </div>

          <div className="oc-settings-row">
            <div className="oc-settings-row__meta">
              <span className="oc-settings-row__label">Giữ thanh Inspector mở giữa các phiên</span>
              <span className="oc-settings-row__desc">
                Tự động mở sẵn khung Live Browser & Ngữ cảnh khi khởi động ứng dụng.
              </span>
            </div>
            <ToggleSwitch
              checked={keepInspector}
              label="Giữ thanh Inspector mở giữa các phiên"
              onChange={(next) => {
                setKeepInspector(next);
                writeBoolPref("agentqa.keepInspectorOpen", next);
              }}
            />
          </div>

          <div className="oc-settings-row">
            <div className="oc-settings-row__meta">
              <span className="oc-settings-row__label">Kích thước thanh bên</span>
              <span className="oc-settings-row__desc">
                Khôi phục độ rộng mặc định cho thanh điều hướng trái và bảng Inspector phải.
              </span>
            </div>
            <button
              type="button"
              className="oc-inline-action"
              onClick={() => {
                try {
                  window.localStorage.removeItem("agentqa.sidebarWidth");
                  window.localStorage.removeItem("agentqa.inspectorWidth");
                } catch {
                  return;
                }
                window.dispatchEvent(new Event("agentqa:reset-pane-widths"));
                setResetNote("Đã đặt lại độ rộng mặc định.");
              }}
            >
              Đặt lại mặc định
            </button>
          </div>
        </div>
        {resetNote ? (
          <p role="status" className="muted" style={{ margin: "6px 2px 0", fontSize: "12px" }}>
            {resetNote}
          </p>
        ) : null}
      </section>
    </div>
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
    enabled: canManage,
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
    <div className="stack" style={{ gap: 22 }} data-testid="settings-references">
      <section className="oc-settings-section">
        <h3 className="oc-settings-section__title">Credential references</h3>
        <div className="oc-settings-group">
          {referencesQuery.isLoading ? (
            <div className="oc-settings-row">
              <span className="oc-settings-row__desc">Đang tải credential references…</span>
            </div>
          ) : null}
          {referencesQuery.isError && canManage ? (
            <div className="oc-settings-row">
              <span className="oc-settings-row__desc">Không tải được credential references.</span>
            </div>
          ) : null}
          {!canManage ? (
            <div className="oc-settings-row">
              <p className="oc-settings-row__desc" data-testid="settings-permission-note">
                Vai trò hiện tại không có quyền xem cấu hình credential; liên hệ chủ sở hữu
                workspace.
              </p>
            </div>
          ) : null}
          {referencesQuery.isSuccess && references.length === 0 ? (
            <div className="oc-settings-row">
              <span className="oc-settings-row__desc">Chưa có credential reference nào.</span>
            </div>
          ) : null}
          {referencesQuery.isSuccess && references.length > 0
            ? references.map((item) => (
                <div
                  key={`${item.credential_ref}-${item.version}`}
                  className="oc-settings-row"
                  data-credential-status={item.status}
                >
                  <div className="oc-settings-row__meta">
                    <div className="row" style={{ gap: 8 }}>
                      <span className="oc-settings-row__label mono">{item.credential_ref}</span>
                      <span className="oc-subtle-tag mono">v{item.version}</span>
                      <span className="oc-subtle-tag">{item.kind}</span>
                      <span
                        className={`oc-subtle-tag ${item.status === "active" ? "oc-subtle-tag--ok" : ""}`}
                      >
                        {item.status}
                      </span>
                    </div>
                  </div>
                  {canManage && item.status === "active" ? (
                    <button
                      type="button"
                      className="oc-inline-action oc-inline-action--danger"
                      onClick={() => revokeMutation.mutate(item.credential_ref)}
                      disabled={revokeMutation.isPending}
                    >
                      Thu hồi
                    </button>
                  ) : null}
                </div>
              ))
            : null}
        </div>
      </section>

      {canManage ? (
        <section className="oc-settings-section">
          <h3 className="oc-settings-section__title">Quản lý vòng đời</h3>
          <div className="oc-settings-group">
            <div className="oc-settings-row oc-settings-row--stack">
              <div className="row" style={{ width: "100%", alignItems: "flex-end", gap: 10 }}>
                <label className="stack" style={{ flex: 1, minWidth: 160, gap: 4 }}>
                  <span className="oc-settings-row__desc">Reference mới</span>
                  <input
                    aria-label="Credential reference"
                    value={credentialRef}
                    onChange={(event) => setCredentialRef(event.target.value)}
                  />
                </label>
                <label className="stack" style={{ flex: 1, minWidth: 160, gap: 4 }}>
                  <span className="oc-settings-row__desc">Env var (local bind)</span>
                  <input
                    aria-label="Env var"
                    value={envVarName}
                    onChange={(event) => setEnvVarName(event.target.value)}
                  />
                </label>
                <button
                  type="button"
                  className="oc-connect-btn"
                  disabled={createMutation.isPending || credentialRef.trim() === ""}
                  onClick={() => createMutation.mutate()}
                >
                  Thêm reference
                </button>
              </div>
            </div>

            <div className="oc-settings-row oc-settings-row--stack">
              <div className="row" style={{ width: "100%", alignItems: "flex-end", gap: 10 }}>
                <label className="stack" style={{ flex: 1, minWidth: 160, gap: 4 }}>
                  <span className="oc-settings-row__desc">Reference cần rotate</span>
                  <input
                    aria-label="Rotate reference"
                    value={rotateTarget}
                    onChange={(event) => setRotateTarget(event.target.value)}
                  />
                </label>
                <label className="stack" style={{ flex: 1, minWidth: 160, gap: 4 }}>
                  <span className="oc-settings-row__desc">Giá trị mới (không hiển thị lại)</span>
                  <input
                    aria-label="Giá trị mới"
                    type="password"
                    value={rotateValue}
                    onChange={(event) => setRotateValue(event.target.value)}
                  />
                </label>
                <button
                  type="button"
                  className="oc-connect-btn"
                  disabled={
                    rotateMutation.isPending || rotateTarget.trim() === "" || rotateValue === ""
                  }
                  onClick={() => rotateMutation.mutate()}
                >
                  Rotate
                </button>
              </div>
            </div>
          </div>
          {message ? (
            <p role="status" className="muted" style={{ margin: "6px 2px 0", fontSize: "12.5px" }}>
              {message}
            </p>
          ) : null}
        </section>
      ) : referencesQuery.isError ? null : (
        <p className="oc-settings-row__desc">Vai trò hiện tại chỉ đọc cấu hình credential.</p>
      )}
    </div>
  );
}

interface HealthCheckItem {
  name: string;
  ok: boolean;
  detail: string;
}

interface HealthPayload {
  status: string;
  ready?: boolean;
  checks?: HealthCheckItem[] | Record<string, string>;
}

function normalizeHealthChecks(checks: HealthPayload["checks"]): HealthCheckItem[] {
  if (!checks) {
    return [];
  }
  if (Array.isArray(checks)) {
    return checks.map((item) => ({
      name: String(item.name),
      ok: Boolean(item.ok),
      detail: String(item.detail ?? ""),
    }));
  }
  return Object.entries(checks).map(([name, detail]) => ({
    name,
    ok: true,
    detail: String(detail),
  }));
}

function WorkersSection() {
  const [health, setHealth] = useState<HealthPayload | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    let cancelled = false;
    setLoading(true);
    fetch("/health/ready")
      .then((response) =>
        response.ok ? response.json() : fetch("/health/live").then((r) => r.json()),
      )
      .then((body: HealthPayload) => {
        if (!cancelled) {
          setHealth(body);
          setError(null);
          setLoading(false);
        }
      })
      .catch(() => {
        if (!cancelled) {
          setError("Không thể kết nối tới máy chủ API.");
          setLoading(false);
        }
      });
    return () => {
      cancelled = true;
    };
  }, []);

  const checkItems = normalizeHealthChecks(health?.checks);

  return (
    <section className="oc-settings-section" data-testid="settings-workers">
      <h3 className="oc-settings-section__title">Trạng thái dịch vụ</h3>
      <div className="oc-settings-group">
        <div className="oc-settings-row">
          <div className="oc-settings-row__meta">
            <span className="oc-settings-row__label">API Server & Readiness</span>
            <span className="oc-settings-row__desc">
              Trạng thái máy chủ điều phối, PostgreSQL và worker nền.
            </span>
          </div>
          <div>
            {loading ? <span className="oc-settings-row__desc">Đang kiểm tra…</span> : null}
            {!loading && error ? <span className="text-danger">{error}</span> : null}
            {!loading && health ? (
              <span className="oc-subtle-tag oc-subtle-tag--ok">API: {health.status}</span>
            ) : null}
          </div>
        </div>
        {checkItems.map((item) => (
          <div className="oc-settings-row" key={item.name}>
            <div className="oc-settings-row__meta">
              <span className="oc-settings-row__label">{item.name}</span>
              {item.detail ? <span className="oc-settings-row__desc">{item.detail}</span> : null}
            </div>
            <span className={`oc-subtle-tag ${item.ok ? "oc-subtle-tag--ok" : ""}`}>
              {item.ok ? "ok" : "lỗi"}
            </span>
          </div>
        ))}
      </div>
    </section>
  );
}

function RetentionSection({ workspaceId, canManage }: { workspaceId: string; canManage: boolean }) {
  const sweepLock = useSubmissionLock();
  const api = useApi();
  const queryClient = useQueryClient();
  const statusQuery = useQuery({
    queryKey: ["retention-status", workspaceId],
    queryFn: () => api.getRetentionStatus(workspaceId),
    enabled: canManage,
  });
  const sweepMutation = useMutation({
    mutationFn: () => api.sweepRetention(workspaceId),
    onSettled: () => sweepLock.release(),
    onSuccess: () => {
      void queryClient.invalidateQueries({ queryKey: ["retention-status", workspaceId] });
    },
  });

  if (!canManage)
    return (
      <p className="oc-settings-row__desc" data-testid="retention-permission-note">
        Vai trò hiện tại không có quyền xem hoặc chạy dọn dẹp chính sách lưu giữ; liên hệ chủ sở hữu
        workspace.
      </p>
    );

  const data = statusQuery.data;
  return (
    <section className="oc-settings-section" data-testid="settings-retention">
      <h3 className="oc-settings-section__title">Lưu giữ dữ liệu & dọn dẹp</h3>
      <div className="oc-settings-group">
        {statusQuery.isLoading ? (
          <div className="oc-settings-row">
            <span className="oc-settings-row__desc">Đang tải chính sách lưu giữ…</span>
          </div>
        ) : statusQuery.isError ? (
          <div className="oc-settings-row">
            <span className="text-danger">Không tải được trạng thái lưu giữ.</span>
          </div>
        ) : data ? (
          <>
            {Object.entries(data.ttls_days).map(([cls, days]) => (
              <div className="oc-settings-row" key={cls}>
                <div className="oc-settings-row__meta">
                  <span className="oc-settings-row__label">Lớp {cls}</span>
                  <span className="oc-settings-row__desc">
                    Thời hạn lưu giữ: {days} ngày
                    <br />
                    Hiện có {data.counts_by_class[cls] ?? 0} tệp
                  </span>
                </div>
              </div>
            ))}
            <div className="oc-settings-row">
              <div className="oc-settings-row__meta">
                <span className="oc-settings-row__label">Tệp mồ côi (orphans)</span>
                <span className="oc-settings-row__desc">
                  Phát hiện {data.orphan_count} tệp chưa liên kết trong kho lưu trữ.
                </span>
              </div>
              <button
                type="button"
                data-variant="primary"
                disabled={sweepMutation.isPending}
                onClick={() => {
                  if (sweepLock.acquire()) sweepMutation.mutate();
                }}
              >
                {sweepMutation.isPending ? "Đang dọn dẹp…" : "Quét & dọn dẹp hết hạn"}
              </button>
            </div>
            {sweepMutation.data ? (
              <div className="oc-settings-row">
                <span className="oc-settings-row__desc" role="status">
                  Đã hết hạn: {sweepMutation.data.expired}
                  <br />
                  Đã xoá tệp: {sweepMutation.data.swept} <br />
                  Tệp không còn liên kết: {sweepMutation.data.orphan_count}
                </span>
              </div>
            ) : null}
          </>
        ) : null}
      </div>
    </section>
  );
}
