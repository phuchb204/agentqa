import { useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";

import { ApiClientError } from "../../api/client";
import { useApi } from "../../api/context";

export function CommandsManager({
  workspaceId,
  canManage,
}: {
  workspaceId: string;
  canManage: boolean;
}) {
  const api = useApi();
  const queryClient = useQueryClient();

  const commandsQuery = useQuery({
    queryKey: ["agent-commands", workspaceId],
    queryFn: () => api.listAgentCommands(workspaceId),
  });

  const [slug, setSlug] = useState("");
  const [description, setDescription] = useState("");
  const [templateMarkdown, setTemplateMarkdown] = useState("");
  const [message, setMessage] = useState<string | null>(null);

  const createMutation = useMutation({
    mutationFn: () =>
      api.createAgentCommand(workspaceId, {
        slug: slug.trim().replace(/^\/+/, ""),
        description: description.trim(),
        template_markdown: templateMarkdown.trim(),
        enabled: true,
      }),
    onSuccess: async () => {
      setSlug("");
      setDescription("");
      setTemplateMarkdown("");
      setMessage("Đã tạo Custom Slash Command.");
      await queryClient.invalidateQueries({ queryKey: ["agent-commands", workspaceId] });
    },
    onError: (error) => {
      setMessage(error instanceof ApiClientError ? error.message : "Không thể tạo slash command.");
    },
  });

  const deleteMutation = useMutation({
    mutationFn: (commandId: string) => api.deleteAgentCommand(workspaceId, commandId),
    onSuccess: async () => {
      setMessage("Đã xóa Custom Slash Command.");
      await queryClient.invalidateQueries({ queryKey: ["agent-commands", workspaceId] });
    },
    onError: (error) => {
      setMessage(error instanceof ApiClientError ? error.message : "Không thể xóa slash command.");
    },
  });

  const commands = commandsQuery.data ?? [];

  return (
    <section className="panel" data-testid="agent-commands-section">
      <h3 className="panel__title">Slash Commands (/lệnh)</h3>
      <p className="muted">
        Hỗ trợ biến <span className="mono">$ARGUMENTS</span>, <span className="mono">$1</span>,{" "}
        <span className="mono">$2</span> hoặc <span className="mono">{"{{args}}"}</span> khi gọi
        trong khung soạn thảo Chat.
      </p>
      <div className="table-wrap">
        <table>
          <thead>
            <tr>
              <th>Lệnh</th>
              <th>Mô tả</th>
              <th>Loại</th>
              <th />
            </tr>
          </thead>
          <tbody>
            {commands.map((cmd) => (
              <tr key={cmd.slug} data-testid={`command-row-${cmd.slug}`}>
                <td className="mono">/{cmd.slug}</td>
                <td>{cmd.description}</td>
                <td>
                  <span className="badge">{cmd.is_system ? "Hệ thống" : "Tùy chỉnh"}</span>
                </td>
                <td>
                  {canManage && !cmd.is_system && cmd.command_id ? (
                    <button
                      type="button"
                      data-variant="ghost"
                      data-testid={`delete-command-${cmd.slug}`}
                      onClick={() => deleteMutation.mutate(cmd.command_id!)}
                    >
                      Xóa
                    </button>
                  ) : null}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      {canManage ? (
        <div className="stack" style={{ gap: 8, marginTop: 14 }}>
          <strong>Tạo Custom Slash Command</strong>
          <div className="row" style={{ gap: 8, flexWrap: "wrap" }}>
            <input
              aria-label="Command slug"
              data-testid="new-command-slug"
              placeholder="Slug (vd: smoke-checkout)"
              value={slug}
              onChange={(event) => setSlug(event.target.value)}
            />
            <input
              aria-label="Mô tả command"
              data-testid="new-command-description"
              placeholder="Mô tả ngắn"
              value={description}
              onChange={(event) => setDescription(event.target.value)}
              style={{ flex: 1 }}
            />
          </div>
          <textarea
            aria-label="Template command"
            data-testid="new-command-template"
            rows={3}
            placeholder="Ví dụ: Hãy chạy kiểm thử smoke cho $ARGUMENTS và báo cáo kết quả Verify."
            value={templateMarkdown}
            onChange={(event) => setTemplateMarkdown(event.target.value)}
          />
          <div>
            <button
              type="button"
              data-variant="primary"
              data-testid="create-command-button"
              disabled={
                createMutation.isPending ||
                !slug.trim() ||
                !description.trim() ||
                !templateMarkdown.trim()
              }
              onClick={() => createMutation.mutate()}
            >
              Thêm Command
            </button>
          </div>
        </div>
      ) : null}

      {message ? (
        <p className="muted" data-testid="agent-commands-status" style={{ marginTop: 8 }}>
          {message}
        </p>
      ) : null}
    </section>
  );
}
