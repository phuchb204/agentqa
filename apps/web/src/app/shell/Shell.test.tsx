import { describe, expect, it, vi } from "vitest";
import { screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";

import { makeFakeClient } from "../../test-utils/fake-client";
import { renderWithProviders } from "../../test-utils/render";
import { Shell } from "./Shell";

const navigateMock = vi.fn(async () => undefined);

vi.mock("@tanstack/react-router", async () => {
  const actual =
    await vi.importActual<typeof import("@tanstack/react-router")>("@tanstack/react-router");
  return {
    ...actual,
    Link: (props: Record<string, unknown>) => {
      const href = typeof props.to === "string" ? props.to : "#";
      const className = typeof props.className === "string" ? props.className : undefined;
      const title = typeof props.title === "string" ? props.title : undefined;
      const testId = typeof props["data-testid"] === "string" ? props["data-testid"] : undefined;
      const onClick =
        typeof props.onClick === "function" ? (props.onClick as () => void) : undefined;
      return (
        <a href={href} className={className} title={title} data-testid={testId} onClick={onClick}>
          {props.children as never}
        </a>
      );
    },
    Outlet: () => <div data-testid="outlet" />,
    useNavigate: () => navigateMock,
    useParams: () => ({ workspaceId: "w1" }),
    useRouterState: ({
      select,
    }: {
      select: (state: { location: { pathname: string } }) => string;
    }) => select({ location: { pathname: "/w/w1/cases" } }),
  };
});

describe("Shell", () => {
  it("hiển thị điều hướng v2, breadcrumb, workspace và vai trò từ server", async () => {
    const client = makeFakeClient();
    renderWithProviders(<Shell />, { client });

    expect(await screen.findByLabelText("Chọn workspace")).toBeTruthy();
    expect(screen.getByTestId("titlebar-breadcrumb").textContent).toContain("Workspace 1");
    expect(screen.getByTestId("titlebar-breadcrumb").textContent).toContain("Ca kiểm thử");
    for (const label of [
      "Chat",
      "Tổng quan",
      "Yêu cầu",
      "Ca kiểm thử",
      "Bộ ca",
      "Lượt chạy",
      "So sánh",
      "Thực nghiệm",
      "Providers",
      "Cài đặt",
    ]) {
      expect(screen.getByRole("link", { name: label })).toBeTruthy();
    }
    const userMenu = await screen.findByRole("button", { name: "Menu người dùng" });
    await waitFor(() => expect(userMenu.textContent).toContain("Biên tập"));
  });

  it("mặc định giao diện tối và chuyển đổi Light, Dark, High Contrast an toàn", async () => {
    window.localStorage.clear();
    const client = makeFakeClient();
    renderWithProviders(<Shell />, { client });
    await screen.findByLabelText("Chọn workspace");

    expect(document.documentElement.dataset.theme).toBe("dark");

    await userEvent.click(screen.getByRole("button", { name: "Sáng" }));
    expect(document.documentElement.dataset.theme).toBe("light");

    await userEvent.click(screen.getByRole("button", { name: "Tối" }));
    expect(document.documentElement.dataset.theme).toBe("dark");

    await userEvent.click(screen.getByRole("checkbox", { name: /Tương phản cao/ }));
    expect(document.documentElement.dataset.contrast).toBe("high");

    const storageDump = JSON.stringify({
      local: window.localStorage,
      session: window.sessionStorage,
    });
    expect(storageDump).not.toMatch(/csrf|token|credential|password/i);
    expect(window.location.search).not.toMatch(/token|csrf/i);
  });

  it("thu gọn sidebar, mở Command Palette bằng Ctrl+K và chuyển 3 tab Inspector", async () => {
    navigateMock.mockClear();
    const client = makeFakeClient();
    renderWithProviders(<Shell />, { client });
    await screen.findByLabelText("Chọn workspace");

    const sidebar = screen.getByTestId("v2-sidebar");
    expect(sidebar.getAttribute("data-collapsed")).toBe("false");
    await userEvent.click(screen.getByTestId("toggle-sidebar"));
    expect(sidebar.getAttribute("data-collapsed")).toBe("true");

    await userEvent.click(screen.getByTestId("toggle-inspector"));
    expect(screen.getByTestId("inspector-panel")).toBeTruthy();
    expect(screen.getByTestId("inspector-tab-browser")).toBeTruthy();
    await userEvent.click(screen.getByRole("tab", { name: "Ngữ cảnh & Skill" }));
    expect(screen.getByTestId("inspector-tab-context")).toBeTruthy();
    await userEvent.click(screen.getByRole("tab", { name: "Bằng chứng / Thay đổi" }));
    expect(screen.getByTestId("inspector-tab-evidence")).toBeTruthy();

    await userEvent.keyboard("{Control>}k{/Control}");
    const paletteInput = await screen.findByLabelText("Tìm lệnh");
    await userEvent.type(paletteInput, "Providers");
    await userEvent.keyboard("{Enter}");
    expect(navigateMock).toHaveBeenCalledWith({
      to: "/w/$workspaceId/settings/$section",
      params: { workspaceId: "w1", section: "providers" },
    });
  });

  it("nhóm phiên theo dự án, thêm dự án chọn thư mục, xóa dự án và thu gọn/mở rộng", async () => {
    window.localStorage.clear();
    navigateMock.mockClear();
    const createWorkspace = vi.fn(
      async (slug: string, name: string, _folderPath?: string | null) => {
        void _folderPath;
        return {
          id: "w3",
          slug,
          name,
        };
      },
    );
    const deleteWorkspace = vi.fn(async (workspaceId: string) => ({
      workspace_id: workspaceId,
      deleted: true,
    }));
    const pickWorkspaceFolder = vi.fn(async () => ({
      path: "D:\\WORK\\MISA_V2",
      name: "MISA V2",
    }));
    const client = makeFakeClient({
      listWorkspaces: vi.fn(async () => [
        { id: "w1", slug: "ws", name: "Workspace 1" },
        { id: "w2", slug: "ws-2", name: "Workspace 2" },
      ]),
      createWorkspace: createWorkspace as never,
      deleteWorkspace: deleteWorkspace as never,
      pickWorkspaceFolder: pickWorkspaceFolder as never,
      listChatSessions: vi.fn(async (wsId: string) =>
        wsId === "w1"
          ? [
              {
                session_id: "s1",
                workspace_id: "w1",
                title: "Kiểm thử đăng nhập",
                profile_slug: "build",
                mode: "build" as const,
                status: "idle" as const,
                pinned_context: [],
                active_skills: [],
                permission_overrides: {},
                compacted_up_to_seq: 0,
                context_tokens_used: 0,
                context_tokens_limit: 128000,
                created_at: new Date().toISOString(),
              },
            ]
          : [],
      ),
    });
    renderWithProviders(<Shell />, { client });
    expect(await screen.findByText("Kiểm thử đăng nhập")).toBeTruthy();

    await userEvent.click(screen.getByRole("button", { name: "Workspace 1" }));
    expect(screen.queryByText("Kiểm thử đăng nhập")).toBeNull();
    await userEvent.click(screen.getByRole("button", { name: "Workspace 1" }));
    expect(await screen.findByText("Kiểm thử đăng nhập")).toBeTruthy();

    await userEvent.click(screen.getByTestId("sidebar-projects-toggle"));
    expect(screen.queryByTestId("sidebar-project-w1")).toBeNull();
    await userEvent.click(screen.getByTestId("sidebar-projects-toggle"));
    expect(await screen.findByTestId("sidebar-project-w1")).toBeTruthy();

    await userEvent.click(screen.getByTestId("sidebar-qa-toggle"));
    expect(screen.queryByRole("link", { name: "Yêu cầu" })).toBeNull();
    await userEvent.click(screen.getByTestId("sidebar-qa-toggle"));
    expect(screen.getByRole("link", { name: "Yêu cầu" })).toBeTruthy();

    await userEvent.click(screen.getByTestId("sidebar-add-project"));
    await userEvent.click(screen.getByTestId("pick-project-folder"));
    expect(await screen.findByTestId("selected-project-folder")).toBeTruthy();
    await userEvent.click(screen.getByRole("button", { name: "Tạo dự án" }));
    await waitFor(() => expect(createWorkspace).toHaveBeenCalledTimes(1));
    expect(createWorkspace.mock.calls[0][1]).toBe("MISA V2");
    expect(createWorkspace.mock.calls[0][2]).toBe("D:\\WORK\\MISA_V2");

    await userEvent.click(screen.getByTestId("sidebar-delete-project-w2"));
    await userEvent.click(screen.getByTestId("confirm-delete-project"));
    await waitFor(() => expect(deleteWorkspace).toHaveBeenCalledWith("w2"));
  });
});
