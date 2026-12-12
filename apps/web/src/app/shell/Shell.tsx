import { useEffect, useMemo, useState } from "react";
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

  const [sidebarCollapsed, setSidebarCollapsed] = useState(false);
  const [mobileDrawerOpen, setMobileDrawerOpen] = useState(false);
  const [inspectorOpen, setInspectorOpen] = useState(false);
  const [paletteOpen, setPaletteOpen] = useState(false);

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
              params: { workspaceId, section: "references" },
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

  function handleToggleSidebar() {
    if (isNarrowViewport()) {
      setMobileDrawerOpen((prev) => !prev);
      return;
    }
    setSidebarCollapsed((prev) => !prev);
  }

  return (
    <InspectorProvider>
      <div
        className="v2-shell"
        data-sidebar-collapsed={sidebarCollapsed ? "true" : "false"}
        data-mobile-drawer={mobileDrawerOpen ? "true" : "false"}
        data-inspector-open={inspectorOpen ? "true" : "false"}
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
        <InspectorPanel open={inspectorOpen} onClose={() => setInspectorOpen(false)} />
        <CommandPalette open={paletteOpen} onOpenChange={setPaletteOpen} items={commandItems} />
      </div>
    </InspectorProvider>
  );
}
