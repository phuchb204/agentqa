import { useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";

import { ApiClientError } from "../../api/client";
import { useApi } from "../../api/context";
import type { McpTransport } from "../../api/types";
import { SelectMenu } from "../../components/SelectMenu";

export function McpServersManager({
  workspaceId,
  canManage,
}: {
  workspaceId: string;
  canManage: boolean;
}) {
  const api = useApi();
  const queryClient = useQueryClient();

  const serversQuery = useQuery({
    queryKey: ["mcp-servers", workspaceId],
    queryFn: () => api.listMcpServers(workspaceId),
  });

  const [name, setName] = useState("");
  const [transport, setTransport] = useState<McpTransport>("streamable_http");
  const [url, setUrl] = useState("");
  const [authToken, setAuthToken] = useState("");
  const [message, setMessage] = useState<string | null>(null);

  const createMutation = useMutation({
    mutationFn: () =>
      api.createMcpServer(workspaceId, {
        name: name.trim(),
        transport,
        url: url.trim(),
        auth_token: authToken.trim() ? authToken.trim() : null,
        enabled: true,
      }),
    onSuccess: async () => {
      setName("");
      setUrl("");
      setAuthToken("");
      setMessage("Đã đăng ký Remote MCP Server (token được mã hóa AES-GCM, không hiển thị lại).");
      await queryClient.invalidateQueries({ queryKey: ["mcp-servers", workspaceId] });
    },
    onError: (error) => {
      setMessage(error instanceof ApiClientError ? error.message : "Không thể đăng ký MCP Server.");
    },
  });

  const syncMutation = useMutation({
    mutationFn: (serverId: string) => api.syncMcpServer(workspaceId, serverId),
    onSuccess: async (server) => {
      setMessage(
        `Đã đồng bộ ${server.discovered_tools.length} tool từ máy chủ MCP "${server.name}".`,
      );
      await queryClient.invalidateQueries({ queryKey: ["mcp-servers", workspaceId] });
    },
    onError: (error) => {
      setMessage(error instanceof ApiClientError ? error.message : "Không thể đồng bộ MCP tools.");
    },
  });

  const toggleMutation = useMutation({
    mutationFn: ({ serverId, enabled }: { serverId: string; enabled: boolean }) =>
      api.updateMcpServer(workspaceId, serverId, { enabled }),
    onSuccess: async () => {
      await queryClient.invalidateQueries({ queryKey: ["mcp-servers", workspaceId] });
    },
    onError: (error) => {
      setMessage(
        error instanceof ApiClientError ? error.message : "Không thể cập nhật trạng thái MCP.",
      );
    },
  });

  const deleteMutation = useMutation({
    mutationFn: (serverId: string) => api.deleteMcpServer(workspaceId, serverId),
    onSuccess: async () => {
      setMessage("Đã xóa MCP Server.");
      await queryClient.invalidateQueries({ queryKey: ["mcp-servers", workspaceId] });
    },
    onError: (error) => {
      setMessage(error instanceof ApiClientError ? error.message : "Không thể xóa MCP Server.");
    },
  });

  const servers = serversQuery.data ?? [];

  return (
    <section className="panel" data-testid="mcp-servers-section">
      <h3 className="panel__title">Remote MCP Servers (Streamable HTTP / SSE)</h3>
      <p className="muted">
        Mọi kết nối MCP từ xa đều đi qua lớp kiểm tra SSRF/Egress, mã hóa secret bằng AES-GCM và
        tuân theo bảng phân quyền công cụ. Không hỗ trợ tiến trình local stdio.
      </p>

      {servers.length === 0 ? (
        <p className="muted">Chưa có máy chủ MCP nào được đăng ký.</p>
      ) : (
        <div className="stack" style={{ gap: 10 }}>
          {servers.map((server) => (
            <div
              key={server.server_id}
              className="panel"
              data-testid={`mcp-server-card-${server.server_id}`}
              style={{ padding: 12 }}
            >
              <div
                className="row"
                style={{ justifyContent: "space-between", alignItems: "center", flexWrap: "wrap" }}
              >
                <div>
                  <strong>{server.name}</strong>{" "}
                  <span className="mono muted">({server.transport})</span>
                  <div className="mono muted" style={{ fontSize: "0.82rem" }}>
                    {server.url}
                  </div>
                </div>
                <div className="row" style={{ gap: 6, alignItems: "center" }}>
                  <span data-testid={`mcp-status-${server.server_id}`} className="mono">
                    {server.status}
                  </span>
                  {canManage ? (
                    <>
                      <button
                        type="button"
                        data-testid={`sync-mcp-${server.server_id}`}
                        disabled={syncMutation.isPending}
                        onClick={() => syncMutation.mutate(server.server_id)}
                      >
                        Đồng bộ tools
                      </button>
                      <button
                        type="button"
                        data-variant="ghost"
                        onClick={() =>
                          toggleMutation.mutate({
                            serverId: server.server_id,
                            enabled: !server.enabled,
                          })
                        }
                      >
                        {server.enabled ? "Tắt" : "Bật"}
                      </button>
                      <button
                        type="button"
                        data-variant="ghost"
                        data-testid={`delete-mcp-${server.server_id}`}
                        onClick={() => deleteMutation.mutate(server.server_id)}
                      >
                        Xóa
                      </button>
                    </>
                  ) : null}
                </div>
              </div>

              {server.last_error ? (
                <p className="muted" style={{ color: "var(--danger, #dc2626)", marginBottom: 0 }}>
                  Lỗi gần nhất: {server.last_error}
                </p>
              ) : null}

              <div style={{ marginTop: 8 }}>
                <span className="muted" style={{ fontSize: "0.82rem" }}>
                  Tools đã khám phá ({server.discovered_tools.length}):
                </span>
                {server.discovered_tools.length > 0 ? (
                  <ul
                    data-testid={`mcp-tools-list-${server.server_id}`}
                    style={{ margin: "4px 0 0", paddingLeft: 18 }}
                  >
                    {server.discovered_tools.map((tool) => (
                      <li key={tool.name}>
                        <span className="mono">
                          mcp.{server.name}.{tool.name}
                        </span>
                        {tool.description ? ` (${tool.description})` : ""}
                      </li>
                    ))}
                  </ul>
                ) : (
                  <p className="muted" style={{ margin: "4px 0 0", fontSize: "0.82rem" }}>
                    Chưa có tool nào. Nhấn Đồng bộ tools để truy vấn máy chủ MCP.
                  </p>
                )}
              </div>
            </div>
          ))}
        </div>
      )}

      {canManage ? (
        <div className="stack" style={{ gap: 8, marginTop: 14 }}>
          <strong>Đăng ký Remote MCP Server mới</strong>
          <div className="row" style={{ gap: 8, flexWrap: "wrap" }}>
            <input
              aria-label="Tên MCP server"
              data-testid="new-mcp-name"
              placeholder="Tên máy chủ (vd: jira)"
              value={name}
              onChange={(event) => setName(event.target.value)}
            />
            <SelectMenu
              ariaLabel="Giao thức MCP"
              testId="new-mcp-transport"
              value={transport}
              options={[
                { value: "streamable_http", label: "Streamable HTTP" },
                { value: "sse", label: "SSE" },
              ]}
              onChange={(next) => setTransport(next as McpTransport)}
            />
            <input
              aria-label="URL MCP server"
              data-testid="new-mcp-url"
              placeholder="https://mcp.example.com/rpc"
              value={url}
              onChange={(event) => setUrl(event.target.value)}
              style={{ flex: 1 }}
            />
          </div>
          <div className="row" style={{ gap: 8, flexWrap: "wrap" }}>
            <input
              aria-label="Bearer token MCP"
              data-testid="new-mcp-token"
              type="password"
              placeholder="Bearer token (tùy chọn, không hiển thị lại)"
              value={authToken}
              onChange={(event) => setAuthToken(event.target.value)}
              style={{ flex: 1 }}
            />
            <button
              type="button"
              data-variant="primary"
              data-testid="create-mcp-button"
              disabled={createMutation.isPending || !name.trim() || !url.trim()}
              onClick={() => createMutation.mutate()}
            >
              Đăng ký MCP Server
            </button>
          </div>
        </div>
      ) : null}

      {message ? (
        <p className="muted" data-testid="mcp-servers-status" style={{ marginTop: 8 }}>
          {message}
        </p>
      ) : null}
    </section>
  );
}
