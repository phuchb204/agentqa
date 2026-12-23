import { describe, expect, it, vi } from "vitest";
import { screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";

import type { ProviderConnectionSpec, WorkspaceModelBinding } from "../../api/types";
import { makeFakeClient } from "../../test-utils/fake-client";
import { renderWithProviders } from "../../test-utils/render";
import { ProvidersPage } from "./ProvidersPage";

describe("ProvidersPage", () => {
  it("hiển thị catalog khả dụng, lọc theo LLM / Decision và tương thích readiness legacy", async () => {
    const client = makeFakeClient({
      listCredentialReferences: vi.fn(async () => [
        {
          credential_ref: "opencode_go",
          version: 1,
          kind: "env",
          status: "active",
          algorithm: null,
          rotated_from: null,
        },
      ]),
    });

    renderWithProviders(<ProvidersPage workspaceId="w1" canManage={true} />, { client });

    expect(await screen.findByText("OpenCode Go")).toBeTruthy();
    expect(screen.getByText("deepseek-v4.1-flash")).toBeTruthy();
    expect(screen.getByText("jev-1.13-free")).toBeTruthy();

    const goCard = screen.getByTestId("provider-card-opencode_go");
    await waitFor(() => expect(goCard.getAttribute("data-readiness")).toBe("ready"));

    await userEvent.click(screen.getByTestId("provider-filter-llm"));
    expect(screen.queryByTestId("provider-card-opencode_zen")).toBeNull();
    expect(screen.getByTestId("provider-card-google_gemini")).toBeTruthy();

    await userEvent.click(screen.getByTestId("provider-filter-decision"));
    expect(screen.getByTestId("provider-card-opencode_zen")).toBeTruthy();
    expect(screen.getByTestId("provider-card-opencode_go_decision")).toBeTruthy();
    expect(
      screen.getByTestId("provider-card-opencode_go_decision").getAttribute("data-readiness"),
    ).toBe("ready");
  });

  it("kết nối provider 1 bước với API key + Probe và thêm Custom Provider BYOK", async () => {
    const connections: ProviderConnectionSpec[] = [];
    const client = makeFakeClient({
      listProviderConnections: vi.fn(async () => [...connections]),
      createProviderConnection: vi.fn(async (workspaceId, body) => {
        const created: ProviderConnectionSpec = {
          connection_id: `conn-${connections.length + 1}`,
          workspace_id: workspaceId,
          provider_id: body.provider_id,
          label: body.label,
          driver: body.driver ?? "google_gemini",
          roles: body.roles ?? ["llm", "decision"],
          base_url: body.base_url ?? "https://generativelanguage.googleapis.com/v1beta",
          auth_scheme: body.auth_scheme ?? "x_goog_api_key",
          auth_header_name: body.auth_header_name ?? null,
          credential_ref: `provider:${body.provider_id}:1`,
          key_hint: `••••${body.api_key.slice(-4)}`,
          custom_headers_meta: [],
          enabled_models: body.enabled_models ?? ["gemini-2.5-flash"],
          default_model: body.default_model ?? "gemini-2.5-flash",
          decision_mode: body.decision_mode ?? "structured_llm",
          status: "active",
          capabilities_receipt: null,
          last_checked_at: null,
          created_at: new Date().toISOString(),
          updated_at: new Date().toISOString(),
        };
        connections.push(created);
        return created;
      }),
    });

    renderWithProviders(<ProvidersPage workspaceId="w1" canManage={true} />, { client });

    await screen.findByTestId("connect-provider-google_gemini");
    await userEvent.click(screen.getByTestId("connect-provider-google_gemini"));

    await userEvent.type(screen.getByLabelText("API Key"), "AIza-test-secret-9999");
    await userEvent.click(screen.getByTestId("confirm-connect-provider"));

    await waitFor(() => expect(client.createProviderConnection).toHaveBeenCalledTimes(1));
    await waitFor(() => expect(client.probeProviderConnection).toHaveBeenCalledTimes(1));

    await userEvent.click(screen.getByTestId("add-custom-provider"));
    await userEvent.type(screen.getByLabelText("Tên custom provider"), "Local vLLM");
    await userEvent.type(screen.getByLabelText("Custom Base URL"), "http://localhost:8000/v1");
    await userEvent.type(screen.getByLabelText("Custom API Key"), "sk-local-1234");
    await userEvent.type(screen.getByLabelText("Custom model mặc định"), "qwen-2.5-72b");
    await userEvent.click(screen.getByTestId("submit-custom-provider"));

    await waitFor(() => expect(client.createProviderConnection).toHaveBeenCalledTimes(2));
    expect(await screen.findByText("Local vLLM")).toBeTruthy();
  });

  it("giữ driver, vai trò và chế độ Decision nhất quán trong form custom provider", async () => {
    const client = makeFakeClient();

    renderWithProviders(<ProvidersPage workspaceId="w1" canManage={true} />, { client });

    await screen.findByTestId("add-custom-provider");
    await userEvent.click(screen.getByTestId("add-custom-provider"));

    const driverSelect = screen.getByLabelText("Giao thức driver") as HTMLSelectElement;
    expect(Array.from(driverSelect.options).map((option) => option.value)).toContain(
      "google_gemini",
    );

    const llmRole = screen.getByLabelText("Vai trò LLM") as HTMLInputElement;
    const decisionRole = screen.getByLabelText("Vai trò Decision") as HTMLInputElement;
    const decisionMode = screen.getByLabelText("Chế độ Decision") as HTMLSelectElement;
    expect(llmRole.checked).toBe(true);
    expect(decisionMode.value).toBe("structured_llm");

    await userEvent.selectOptions(driverSelect, "systemone");
    expect(llmRole.checked).toBe(false);
    expect(llmRole.disabled).toBe(true);
    expect(decisionRole.checked).toBe(true);
    expect(decisionMode.value).toBe("native_systemone");
    expect(decisionMode.disabled).toBe(true);

    await userEvent.selectOptions(driverSelect, "openai_chat");
    expect(decisionMode.value).toBe("structured_llm");
    expect(decisionMode.disabled).toBe(false);
    expect(llmRole.disabled).toBe(false);
  });

  it("chọn model qua ModelPicker có tìm kiếm và nhãn native / structured", async () => {
    const connections: ProviderConnectionSpec[] = [
      {
        connection_id: "conn-zen",
        workspace_id: "w1",
        provider_id: "opencode_zen",
        label: "OpenCode Zen",
        driver: "systemone",
        roles: ["decision"],
        base_url: "https://opencode.ai/zen/v1",
        auth_scheme: "bearer",
        auth_header_name: null,
        credential_ref: "provider:opencode_zen:1",
        key_hint: "••••1111",
        custom_headers_meta: [],
        enabled_models: ["jev-1.13-free"],
        default_model: "jev-1.13-free",
        decision_mode: "native_systemone",
        status: "active",
        capabilities_receipt: null,
        last_checked_at: null,
        created_at: new Date().toISOString(),
        updated_at: new Date().toISOString(),
      },
      {
        connection_id: "conn-gemini",
        workspace_id: "w1",
        provider_id: "google_gemini",
        label: "Google Gemini",
        driver: "google_gemini",
        roles: ["llm", "decision"],
        base_url: "https://generativelanguage.googleapis.com/v1beta",
        auth_scheme: "x_goog_api_key",
        auth_header_name: null,
        credential_ref: "provider:google_gemini:1",
        key_hint: "••••2222",
        custom_headers_meta: [],
        enabled_models: ["gemini-2.5-flash", "gemini-2.5-pro"],
        default_model: "gemini-2.5-flash",
        decision_mode: "structured_llm",
        status: "active",
        capabilities_receipt: null,
        last_checked_at: null,
        created_at: new Date().toISOString(),
        updated_at: new Date().toISOString(),
      },
    ];
    let currentBinding: WorkspaceModelBinding = {
      workspace_id: "w1",
      llm_connection_id: null,
      llm_model_id: null,
      decision_connection_id: null,
      decision_model_id: null,
      updated_at: null,
    };
    const client = makeFakeClient({
      listProviderConnections: vi.fn(async () => connections),
      getModelBindings: vi.fn(async () => currentBinding),
      updateModelBindings: vi.fn(async (_w, patch) => {
        currentBinding = {
          ...currentBinding,
          ...patch,
          updated_at: new Date().toISOString(),
        };
        return currentBinding;
      }),
    });

    renderWithProviders(<ProvidersPage workspaceId="w1" canManage={true} />, { client });

    await screen.findByText("OpenCode Zen");
    await userEvent.click(screen.getByTestId("model-picker-decision"));

    const searchInput = await screen.findByLabelText("Tìm model Decision");
    expect(screen.getAllByText("native").length).toBeGreaterThan(0);
    expect(screen.getAllByText("structured").length).toBeGreaterThan(0);

    await userEvent.type(searchInput, "jev-1.13");
    await userEvent.keyboard("{Enter}");

    await waitFor(() =>
      expect(client.updateModelBindings).toHaveBeenCalledWith("w1", {
        llm_connection_id: null,
        llm_model_id: null,
        decision_connection_id: "conn-zen",
        decision_model_id: "jev-1.13-free",
      }),
    );
  });

  it("chọn được model System One trong gói OpenCode Go qua ModelPicker", async () => {
    const connections: ProviderConnectionSpec[] = [
      {
        connection_id: "conn-go-dec",
        workspace_id: "w1",
        provider_id: "opencode_go_decision",
        label: "OpenCode Go (Decision)",
        driver: "systemone",
        roles: ["decision"],
        base_url: "https://opencode.ai/inference/go/systemone/v1",
        auth_scheme: "bearer",
        auth_header_name: null,
        credential_ref: "provider:opencode_go_decision:1",
        key_hint: "••••3333",
        custom_headers_meta: [],
        enabled_models: [
          "gemini-decision-2",
          "jev-1.14",
          "gemini-decision-1",
          "gpt-6-luna-decision",
        ],
        default_model: "gemini-decision-2",
        decision_mode: "native_systemone",
        status: "active",
        capabilities_receipt: null,
        last_checked_at: null,
        created_at: new Date().toISOString(),
        updated_at: new Date().toISOString(),
      },
    ];
    let currentBinding: WorkspaceModelBinding = {
      workspace_id: "w1",
      llm_connection_id: null,
      llm_model_id: null,
      decision_connection_id: null,
      decision_model_id: null,
      updated_at: null,
    };
    const client = makeFakeClient({
      listProviderConnections: vi.fn(async () => connections),
      getModelBindings: vi.fn(async () => currentBinding),
      updateModelBindings: vi.fn(async (_w, patch) => {
        currentBinding = {
          ...currentBinding,
          ...patch,
          updated_at: new Date().toISOString(),
        };
        return currentBinding;
      }),
    });

    renderWithProviders(<ProvidersPage workspaceId="w1" canManage={true} />, { client });

    await screen.findByTestId("provider-card-opencode_go_decision");
    await userEvent.click(screen.getByTestId("model-picker-decision"));

    const searchInput = await screen.findByLabelText("Tìm model Decision");
    expect(screen.getByText("Jev 1.14")).toBeTruthy();
    expect(screen.getByText("Gemini Decision 1")).toBeTruthy();
    expect(screen.getByText("Gemini Decision 2")).toBeTruthy();
    expect(screen.getByText("GPT-6 Luna Decision")).toBeTruthy();

    await userEvent.type(searchInput, "gpt-6-luna");
    await userEvent.keyboard("{Enter}");

    await waitFor(() =>
      expect(client.updateModelBindings).toHaveBeenCalledWith("w1", {
        llm_connection_id: null,
        llm_model_id: null,
        decision_connection_id: "conn-go-dec",
        decision_model_id: "gpt-6-luna-decision",
      }),
    );
  });
});

it("non-owner không gọi credential references", async () => {
  const client = makeFakeClient();
  renderWithProviders(<ProvidersPage workspaceId="w1" canManage={false} />, { client });
  await screen.findByText("OpenCode Go");
  expect(client.listCredentialReferences).toHaveBeenCalledTimes(0);
});
