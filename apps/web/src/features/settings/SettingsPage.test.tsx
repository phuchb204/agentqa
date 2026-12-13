import { act, fireEvent, screen } from "@testing-library/react";
import { beforeEach, describe, expect, it, vi } from "vitest";
import { makeFakeClient } from "../../test-utils/fake-client";
import { renderWithProviders } from "../../test-utils/render";
import { SettingsPage } from "./SettingsPage";

const role = vi.hoisted(() => ({ current: "owner" }));
vi.mock("../../app/use-role", () => ({ useWorkspaceRole: () => role.current }));

beforeEach(() => {
  role.current = "owner";
});

describe("Settings hồi quy audit", () => {
  it.each(["viewer", "editor", "runner"])("%s không gọi API quản trị", async (current) => {
    role.current = current;
    const client = makeFakeClient();
    const view = renderWithProviders(<SettingsPage workspaceId="w1" section="references" />, {
      client,
    });
    expect(await screen.findByTestId("settings-permission-note")).toBeTruthy();
    view.rerender(<SettingsPage workspaceId="w1" section="retention" />);
    expect(await screen.findByTestId("retention-permission-note")).toBeTruthy();
    expect(client.listCredentialReferences).toHaveBeenCalledTimes(0);
    expect(client.getRetentionStatus).toHaveBeenCalledTimes(0);
    expect(screen.queryByRole("button", { name: "Quét & dọn dẹp hết hạn" })).toBeNull();
  });

  it("click đúp đồng bộ chỉ tạo một Retention Sweep", async () => {
    const client = makeFakeClient();
    renderWithProviders(<SettingsPage workspaceId="w1" section="retention" />, { client });
    const button = await screen.findByRole("button", { name: "Quét & dọn dẹp hết hạn" });
    act(() => {
      fireEvent.click(button);
      fireEvent.click(button);
    });
    await screen.findByText(/Đã hết hạn:/);
    expect(client.sweepRetention).toHaveBeenCalledTimes(1);
    fireEvent.click(screen.getByRole("button", { name: "Quét & dọn dẹp hết hạn" }));
    expect(client.sweepRetention).toHaveBeenCalledTimes(1);
  });

  it("tìm không dấu và trạng thái rỗng vẫn giữ nội dung đang xem", async () => {
    const client = makeFakeClient();
    renderWithProviders(<SettingsPage workspaceId="w1" section="retention" />, { client });
    await screen.findByTestId("settings-retention");
    const input = screen.getByRole("searchbox", { name: "Tìm mục cài đặt" });
    fireEvent.change(input, { target: { value: "tuy chon" } });
    expect(screen.getByTestId("settings-tab-general")).toBeTruthy();
    fireEvent.change(input, { target: { value: "nha cung cap" } });
    expect(screen.getByTestId("settings-tab-providers")).toBeTruthy();
    fireEvent.change(input, { target: { value: "quyen" } });
    expect(screen.getByTestId("settings-tab-mcp")).toBeTruthy();
    fireEvent.change(input, { target: { value: "zzz-khong-co" } });
    expect(screen.getByText("Không tìm thấy mục cài đặt phù hợp.")).toBeTruthy();
    expect(screen.getByTestId("settings-retention")).toBeTruthy();
  });
});
