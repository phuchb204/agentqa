import { describe, expect, it, vi } from "vitest";
import { screen, waitFor } from "@testing-library/react";

import { makeFakeClient } from "./test-utils/fake-client";
import { renderWithProviders } from "./test-utils/render";
import { App } from "./App";

describe("App session gate", () => {
  it("hiển thị màn đăng nhập khi chưa có session", async () => {
    const client = makeFakeClient({
      session: vi.fn(async () => null),
    });
    renderWithProviders(<App clientOverride={client} />, { client });
    expect(await screen.findByText("Đăng nhập AgentQA")).toBeTruthy();
  });
});

it("không gọi local-session khi server không bật auto login", async () => {
  const localSession = vi.fn(async () => null);
  const authMode = vi.fn(async () => ({ local_auto_login: false }));
  const client = makeFakeClient({ session: vi.fn(async () => null), authMode, localSession });
  renderWithProviders(<App clientOverride={client} />, { client });
  expect(await screen.findByText("Đăng nhập AgentQA")).toBeTruthy();
  expect(authMode).toHaveBeenCalledOnce();
  expect(localSession).not.toHaveBeenCalled();
});

it("giữ đăng nhập tự động khi capability được bật", async () => {
  const localSession = vi.fn(async () => ({
    csrfToken: "csrf-local",
    user: { user_id: "u1", username: "tester", local_mode: true },
  }));
  const client = makeFakeClient({
    session: vi.fn(async () => null),
    authMode: vi.fn(async () => ({ local_auto_login: true })),
    localSession,
  });
  renderWithProviders(<App clientOverride={client} />, { client });
  await waitFor(() => expect(localSession).toHaveBeenCalledOnce());
});
