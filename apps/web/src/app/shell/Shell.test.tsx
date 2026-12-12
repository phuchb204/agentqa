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
    await userEvent.click(screen.getByRole("tab", { name: "Context & Skills" }));
    expect(screen.getByTestId("inspector-tab-context")).toBeTruthy();
    await userEvent.click(screen.getByRole("tab", { name: "Evidence / Diff" }));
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
});
