import * as DropdownMenu from "@radix-ui/react-dropdown-menu";
import { useQuery } from "@tanstack/react-query";
import { Link, useNavigate } from "@tanstack/react-router";

import { useApi } from "../../api/context";
import type { Workspace } from "../../api/types";
import {
  CheckSquareIcon,
  FileTextIcon,
  FlaskIcon,
  GitCompareIcon,
  LayersIcon,
  LayoutGridIcon,
  MessageSquareIcon,
  PlayIcon,
  PlugIcon,
  PlusIcon,
  SettingsIcon,
} from "../../components/Icons";
import { roleLabel } from "../permissions";
import { useSession } from "../session-context";

const QA_NAV_ITEMS = [
  { to: "/w/$workspaceId/overview", label: "Tổng quan", Icon: LayoutGridIcon, exact: true },
  { to: "/w/$workspaceId/requirements", label: "Yêu cầu", Icon: FileTextIcon, exact: false },
  { to: "/w/$workspaceId/cases", label: "Ca kiểm thử", Icon: CheckSquareIcon, exact: false },
  { to: "/w/$workspaceId/suites", label: "Bộ ca", Icon: LayersIcon, exact: false },
  { to: "/w/$workspaceId/runs", label: "Lượt chạy", Icon: PlayIcon, exact: false },
  { to: "/w/$workspaceId/compare", label: "So sánh", Icon: GitCompareIcon, exact: false },
  { to: "/w/$workspaceId/experiments", label: "Thực nghiệm", Icon: FlaskIcon, exact: false },
] as const;

function UserMenu({ role, collapsed }: { role: string | undefined; collapsed: boolean }) {
  const { user, logout } = useSession();
  return (
    <DropdownMenu.Root>
      <DropdownMenu.Trigger asChild>
        <button
          type="button"
          className="v2-sidebar__link v2-sidebar__user"
          aria-label="Menu người dùng"
          style={{ width: "100%", justifyContent: collapsed ? "center" : "flex-start" }}
        >
          <span className="v2-sidebar__avatar" aria-hidden="true">
            {user.username.slice(0, 2).toUpperCase()}
          </span>
          <span className="v2-sidebar__label">
            <span className="v2-sidebar__username">{user.username}</span>
            <span className="v2-sidebar__role"> · {roleLabel(role as never)}</span>
          </span>
        </button>
      </DropdownMenu.Trigger>
      <DropdownMenu.Portal>
        <DropdownMenu.Content className="v2-dropdown" sideOffset={6} align="start">
          <DropdownMenu.Item className="muted" disabled>
            Vai trò: {roleLabel(role as never)}
          </DropdownMenu.Item>
          <DropdownMenu.Item asChild>
            <button type="button" onClick={() => void logout()}>
              Đăng xuất
            </button>
          </DropdownMenu.Item>
        </DropdownMenu.Content>
      </DropdownMenu.Portal>
    </DropdownMenu.Root>
  );
}

export function Sidebar({
  workspaceId,
  workspaces,
  role,
  collapsed,
  onNavigateItem,
}: {
  workspaceId: string | undefined;
  workspaces: Workspace[];
  role: string | undefined;
  collapsed: boolean;
  onNavigateItem?: () => void;
}) {
  const api = useApi();
  const navigate = useNavigate();

  const sessionsQuery = useQuery({
    queryKey: ["chat-sessions", workspaceId],
    queryFn: () => api.listChatSessions(workspaceId!),
    enabled: Boolean(workspaceId),
  });
  const chatSessions = sessionsQuery.data ?? [];

  return (
    <aside
      className="v2-sidebar"
      data-collapsed={collapsed ? "true" : "false"}
      data-testid="v2-sidebar"
      aria-label="Thanh điều hướng bên trái"
    >
      {workspaces.length > 0 ? (
        <div className="v2-sidebar__workspace">
          <label className="v2-sidebar__ws-wrap">
            <span className="sr-only">Workspace</span>
            <select
              aria-label="Chọn workspace"
              className="v2-sidebar__ws-select"
              value={workspaceId ?? ""}
              onChange={(event) => {
                const next = event.target.value;
                if (next) {
                  void navigate({ to: "/w/$workspaceId", params: { workspaceId: next } });
                  onNavigateItem?.();
                }
              }}
            >
              {workspaceId ? null : <option value="">—</option>}
              {workspaces.map((workspace) => (
                <option key={workspace.id} value={workspace.id}>
                  {workspace.name}
                </option>
              ))}
            </select>
          </label>
        </div>
      ) : null}

      {workspaceId ? (
        <>
          <div className="v2-sidebar__section">
            <button
              type="button"
              data-variant="primary"
              className="v2-sidebar__new-chat"
              data-testid="sidebar-new-chat"
              onClick={() => {
                void navigate({ to: "/w/$workspaceId", params: { workspaceId } });
                onNavigateItem?.();
              }}
            >
              <PlusIcon size={14} />
              <span className="v2-sidebar__label">Phiên mới</span>
            </button>
          </div>

          <div
            className="v2-sidebar__section v2-sidebar__sessions"
            data-testid="sidebar-chat-sessions"
          >
            <span className="v2-sidebar__heading">Phiên gần đây</span>
            {chatSessions.length === 0 ? (
              <span className="v2-sidebar__session-empty">Chưa có phiên nào</span>
            ) : (
              <div className="stack" style={{ gap: 1 }}>
                {chatSessions.slice(0, 12).map((session) => (
                  <Link
                    key={session.session_id}
                    to="/w/$workspaceId/chat/$sessionId"
                    params={{ workspaceId, sessionId: session.session_id }}
                    activeProps={{ "data-status": "active" }}
                    className="v2-sidebar__link v2-sidebar__session-item"
                    onClick={onNavigateItem}
                    title={session.title}
                  >
                    <span
                      className="v2-sidebar__mode-dot"
                      data-mode={session.mode}
                      aria-hidden="true"
                    />
                    <span className="v2-sidebar__label">{session.title}</span>
                  </Link>
                ))}
              </div>
            )}
          </div>

          <nav className="v2-sidebar__nav" aria-label="Điều hướng chính">
            <span className="v2-sidebar__heading">Không gian QA</span>
            <Link
              to="/w/$workspaceId"
              params={{ workspaceId }}
              activeOptions={{ exact: true }}
              activeProps={{ "data-status": "active" }}
              className="v2-sidebar__link"
              onClick={onNavigateItem}
            >
              <span className="v2-sidebar__icon" aria-hidden="true">
                <MessageSquareIcon size={15} />
              </span>
              <span className="v2-sidebar__label">Chat</span>
            </Link>
            {QA_NAV_ITEMS.map(({ to, label, Icon, exact }) => (
              <Link
                key={to}
                to={to}
                params={{ workspaceId }}
                activeOptions={{ exact }}
                activeProps={{ "data-status": "active" }}
                className="v2-sidebar__link"
                onClick={onNavigateItem}
              >
                <span className="v2-sidebar__icon" aria-hidden="true">
                  <Icon size={15} />
                </span>
                <span className="v2-sidebar__label">{label}</span>
              </Link>
            ))}
          </nav>

          <div className="v2-sidebar__footer">
            <Link
              to="/w/$workspaceId/settings/$section"
              params={{ workspaceId, section: "providers" }}
              activeOptions={{ exact: true }}
              activeProps={{ "data-status": "active" }}
              className="v2-sidebar__link"
              data-testid="sidebar-providers-link"
              onClick={onNavigateItem}
            >
              <span className="v2-sidebar__icon" aria-hidden="true">
                <PlugIcon size={15} />
              </span>
              <span className="v2-sidebar__label">Providers</span>
            </Link>
            <Link
              to="/w/$workspaceId/settings/$section"
              params={{ workspaceId, section: "references" }}
              activeOptions={{ exact: false }}
              activeProps={{ "data-status": "active" }}
              className="v2-sidebar__link"
              onClick={onNavigateItem}
            >
              <span className="v2-sidebar__icon" aria-hidden="true">
                <SettingsIcon size={15} />
              </span>
              <span className="v2-sidebar__label">Cài đặt</span>
            </Link>
            <UserMenu role={role} collapsed={collapsed} />
          </div>
        </>
      ) : (
        <div className="v2-sidebar__footer">
          <UserMenu role={role} collapsed={collapsed} />
        </div>
      )}
    </aside>
  );
}
