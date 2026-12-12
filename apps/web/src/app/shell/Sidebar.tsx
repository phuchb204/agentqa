import * as DropdownMenu from "@radix-ui/react-dropdown-menu";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Link, useNavigate, useRouterState } from "@tanstack/react-router";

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
  TrashIcon,
} from "../../components/Icons";
import { SelectMenu } from "../../components/SelectMenu";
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

export function UserMenu({ role, collapsed }: { role: string | undefined; collapsed: boolean }) {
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
          <span className="v2-sidebar__label v2-sidebar__user-text">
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
  onStartResize,
  onResetWidth,
}: {
  workspaceId: string | undefined;
  workspaces: Workspace[];
  role: string | undefined;
  collapsed: boolean;
  onNavigateItem?: () => void;
  onStartResize?: (clientX: number) => void;
  onResetWidth?: () => void;
}) {
  const api = useApi();
  const { user } = useSession();
  const navigate = useNavigate();
  const queryClient = useQueryClient();
  const pathname = useRouterState({ select: (state) => state.location.pathname });

  const sessionsQuery = useQuery({
    queryKey: ["chat-sessions", workspaceId],
    queryFn: () => api.listChatSessions(workspaceId!),
    enabled: Boolean(workspaceId),
  });

  const deleteSessionMutation = useMutation({
    mutationFn: (sessionId: string) => api.deleteChatSession(workspaceId!, sessionId),
    onSuccess: async (_data, deletedId) => {
      await queryClient.invalidateQueries({ queryKey: ["chat-sessions", workspaceId] });
      if (workspaceId && pathname.includes(`/chat/${deletedId}`)) {
        void navigate({ to: "/w/$workspaceId", params: { workspaceId } });
      }
    },
  });

  const chatSessions = sessionsQuery.data ?? [];
  const isProvidersRoute = pathname.endsWith("/settings/providers");
  const isOtherSettingsRoute = pathname.includes("/settings") && !isProvidersRoute;

  return (
    <aside
      className="v2-sidebar"
      data-collapsed={collapsed ? "true" : "false"}
      data-testid="v2-sidebar"
      aria-label="Thanh điều hướng bên trái"
    >
      {workspaces.length > 0 ? (
        <div className="v2-sidebar__workspace">
          <SelectMenu
            ariaLabel="Chọn workspace"
            variant="sidebar"
            value={workspaceId ?? ""}
            placeholder="Chọn workspace"
            options={workspaces.map((workspace) => ({
              value: workspace.id,
              label: workspace.name,
            }))}
            onChange={(next) => {
              if (next) {
                void navigate({ to: "/w/$workspaceId", params: { workspaceId: next } });
                onNavigateItem?.();
              }
            }}
          />
        </div>
      ) : null}

      {workspaceId ? (
        <>
          <div className="v2-sidebar__section">
            <button
              type="button"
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
                  <div key={session.session_id} className="v2-sidebar__session-row">
                    <Link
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
                      <span className="v2-sidebar__label v2-sidebar__session-title">
                        {session.title}
                      </span>
                    </Link>
                    <button
                      type="button"
                      data-variant="ghost"
                      className="v2-sidebar__session-delete"
                      aria-label={`Xóa phiên ${session.title}`}
                      title="Xóa phiên"
                      disabled={
                        deleteSessionMutation.isPending &&
                        deleteSessionMutation.variables === session.session_id
                      }
                      onClick={(event) => {
                        event.preventDefault();
                        event.stopPropagation();
                        deleteSessionMutation.mutate(session.session_id);
                      }}
                    >
                      <TrashIcon size={12} />
                    </button>
                  </div>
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
              className="v2-sidebar__link"
              data-status={isProvidersRoute ? "active" : undefined}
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
              params={{ workspaceId, section: "general" }}
              className="v2-sidebar__link"
              data-status={isOtherSettingsRoute ? "active" : undefined}
              onClick={onNavigateItem}
            >
              <span className="v2-sidebar__icon" aria-hidden="true">
                <SettingsIcon size={15} />
              </span>
              <span className="v2-sidebar__label">Cài đặt</span>
            </Link>
            {!user.local_mode ? <UserMenu role={role} collapsed={collapsed} /> : null}
          </div>
        </>
      ) : !user.local_mode ? (
        <div className="v2-sidebar__footer">
          <UserMenu role={role} collapsed={collapsed} />
        </div>
      ) : null}

      {!collapsed && onStartResize ? (
        <div
          role="separator"
          aria-orientation="vertical"
          aria-label="Thay đổi độ rộng thanh điều hướng"
          className="v2-resize-handle v2-resize-handle--right"
          data-testid="sidebar-resize-handle"
          onPointerDown={(event) => {
            event.preventDefault();
            onStartResize(event.clientX);
          }}
          onDoubleClick={() => onResetWidth?.()}
        />
      ) : null}
    </aside>
  );
}
