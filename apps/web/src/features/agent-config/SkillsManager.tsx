import { useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";

import { ApiClientError } from "../../api/client";
import { useApi } from "../../api/context";

export function SkillsManager({
  workspaceId,
  canManage,
}: {
  workspaceId: string;
  canManage: boolean;
}) {
  const api = useApi();
  const queryClient = useQueryClient();

  const skillsQuery = useQuery({
    queryKey: ["agent-skills", workspaceId],
    queryFn: () => api.listAgentSkills(workspaceId),
  });

  const [slug, setSlug] = useState("");
  const [name, setName] = useState("");
  const [description, setDescription] = useState("");
  const [bodyMarkdown, setBodyMarkdown] = useState("");
  const [importMarkdown, setImportMarkdown] = useState("");
  const [exportedText, setExportedText] = useState<string | null>(null);
  const [message, setMessage] = useState<string | null>(null);

  const createMutation = useMutation({
    mutationFn: () =>
      api.createAgentSkill(workspaceId, {
        slug: slug.trim(),
        name: name.trim(),
        description: description.trim(),
        body_markdown: bodyMarkdown.trim(),
        enabled: true,
      }),
    onSuccess: async () => {
      setSlug("");
      setName("");
      setDescription("");
      setBodyMarkdown("");
      setMessage("Đã tạo Custom Skill mới.");
      await queryClient.invalidateQueries({ queryKey: ["agent-skills", workspaceId] });
    },
    onError: (error) => {
      setMessage(error instanceof ApiClientError ? error.message : "Không thể tạo skill.");
    },
  });

  const importMutation = useMutation({
    mutationFn: () => api.importAgentSkill(workspaceId, importMarkdown),
    onSuccess: async (skill) => {
      setImportMarkdown("");
      setMessage(`Đã nhập SKILL.md cho skill ${skill.slug}.`);
      await queryClient.invalidateQueries({ queryKey: ["agent-skills", workspaceId] });
    },
    onError: (error) => {
      setMessage(error instanceof ApiClientError ? error.message : "Không thể nhập SKILL.md.");
    },
  });

  const toggleMutation = useMutation({
    mutationFn: ({ skillId, enabled }: { skillId: string; enabled: boolean }) =>
      api.updateAgentSkill(workspaceId, skillId, { enabled }),
    onSuccess: async () => {
      await queryClient.invalidateQueries({ queryKey: ["agent-skills", workspaceId] });
    },
    onError: (error) => {
      setMessage(error instanceof ApiClientError ? error.message : "Không thể cập nhật skill.");
    },
  });

  const deleteMutation = useMutation({
    mutationFn: (skillId: string) => api.deleteAgentSkill(workspaceId, skillId),
    onSuccess: async () => {
      setMessage("Đã xóa Custom Skill.");
      await queryClient.invalidateQueries({ queryKey: ["agent-skills", workspaceId] });
    },
    onError: (error) => {
      setMessage(error instanceof ApiClientError ? error.message : "Không thể xóa skill.");
    },
  });

  const exportMutation = useMutation({
    mutationFn: (skillId: string) => api.exportAgentSkill(workspaceId, skillId),
    onSuccess: (res) => {
      setExportedText(res.skill_markdown);
    },
    onError: (error) => {
      setMessage(error instanceof ApiClientError ? error.message : "Không thể xuất SKILL.md.");
    },
  });

  const skills = skillsQuery.data ?? [];

  return (
    <section className="panel" data-testid="agent-skills-section">
      <h3 className="panel__title">QA Skills (Built-in & Custom SKILL.md)</h3>
      <p className="muted">
        Skills cung cấp quy trình kiểm thử chuyên biệt khi gọi bằng{" "}
        <span className="mono">@skill:&lt;slug&gt;</span> trong Chat.
      </p>
      <table>
        <thead>
          <tr>
            <th>Slug</th>
            <th>Tên</th>
            <th>Nguồn</th>
            <th>Trạng thái</th>
            <th />
          </tr>
        </thead>
        <tbody>
          {skills.map((skill) => (
            <tr key={skill.slug} data-testid={`skill-row-${skill.slug}`}>
              <td className="mono">{skill.slug}</td>
              <td>
                <div>{skill.name}</div>
                <div className="muted" style={{ fontSize: "0.8rem" }}>
                  {skill.description}
                </div>
              </td>
              <td>{skill.source === "builtin" ? "Hệ thống" : "Tùy chỉnh"}</td>
              <td>{skill.enabled ? "Đang bật" : "Đang tắt"}</td>
              <td>
                <div className="row" style={{ gap: 6 }}>
                  {skill.skill_id ? (
                    <button
                      type="button"
                      data-variant="ghost"
                      onClick={() => exportMutation.mutate(skill.skill_id!)}
                    >
                      Xuất SKILL.md
                    </button>
                  ) : null}
                  {canManage && skill.source === "custom" && skill.skill_id ? (
                    <>
                      <button
                        type="button"
                        data-variant="ghost"
                        onClick={() =>
                          toggleMutation.mutate({
                            skillId: skill.skill_id!,
                            enabled: !skill.enabled,
                          })
                        }
                      >
                        {skill.enabled ? "Tắt" : "Bật"}
                      </button>
                      <button
                        type="button"
                        data-variant="ghost"
                        data-testid={`delete-skill-${skill.slug}`}
                        onClick={() => deleteMutation.mutate(skill.skill_id!)}
                      >
                        Xóa
                      </button>
                    </>
                  ) : null}
                </div>
              </td>
            </tr>
          ))}
        </tbody>
      </table>

      {exportedText ? (
        <div className="stack" style={{ marginTop: 10 }}>
          <span className="muted">Nội dung SKILL.md đã xuất:</span>
          <pre data-testid="exported-skill-markdown" style={{ margin: 0, whiteSpace: "pre-wrap" }}>
            {exportedText}
          </pre>
        </div>
      ) : null}

      {canManage ? (
        <div className="stack" style={{ gap: 12, marginTop: 14 }}>
          <div className="stack" style={{ gap: 6 }}>
            <strong>Tạo Custom Skill mới</strong>
            <div className="row" style={{ gap: 8, flexWrap: "wrap" }}>
              <input
                aria-label="Skill slug"
                data-testid="new-skill-slug"
                placeholder="Slug (vd: checkout-audit)"
                value={slug}
                onChange={(event) => setSlug(event.target.value)}
              />
              <input
                aria-label="Tên skill"
                data-testid="new-skill-name"
                placeholder="Tên hiển thị"
                value={name}
                onChange={(event) => setName(event.target.value)}
              />
              <input
                aria-label="Mô tả skill"
                data-testid="new-skill-description"
                placeholder="Mô tả ngắn"
                value={description}
                onChange={(event) => setDescription(event.target.value)}
                style={{ flex: 1 }}
              />
            </div>
            <textarea
              aria-label="Nội dung hướng dẫn skill"
              data-testid="new-skill-body"
              rows={3}
              placeholder="Hướng dẫn chi tiết bằng Markdown..."
              value={bodyMarkdown}
              onChange={(event) => setBodyMarkdown(event.target.value)}
            />
            <div>
              <button
                type="button"
                data-variant="primary"
                data-testid="create-skill-button"
                disabled={
                  createMutation.isPending ||
                  !slug.trim() ||
                  !name.trim() ||
                  !description.trim() ||
                  !bodyMarkdown.trim()
                }
                onClick={() => createMutation.mutate()}
              >
                Thêm Skill
              </button>
            </div>
          </div>

          <div className="stack" style={{ gap: 6 }}>
            <strong>Nhập từ SKILL.md (frontmatter YAML + Markdown)</strong>
            <textarea
              aria-label="Nội dung SKILL.md để nhập"
              data-testid="import-skill-markdown"
              rows={4}
              placeholder={`---\nname: payment-check\ndescription: Kiểm tra luồng thanh toán\n---\n# Quy trình`}
              value={importMarkdown}
              onChange={(event) => setImportMarkdown(event.target.value)}
            />
            <div>
              <button
                type="button"
                data-testid="import-skill-button"
                disabled={importMutation.isPending || !importMarkdown.trim()}
                onClick={() => importMutation.mutate()}
              >
                Nhập SKILL.md
              </button>
            </div>
          </div>
        </div>
      ) : null}

      {message ? (
        <p className="muted" data-testid="agent-skills-status" style={{ marginTop: 8 }}>
          {message}
        </p>
      ) : null}
    </section>
  );
}
