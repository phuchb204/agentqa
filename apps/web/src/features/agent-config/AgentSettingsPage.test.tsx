import { describe, expect, it, vi } from "vitest";
import { screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";

import { makeFakeClient } from "../../test-utils/fake-client";
import { renderWithProviders } from "../../test-utils/render";
import { AgentSkillsTab, McpPermissionsTab } from "./AgentSettingsPage";

describe("AgentSettingsPage", () => {
  it("lưu Workspace Instructions, nhập SKILL.md, tạo Custom Profile và Custom Command", async () => {
    const client = makeFakeClient();
    renderWithProviders(<AgentSkillsTab workspaceId="w1" canManage={true} />, { client });

    const instructionsInput = await screen.findByTestId("agent-instructions-input");
    await userEvent.clear(instructionsInput);
    await userEvent.type(instructionsInput, "Luôn xác minh qua RunCoordinator.");
    await userEvent.click(screen.getByTestId("save-agent-instructions-button"));
    await waitFor(() => expect(client.updateAgentSettings).toHaveBeenCalledTimes(1));

    await userEvent.type(
      screen.getByTestId("import-skill-markdown"),
      "---\nname: payment-check\ndescription: Kiểm tra thanh toán\n---\n# Các bước",
    );
    await userEvent.click(screen.getByTestId("import-skill-button"));
    await waitFor(() => expect(client.importAgentSkill).toHaveBeenCalledTimes(1));

    await userEvent.type(screen.getByTestId("new-profile-slug"), "release-gate");
    await userEvent.type(screen.getByTestId("new-profile-name"), "Release Gate");
    await userEvent.click(screen.getByTestId("create-profile-button"));
    await waitFor(() => expect(client.createAgentProfile).toHaveBeenCalledTimes(1));

    await userEvent.type(screen.getByTestId("new-command-slug"), "smoke-checkout");
    await userEvent.type(screen.getByTestId("new-command-description"), "Chạy smoke checkout");
    await userEvent.type(
      screen.getByTestId("new-command-template"),
      "Chạy kiểm thử smoke cho $ARGUMENTS",
    );
    await userEvent.click(screen.getByTestId("create-command-button"));
    await waitFor(() => expect(client.createAgentCommand).toHaveBeenCalledTimes(1));
  });

  it("đăng ký Remote MCP Server, đồng bộ tools và cập nhật Permissions Matrix", async () => {
    const syncedServer = {
      server_id: "mcp-1",
      workspace_id: "w1",
      name: "jira",
      transport: "streamable_http" as const,
      url: "https://mcp.example.com/rpc",
      auth_credential_ref: "mcp_jira",
      custom_headers_meta: [],
      discovered_tools: [
        { name: "create_issue", description: "Tạo ticket Jira", input_schema: {} },
      ],
      status: "active" as const,
      enabled: true,
    };

    const client = makeFakeClient({
      listMcpServers: vi.fn(async () => [syncedServer]),
      syncMcpServer: vi.fn(async () => syncedServer),
    });

    renderWithProviders(<McpPermissionsTab workspaceId="w1" canManage={true} />, { client });

    expect(await screen.findByText(/mcp\.jira\.create_issue/)).toBeTruthy();

    await userEvent.click(screen.getByTestId("sync-mcp-mcp-1"));
    await waitFor(() => expect(client.syncMcpServer).toHaveBeenCalledWith("w1", "mcp-1"));

    await userEvent.type(screen.getByTestId("new-mcp-name"), "github");
    await userEvent.type(screen.getByTestId("new-mcp-url"), "https://mcp.github.example/rpc");
    await userEvent.type(screen.getByTestId("new-mcp-token"), "secret-token-value");
    await userEvent.click(screen.getByTestId("create-mcp-button"));
    await waitFor(() => expect(client.createMcpServer).toHaveBeenCalledTimes(1));

    const startSelect = await screen.findByTestId("permission-select-start_*");
    await userEvent.click(startSelect);
    await userEvent.click(await screen.findByTestId("permission-select-start_*-option-deny"));
    await userEvent.click(screen.getByTestId("save-permissions-matrix-button"));
    await waitFor(() => expect(client.updateAgentSettings).toHaveBeenCalledTimes(1));
  });
});
