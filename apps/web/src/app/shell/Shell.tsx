import { useEffect, useMemo, useRef, useState, type CSSProperties } from "react";
import { useQuery } from "@tanstack/react-query";
import { Outlet, useNavigate, useParams, useRouterState } from "@tanstack/react-router";

import { useApi } from "../../api/context";
import { EmptyView, ErrorView, LoadingView } from "../../components/States";
import { useTheme } from "../theme";
import { useWorkspaceRole } from "../use-role";
import { CommandPalette, type CommandItem } from "./CommandPalette";
import { InspectorProvider } from "./inspector-context";
import { InspectorPanel } from "./InspectorPanel";
import { Sidebar } from "./Sidebar";
import { Titlebar } from "./Titlebar";

const DEFAULT_SIDEBAR_WIDTH = 244;
const MIN_SIDEBAR_WIDTH = 180;
const MAX_SIDEBAR_WIDTH = 420;

const DEFAULT_INSPECTOR_WIDTH = 400;
const MIN_INSPECTOR_WIDTH = 300;
const MAX_INSPECTOR_WIDTH = 760;

function readStoredWidth(key: string, fallback: number, min: number, max: number): number {
  if (typeof window === "undefined") {
    return fallback;
  }
  try {
    const raw = window.localStorage.getItem(key);
    const parsed = raw ? Number.parseInt(raw, 10) : Number.NaN;
    if (Number.isFinite(parsed) && parsed >= min && parsed <= max) {
      return parsed;
    }
  } catch {
    return fallback;
  }
  return fallback;
}

function resolveSectionTitle(pathname: string): string {
  if (pathname.includes("/overview")) {
    return "Tổng quan";
  }
  if (pathname.includes("/requirements")) {
    return "Yêu cầu";
  }
  if (pathname.includes("/cases")) {
    return "Ca kiểm thử";
  }
  if (pathname.includes("/suites")) {
    return "Bộ ca";
  }
  if (pathname.includes("/live/")) {
    return "Chạy trực tiếp";
  }
  if (pathname.includes("/runs")) {
    return "Lượt chạy";
  }
  if (pathname.includes("/compare")) {
    return "So sánh";
  }
  if (pathname.includes("/experiments")) {
    return "Thực nghiệm";
  }
  if (pathname.includes("/settings/providers")) {
    return "Providers";
  }
  if (pathname.includes("/settings")) {
    return "Cài đặt";
  }
  return "Chat";
}

function isNarrowViewport(): boolean {
  return typeof window !== "undefined" && window.innerWidth <= 900;
}

export function Shell() {
  const api = useApi();
  const navigate = useNavigate();
  const { theme, contrast, setTheme, setContrast } = useTheme();
  const params = useParams({ strict: false }) as { workspaceId?: string };
  const pathname = useRouterState({ select: (state) => state.location.pathname });
  const workspaceId = params.workspaceId;

  const isSettingsRoute = pathname.includes("/settings");
  const [sidebarCollapsed, setSidebarCollapsed] = useState(false);
  const [mobileDrawerOpen, setMobileDrawerOpen] = useState(false);
  const [inspectorOpen, setInspectorOpen] = useState(() => {
    try {
      return window.localStorage.getItem("agentqa.keepInspectorOpen") === "true";
    } catch {
      return false;
    }
  });
  const [paletteOpen, setPaletteOpen] = useState(false);
  const [sidebarWidth, setSidebarWidth] = useState(() =>
    readStoredWidth(
      "agentqa.sidebarWidth",
      DEFAULT_SIDEBAR_WIDTH,
      MIN_SIDEBAR_WIDTH,
      MAX_SIDEBAR_WIDTH,
    ),
  );
  const [inspectorWidth, setInspectorWidth] = useState(() =>
    readStoredWidth(
      "agentqa.inspectorWidth",
      DEFAULT_INSPECTOR_WIDTH,
      MIN_INSPECTOR_WIDTH,
      MAX_INSPECTOR_WIDTH,
    ),
  );
  const [draggingPane, setDraggingPane] = useState<"left" | "right" | null>(null);
  const dragStartRef = useRef<{
    pane: "left" | "right";
    startX: number;
    startWidth: number;
  } | null>(null);

  const workspacesQuery = useQuery({
    queryKey: ["workspaces"],
    queryFn: () => api.listWorkspaces(),
  });
  const role = useWorkspaceRole(workspaceId);
  const workspaces = workspacesQuery.data ?? [];
  const activeWorkspace = workspaces.find((item) => item.id === workspaceId);

  useEffect(() => {
    function handleKeyDown(event: KeyboardEvent) {
      if ((event.metaKey || event.ctrlKey) && event.key.toLowerCase() === "k") {
        event.preventDefault();
        setPaletteOpen((prev) => !prev);
      }
    }
    window.addEventListener("keydown", handleKeyDown);
    return () => window.removeEventListener("keydown", handleKeyDown);
  }, []);

  useEffect(() => {
    if (!draggingPane) {
      return;
    }
    function handlePointerMove(event: PointerEvent) {
      const drag = dragStartRef.current;
      if (!drag) {
        return;
      }
      if (drag.pane === "left") {
        const next = Math.min(
          MAX_SIDEBAR_WIDTH,
          Math.max(MIN_SIDEBAR_WIDTH, Math.round(drag.startWidth + (event.clientX - drag.startX))),
        );
        setSidebarWidth(next);
      } else {
        const next = Math.min(
          MAX_INSPECTOR_WIDTH,
          Math.max(
            MIN_INSPECTOR_WIDTH,
            Math.round(drag.startWidth - (event.clientX - drag.startX)),
          ),
        );
        setInspectorWidth(next);
      }
    }
    function handlePointerUp() {
      const drag = dragStartRef.current;
      dragStartRef.current = null;
      setDraggingPane(null);
      try {
        if (drag?.pane === "left") {
          window.localStorage.setItem("agentqa.sidebarWidth", String(sidebarWidth));
        } else if (drag?.pane === "right") {
          window.localStorage.setItem("agentqa.inspectorWidth", String(inspectorWidth));
        }
      } catch {
        return;
      }
    }
    window.addEventListener("pointermove", handlePointerMove);
    window.addEventListener("pointerup", handlePointerUp);
    return () => {
      window.removeEventListener("pointermove", handlePointerMove);
      window.removeEventListener("pointerup", handlePointerUp);
    };
  }, [draggingPane, inspectorWidth, sidebarWidth]);

  useEffect(() => {
    if (!draggingPane) {
      try {
        window.localStorage.setItem("agentqa.sidebarWidth", String(sidebarWidth));
        window.localStorage.setItem("agentqa.inspectorWidth", String(inspectorWidth));
      } catch {
        return;
      }
    }
  }, [draggingPane, inspectorWidth, sidebarWidth]);

  function startResize(pane: "left" | "right", clientX: number) {
    dragStartRef.current = {
      pane,
      startX: clientX,
      startWidth: pane === "left" ? sidebarWidth : inspectorWidth,
    };
    setDraggingPane(pane);
  }

  const commandItems = useMemo<CommandItem[]>(() => {
    const items: CommandItem[] = [];
    if (workspaceId) {
      items.push(
        {
          id: "nav-chat",
          label: "Mở Chat",
          group: "Điều hướng",
          keywords: "chat agent mới",
          onSelect: () => void navigate({ to: "/w/$workspaceId", params: { workspaceId } }),
        },
        {
          id: "nav-overview",
          label: "Tổng quan workspace",
          group: "Điều hướng",
          keywords: "overview dashboard",
          onSelect: () =>
            void navigate({ to: "/w/$workspaceId/overview", params: { workspaceId } }),
        },
        {
          id: "nav-requirements",
          label: "Yêu cầu & nguồn tài liệu",
          group: "Điều hướng",
          keywords: "requirements sources",
          onSelect: () =>
            void navigate({ to: "/w/$workspaceId/requirements", params: { workspaceId } }),
        },
        {
          id: "nav-cases",
          label: "Ca kiểm thử",
          group: "Điều hướng",
          keywords: "cases editor",
          onSelect: () => void navigate({ to: "/w/$workspaceId/cases", params: { workspaceId } }),
        },
        {
          id: "nav-suites",
          label: "Bộ ca & lịch chạy",
          group: "Điều hướng",
          keywords: "suites schedules",
          onSelect: () => void navigate({ to: "/w/$workspaceId/suites", params: { workspaceId } }),
        },
        {
          id: "nav-runs",
          label: "Lượt chạy",
          group: "Điều hướng",
          keywords: "runs live",
          onSelect: () => void navigate({ to: "/w/$workspaceId/runs", params: { workspaceId } }),
        },
        {
          id: "nav-compare",
          label: "So sánh lượt chạy",
          group: "Điều hướng",
          keywords: "compare diff",
          onSelect: () =>
            void navigate({
              to: "/w/$workspaceId/compare",
              params: { workspaceId },
              search: { run_a: undefined, run_b: undefined },
            }),
        },
        {
          id: "nav-experiments",
          label: "Thực nghiệm",
          group: "Điều hướng",
          keywords: "experiments research",
          onSelect: () =>
            void navigate({ to: "/w/$workspaceId/experiments", params: { workspaceId } }),
        },
        {
          id: "nav-providers",
          label: "Quản lý Providers & BYOK",
          group: "Cài đặt",
          keywords: "providers model api key byok",
          onSelect: () =>
            void navigate({
              to: "/w/$workspaceId/settings/$section",
              params: { workspaceId, section: "providers" },
            }),
        },
        {
          id: "nav-settings",
          label: "Cài đặt workspace",
          group: "Cài đặt",
          keywords: "settings credentials workers",
          onSelect: () =>
            void navigate({
              to: "/w/$workspaceId/settings/$section",
              params: { workspaceId, section: "agent" },
            }),
        },
      );
    }
    items.push(
      {
        id: "action-theme",
        label: theme === "dark" ? "Chuyển sang giao diện Sáng" : "Chuyển sang giao diện Tối",
        group: "Giao diện",
        keywords: "theme light dark",
        onSelect: () => setTheme(theme === "dark" ? "light" : "dark"),
      },
      {
        id: "action-contrast",
        label: contrast === "high" ? "Tắt chế độ tương phản cao" : "Bật chế độ tương phản cao",
        group: "Giao diện",
        keywords: "contrast accessibility",
        onSelect: () => setContrast(contrast === "high" ? "normal" : "high"),
      },
      {
        id: "action-inspector",
        label: inspectorOpen ? "Ẩn Right Inspector" : "Mở Right Inspector",
        group: "Giao diện",
        keywords: "inspector browser context evidence",
        onSelect: () => setInspectorOpen((prev) => !prev),
      },
    );
    return items;
  }, [contrast, inspectorOpen, navigate, setContrast, setTheme, theme, workspaceId]);

  useEffect(() => {
    function handleResetWidths() {
      setSidebarWidth(DEFAULT_SIDEBAR_WIDTH);
      setInspectorWidth(DEFAULT_INSPECTOR_WIDTH);
    }
    window.addEventListener("agentqa:reset-pane-widths", handleResetWidths);
    return () => window.removeEventListener("agentqa:reset-pane-widths", handleResetWidths);
  }, []);

  function handleToggleSidebar() {
    if (isSettingsRoute && workspaceId) {
      void navigate({ to: "/w/$workspaceId", params: { workspaceId } });
      return;
    }
    if (isNarrowViewport()) {
      setMobileDrawerOpen((prev) => !prev);
      return;
    }
    setSidebarCollapsed((prev) => !prev);
  }

  const effectiveSidebarCol = isSettingsRoute
    ? "0px"
    : sidebarCollapsed
      ? "var(--sidebar-collapsed-width)"
      : `${sidebarWidth}px`;
  const effectiveInspectorOpen = inspectorOpen && !isSettingsRoute;

  const shellStyle = {
    "--v2-sidebar-col": effectiveSidebarCol,
    "--v2-inspector-col": effectiveInspectorOpen ? `${inspectorWidth}px` : "0px",
  } as CSSProperties;

  return (
    <InspectorProvider>
      <div
        className="v2-shell"
        style={shellStyle}
        data-settings-mode={isSettingsRoute ? "true" : "false"}
        data-sidebar-collapsed={sidebarCollapsed ? "true" : "false"}
        data-mobile-drawer={mobileDrawerOpen ? "true" : "false"}
        data-inspector-open={effectiveInspectorOpen ? "true" : "false"}
        data-resizing={draggingPane ?? undefined}
      >
        <a className="skip-link" href="#main">
          Bỏ qua điều hướng
        </a>
        <Titlebar
          workspaceName={activeWorkspace?.name}
          sectionTitle={resolveSectionTitle(pathname)}
          sidebarCollapsed={sidebarCollapsed}
          inspectorOpen={inspectorOpen}
          onToggleSidebar={handleToggleSidebar}
          onOpenCommandPalette={() => setPaletteOpen(true)}
          onToggleInspector={() => setInspectorOpen((prev) => !prev)}
        />
        <div
          className="v2-sidebar-backdrop"
          aria-hidden="true"
          onClick={() => setMobileDrawerOpen(false)}
        />
        <Sidebar
          workspaceId={workspaceId}
          workspaces={workspaces}
          role={role}
          collapsed={sidebarCollapsed}
          onNavigateItem={() => setMobileDrawerOpen(false)}
          onStartResize={(clientX) => startResize("left", clientX)}
          onResetWidth={() => setSidebarWidth(DEFAULT_SIDEBAR_WIDTH)}
        />
        <main id="main" className="v2-main">
          {workspacesQuery.isLoading ? <LoadingView label="Đang tải workspace" /> : null}
          {workspacesQuery.isError ? (
            <ErrorView
              message="Không tải được danh sách workspace"
              onRetry={() => void workspacesQuery.refetch()}
            />
          ) : null}
          {workspacesQuery.isSuccess && workspaces.length === 0 ? (
            <EmptyView
              title="Chưa có workspace"
              hint="Tạo workspace qua API hoặc công cụ quản trị trước khi sử dụng giao diện."
            />
          ) : null}
          <Outlet />
        </main>
        <InspectorPanel
          open={effectiveInspectorOpen}
          workspaceId={workspaceId}
          onClose={() => setInspectorOpen(false)}
          onStartResize={(clientX) => startResize("right", clientX)}
          onResetWidth={() => setInspectorWidth(DEFAULT_INSPECTOR_WIDTH)}
        />
        <CommandPalette open={paletteOpen} onOpenChange={setPaletteOpen} items={commandItems} />
      </div>
    </InspectorProvider>
  );
}
