import * as DropdownMenu from "@radix-ui/react-dropdown-menu";
import { useMutation, useQueries, useQueryClient } from "@tanstack/react-query";
import { Link, useNavigate, useRouterState } from "@tanstack/react-router";
import { useEffect, useState, type FormEvent } from "react";

import { useApi } from "../../api/context";
import type { ChatSessionSpec, Workspace } from "../../api/types";
import {
  CheckSquareIcon,
  ChevronDownIcon,
  ChevronRightIcon,
  FileTextIcon,
  FlaskIcon,
  FolderIcon,
  FolderPlusIcon,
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
import { Modal } from "../../components/Modal";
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

function slugifyProjectName(name: string): string {
  const normalized = name
    .normalize("NFD")
    .replace(/[\u0300-\u036f]/g, "")
    .replace(/đ/g, "d")
    .replace(/Đ/g, "d")
    .toLowerCase()
    .replace(/[^a-z0-9]+/g, "-")
    .replace(/^-+|-+$/g, "")
    .slice(0, 36);
  const suffix = Math.random().toString(36).slice(2, 6);
  return normalized ? `${normalized}-${suffix}` : `du-an-${suffix}`;
}

function formatCompactAge(iso?: string | null): string {
  if (!iso) {
    return "";
  }
  const timestamp = Date.parse(iso);
  if (!Number.isFinite(timestamp)) {
    return "";
  }
  const diffSec = Math.max(0, Math.floor((Date.now() - timestamp) / 1000));
  if (diffSec < 60) {
    return "now";
  }
  const diffMin = Math.floor(diffSec / 60);
  if (diffMin < 60) {
    return `${diffMin}m`;
  }
  const diffHour = Math.floor(diffMin / 60);
  if (diffHour < 24) {
    return `${diffHour}h`;
  }
  const diffDay = Math.floor(diffHour / 24);
  if (diffDay < 30) {
    return `${diffDay}d`;
  }
  const diffMonth = Math.floor(diffDay / 30);
  return `${diffMonth}mo`;
}

function readBoolPref(key: string, fallback: boolean): boolean {
  if (typeof window === "undefined") {
    return fallback;
  }
  try {
    const raw = window.localStorage.getItem(key);
    if (raw === "true") {
      return true;
    }
    if (raw === "false") {
      return false;
    }
  } catch {
    return fallback;
  }
  return fallback;
}

function writeBoolPref(key: string, value: boolean): void {
  try {
    window.localStorage.setItem(key, value ? "true" : "false");
  } catch {
    return;
  }
}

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

  const [projectsExpanded, setProjectsExpanded] = useState(() =>
    readBoolPref("agentqa.sidebar.projectsExpanded", true),
  );
  const [qaSpaceExpanded, setQaSpaceExpanded] = useState(() =>
    readBoolPref("agentqa.sidebar.qaSpaceExpanded", true),
  );
  const [expandedProjects, setExpandedProjects] = useState<Record<string, boolean>>(() =>
    workspaceId ? { [workspaceId]: true } : {},
  );
  const [addingProject, setAddingProject] = useState(false);
  const [newProjectName, setNewProjectName] = useState("");
  const [newProjectFolder, setNewProjectFolder] = useState("");
  const [pickingFolder, setPickingFolder] = useState(false);
  const [projectError, setProjectError] = useState<string | null>(null);
  const [deletingProject, setDeletingProject] = useState<Workspace | null>(null);
  const [deleteProjectError, setDeleteProjectError] = useState<string | null>(null);

  useEffect(() => {
    if (workspaceId) {
      setExpandedProjects((prev) =>
        workspaceId in prev ? prev : { ...prev, [workspaceId]: true },
      );
    }
  }, [workspaceId]);

  const projectSessionQueries = useQueries({
    queries: workspaces.map((ws) => ({
      queryKey: ["chat-sessions", ws.id],
      queryFn: () => api.listChatSessions(ws.id),
      enabled: projectsExpanded && (expandedProjects[ws.id] ?? ws.id === workspaceId),
    })),
  });

  const sessionsByProject = new Map<string, ChatSessionSpec[]>();
  workspaces.forEach((ws, idx) => {
    sessionsByProject.set(ws.id, projectSessionQueries[idx]?.data ?? []);
  });

  const createProjectMutation = useMutation({
    mutationFn: async ({ name, folderPath }: { name: string; folderPath: string }) => {
      if (!api.createWorkspace) {
        throw new Error("Không hỗ trợ tạo dự án");
      }
      const trimmed = name.trim();
      const slug = slugifyProjectName(trimmed);
      return api.createWorkspace(slug, trimmed, folderPath.trim() || null);
    },
    onSuccess: async (created) => {
      setNewProjectName("");
      setNewProjectFolder("");
      setAddingProject(false);
      setProjectError(null);
      setProjectsExpanded(true);
      writeBoolPref("agentqa.sidebar.projectsExpanded", true);
      setExpandedProjects((prev) => ({ ...prev, [created.id]: true }));
      await queryClient.invalidateQueries({ queryKey: ["workspaces"] });
      void navigate({ to: "/w/$workspaceId", params: { workspaceId: created.id } });
      onNavigateItem?.();
    },
    onError: (error) => {
      setProjectError(error instanceof Error ? error.message : "Không thể tạo dự án mới");
    },
  });

  const deleteProjectMutation = useMutation({
    mutationFn: async (targetWorkspaceId: string) => {
      if (!api.deleteWorkspace) {
        throw new Error("Không hỗ trợ xóa dự án");
      }
      return api.deleteWorkspace(targetWorkspaceId);
    },
    onSuccess: async (_data, deletedId) => {
      setDeletingProject(null);
      setDeleteProjectError(null);
      await queryClient.invalidateQueries({ queryKey: ["workspaces"] });
      if (deletedId === workspaceId) {
        const remaining = workspaces.find((item) => item.id !== deletedId);
        if (remaining) {
          void navigate({ to: "/w/$workspaceId", params: { workspaceId: remaining.id } });
          onNavigateItem?.();
        }
      }
    },
    onError: (error) => {
      setDeleteProjectError(error instanceof Error ? error.message : "Không thể xóa dự án");
    },
  });

  const deleteSessionMutation = useMutation({
    mutationFn: ({
      targetWorkspaceId,
      sessionId,
    }: {
      targetWorkspaceId: string;
      sessionId: string;
    }) => api.deleteChatSession(targetWorkspaceId, sessionId),
    onSuccess: async (_data, vars) => {
      await queryClient.invalidateQueries({ queryKey: ["chat-sessions", vars.targetWorkspaceId] });
      if (pathname.includes(`/chat/${vars.sessionId}`)) {
        void navigate({ to: "/w/$workspaceId", params: { workspaceId: vars.targetWorkspaceId } });
      }
    },
  });

  function toggleProjectsSection() {
    setProjectsExpanded((prev) => {
      const next = !prev;
      writeBoolPref("agentqa.sidebar.projectsExpanded", next);
      return next;
    });
  }

  function toggleQaSpaceSection() {
    setQaSpaceExpanded((prev) => {
      const next = !prev;
      writeBoolPref("agentqa.sidebar.qaSpaceExpanded", next);
      return next;
    });
  }

  function toggleProjectItem(targetWorkspaceId: string) {
    setExpandedProjects((prev) => {
      const current = prev[targetWorkspaceId] ?? targetWorkspaceId === workspaceId;
      return { ...prev, [targetWorkspaceId]: !current };
    });
  }

  async function handlePickFolder() {
    if (pickingFolder) {
      return;
    }
    setPickingFolder(true);
    setProjectError(null);
    try {
      if (!api.pickWorkspaceFolder) {
        throw new Error("Máy chủ chưa hỗ trợ chọn thư mục");
      }
      const picked = await api.pickWorkspaceFolder();
      if (picked.path) {
        setNewProjectFolder(picked.path);
        if (!newProjectName.trim() && picked.name) {
          setNewProjectName(picked.name);
        }
      }
    } catch (error) {
      setProjectError(
        error instanceof Error ? error.message : "Không mở được hộp thoại chọn thư mục",
      );
    } finally {
      setPickingFolder(false);
    }
  }

  function handleCreateProjectSubmit(event: FormEvent) {
    event.preventDefault();
    const trimmed = newProjectName.trim();
    if (!trimmed || createProjectMutation.isPending) {
      return;
    }
    setProjectError(null);
    createProjectMutation.mutate({ name: trimmed, folderPath: newProjectFolder });
  }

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
                setExpandedProjects((prev) => ({ ...prev, [next]: true }));
                void navigate({ to: "/w/$workspaceId", params: { workspaceId: next } });
                onNavigateItem?.();
              }
            }}
          />
        </div>
      ) : null}

      {workspaceId ? (
        <>
          <div
            className="v2-sidebar__section v2-sidebar__projects"
            data-testid="sidebar-chat-sessions"
          >
            <div className="v2-sidebar__section-header">
              <button
                type="button"
                className="v2-sidebar__heading-btn"
                aria-expanded={projectsExpanded}
                data-testid="sidebar-projects-toggle"
                onClick={toggleProjectsSection}
              >
                <span className="v2-sidebar__chevron" aria-hidden="true">
                  {projectsExpanded ? (
                    <ChevronDownIcon size={12} />
                  ) : (
                    <ChevronRightIcon size={12} />
                  )}
                </span>
                <span className="v2-sidebar__heading-text">Dự án</span>
              </button>
              <button
                type="button"
                data-variant="ghost"
                className="v2-sidebar__heading-action"
                aria-label="Thêm dự án"
                title="Thêm dự án"
                data-testid="sidebar-add-project"
                onClick={() => {
                  setProjectsExpanded(true);
                  writeBoolPref("agentqa.sidebar.projectsExpanded", true);
                  setAddingProject(true);
                  setProjectError(null);
                }}
              >
                <FolderPlusIcon size={14} />
              </button>
            </div>

            {projectsExpanded ? (
              <div className="v2-sidebar__project-list">
                {workspaces.map((project) => {
                  const isOpen = expandedProjects[project.id] ?? project.id === workspaceId;
                  const projectSessions = sessionsByProject.get(project.id) ?? [];
                  const isCurrentProject = project.id === workspaceId;
                  return (
                    <div
                      key={project.id}
                      className="v2-sidebar__project-group"
                      data-testid={`sidebar-project-${project.id}`}
                    >
                      <div
                        className="v2-sidebar__project-row"
                        data-active={isCurrentProject ? "true" : "false"}
                      >
                        <button
                          type="button"
                          className="v2-sidebar__project-toggle"
                          aria-expanded={isOpen}
                          title={project.name}
                          onClick={() => toggleProjectItem(project.id)}
                        >
                          <span className="v2-sidebar__project-icon" aria-hidden="true">
                            <FolderIcon size={14} />
                          </span>
                          <span className="v2-sidebar__label v2-sidebar__project-name">
                            {project.name}
                          </span>
                        </button>
                        <div className="v2-sidebar__project-actions">
                          {workspaces.length > 1 ? (
                            <button
                              type="button"
                              data-variant="ghost"
                              className="v2-sidebar__project-action"
                              aria-label={`Xóa dự án ${project.name}`}
                              title={`Xóa dự án ${project.name}`}
                              data-testid={`sidebar-delete-project-${project.id}`}
                              onClick={(event) => {
                                event.stopPropagation();
                                setDeleteProjectError(null);
                                setDeletingProject(project);
                              }}
                            >
                              <TrashIcon size={12} />
                            </button>
                          ) : null}
                          <button
                            type="button"
                            data-variant="ghost"
                            className="v2-sidebar__project-action"
                            aria-label={`Tạo phiên mới trong ${project.name}`}
                            title={`Phiên mới trong ${project.name}`}
                            data-testid={isCurrentProject ? "sidebar-new-chat" : undefined}
                            onClick={(event) => {
                              event.stopPropagation();
                              setExpandedProjects((prev) => ({ ...prev, [project.id]: true }));
                              void navigate({
                                to: "/w/$workspaceId",
                                params: { workspaceId: project.id },
                              });
                              onNavigateItem?.();
                            }}
                          >
                            <PlusIcon size={13} />
                          </button>
                        </div>
                      </div>

                      {isOpen ? (
                        <div className="v2-sidebar__project-sessions">
                          {projectSessions.length === 0 ? (
                            <span className="v2-sidebar__session-empty">Chưa có phiên nào</span>
                          ) : (
                            projectSessions.slice(0, 15).map((session) => {
                              const age = formatCompactAge(
                                session.updated_at ?? session.created_at,
                              );
                              const isDeleting =
                                deleteSessionMutation.isPending &&
                                deleteSessionMutation.variables?.sessionId === session.session_id;
                              return (
                                <div key={session.session_id} className="v2-sidebar__session-row">
                                  <Link
                                    to="/w/$workspaceId/chat/$sessionId"
                                    params={{
                                      workspaceId: project.id,
                                      sessionId: session.session_id,
                                    }}
                                    activeProps={{ "data-status": "active" }}
                                    className="v2-sidebar__link v2-sidebar__session-item"
                                    onClick={onNavigateItem}
                                    title={session.title}
                                  >
                                    <span className="v2-sidebar__label v2-sidebar__session-title">
                                      {session.title}
                                    </span>
                                    {age ? (
                                      <span className="v2-sidebar__session-age">{age}</span>
                                    ) : null}
                                  </Link>
                                  <button
                                    type="button"
                                    data-variant="ghost"
                                    className="v2-sidebar__session-delete"
                                    aria-label={`Xóa phiên ${session.title}`}
                                    title="Xóa phiên"
                                    disabled={isDeleting}
                                    onClick={(event) => {
                                      event.preventDefault();
                                      event.stopPropagation();
                                      deleteSessionMutation.mutate({
                                        targetWorkspaceId: project.id,
                                        sessionId: session.session_id,
                                      });
                                    }}
                                  >
                                    <TrashIcon size={12} />
                                  </button>
                                </div>
                              );
                            })
                          )}
                        </div>
                      ) : null}
                    </div>
                  );
                })}
              </div>
            ) : null}
          </div>

          <nav className="v2-sidebar__nav" aria-label="Điều hướng chính">
            <div className="v2-sidebar__section-header">
              <button
                type="button"
                className="v2-sidebar__heading-btn"
                aria-expanded={qaSpaceExpanded}
                data-testid="sidebar-qa-toggle"
                onClick={toggleQaSpaceSection}
              >
                <span className="v2-sidebar__chevron" aria-hidden="true">
                  {qaSpaceExpanded ? <ChevronDownIcon size={12} /> : <ChevronRightIcon size={12} />}
                </span>
                <span className="v2-sidebar__heading-text">Không gian QA</span>
              </button>
            </div>
            {qaSpaceExpanded ? (
              <>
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
              </>
            ) : null}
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

      <Modal
        open={addingProject}
        onOpenChange={(open) => {
          setAddingProject(open);
          if (!open) {
            setNewProjectName("");
            setNewProjectFolder("");
            setProjectError(null);
          }
        }}
        title="Tạo dự án"
        showFooterClose={false}
        description="Chọn thư mục dự án trên máy tính, tên dự án sẽ tự điền theo thư mục."
      >
        <form
          className="stack"
          style={{ gap: 12 }}
          onSubmit={handleCreateProjectSubmit}
          data-testid="sidebar-add-project-form"
        >
          <div className="stack" style={{ gap: 6 }}>
            <span className="oc-inline-create__label">Chọn thư mục</span>
            <button
              type="button"
              className="oc-folder-pick-btn"
              data-testid="pick-project-folder"
              disabled={pickingFolder || createProjectMutation.isPending}
              onClick={() => void handlePickFolder()}
            >
              <PlusIcon size={14} />
              <span>{pickingFolder ? "Đang mở hộp thoại chọn thư mục…" : "Chọn thư mục"}</span>
            </button>
            {newProjectFolder ? (
              <div className="oc-folder-chip" data-testid="selected-project-folder">
                <FolderIcon size={13} />
                <span className="mono oc-folder-chip__path" title={newProjectFolder}>
                  {newProjectFolder}
                </span>
                <button
                  type="button"
                  data-variant="ghost"
                  className="oc-folder-chip__clear"
                  aria-label="Bỏ chọn thư mục"
                  onClick={() => setNewProjectFolder("")}
                >
                  ×
                </button>
              </div>
            ) : null}
          </div>

          <label className="stack" style={{ gap: 5 }}>
            <span className="oc-inline-create__label">Tên dự án</span>
            <input
              type="text"
              placeholder="Ví dụ: MISA V2"
              aria-label="Tên dự án mới"
              value={newProjectName}
              autoFocus
              disabled={createProjectMutation.isPending}
              onChange={(event) => setNewProjectName(event.target.value)}
            />
          </label>

          {projectError ? (
            <p className="text-danger" role="alert" style={{ margin: 0, fontSize: 12.5 }}>
              {projectError}
            </p>
          ) : null}

          <div className="row" style={{ justifyContent: "flex-end", gap: 8, marginTop: 4 }}>
            <button
              type="button"
              data-variant="ghost"
              onClick={() => {
                setAddingProject(false);
                setNewProjectName("");
                setNewProjectFolder("");
                setProjectError(null);
              }}
            >
              Hủy
            </button>
            <button
              type="submit"
              data-variant="primary"
              disabled={!newProjectName.trim() || createProjectMutation.isPending}
            >
              {createProjectMutation.isPending ? "Đang tạo…" : "Tạo dự án"}
            </button>
          </div>
        </form>
      </Modal>

      <Modal
        open={Boolean(deletingProject)}
        onOpenChange={(open) => {
          if (!open) {
            setDeletingProject(null);
            setDeleteProjectError(null);
          }
        }}
        title="Xóa dự án"
        showFooterClose={false}
        description={
          deletingProject
            ? `Dự án "${deletingProject.name}" sẽ bị ẩn khỏi danh sách dự án của bạn.`
            : undefined
        }
      >
        <div className="stack" style={{ gap: 12 }}>
          {deleteProjectError ? (
            <p className="text-danger" role="alert" style={{ margin: 0, fontSize: 12.5 }}>
              {deleteProjectError}
            </p>
          ) : null}
          <div className="row" style={{ justifyContent: "flex-end", gap: 8 }}>
            <button
              type="button"
              data-variant="ghost"
              onClick={() => {
                setDeletingProject(null);
                setDeleteProjectError(null);
              }}
            >
              Hủy
            </button>
            <button
              type="button"
              data-variant="danger"
              disabled={deleteProjectMutation.isPending}
              data-testid="confirm-delete-project"
              onClick={() => {
                if (deletingProject) {
                  deleteProjectMutation.mutate(deletingProject.id);
                }
              }}
            >
              {deleteProjectMutation.isPending ? "Đang xóa…" : "Xóa dự án"}
            </button>
          </div>
        </div>
      </Modal>
    </aside>
  );
}
