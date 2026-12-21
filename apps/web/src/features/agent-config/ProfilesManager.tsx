import { useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";

import { ApiClientError } from "../../api/client";
import { useApi } from "../../api/context";
import type { AgentBaseMode } from "../../api/types";
import { SelectMenu } from "../../components/SelectMenu";

export function ProfilesManager({
  workspaceId,
  canManage,
}: {
  workspaceId: string;
  canManage: boolean;
}) {
  const api = useApi();
  const queryClient = useQueryClient();

  const profilesQuery = useQuery({
    queryKey: ["agent-profiles", workspaceId],
    queryFn: () => api.listAgentProfiles(workspaceId),
  });
  const skillsQuery = useQuery({
    queryKey: ["agent-skills", workspaceId],
    queryFn: () => api.listAgentSkills(workspaceId),
  });

  const [slug, setSlug] = useState("");
  const [name, setName] = useState("");
  const [description, setDescription] = useState("");
  const [baseMode, setBaseMode] = useState<AgentBaseMode>("plan");
  const [systemPrompt, setSystemPrompt] = useState("");
  const [defaultSkills, setDefaultSkills] = useState<string[]>([]);
  const [message, setMessage] = useState<string | null>(null);

  const createMutation = useMutation({
    mutationFn: () =>
      api.createAgentProfile(workspaceId, {
        slug: slug.trim(),
        name: name.trim(),
        description: description.trim(),
        base_mode: baseMode,
        system_prompt: systemPrompt.trim(),
        default_skills: defaultSkills,
      }),
    onSuccess: async () => {
      setSlug("");
      setName("");
      setDescription("");
      setSystemPrompt("");
      setDefaultSkills([]);
      setMessage("Đã tạo Custom Agent Profile.");
      await queryClient.invalidateQueries({ queryKey: ["agent-profiles", workspaceId] });
    },
    onError: (error) => {
      setMessage(error instanceof ApiClientError ? error.message : "Không thể tạo profile.");
    },
  });

  const deleteMutation = useMutation({
    mutationFn: (profileId: string) => api.deleteAgentProfile(workspaceId, profileId),
    onSuccess: async () => {
      setMessage("Đã xóa Custom Agent Profile.");
      await queryClient.invalidateQueries({ queryKey: ["agent-profiles", workspaceId] });
    },
    onError: (error) => {
      setMessage(error instanceof ApiClientError ? error.message : "Không thể xóa profile.");
    },
  });

  const profiles = profilesQuery.data ?? [];
  const skills = skillsQuery.data ?? [];

  function toggleSkill(skillSlug: string) {
    setDefaultSkills((prev) =>
      prev.includes(skillSlug) ? prev.filter((item) => item !== skillSlug) : [...prev, skillSlug],
    );
  }

  return (
    <section className="panel" data-testid="agent-profiles-section">
      <h3 className="panel__title">Agent Profiles (Build / Plan / Triage / Author & Custom)</h3>
      <p className="muted">
        Mỗi Profile quy định chế độ gốc (Build hoặc Plan chỉ đọc), system prompt riêng và bộ Skills
        kích hoạt sẵn.
      </p>
      <table>
        <thead>
          <tr>
            <th>Slug</th>
            <th>Tên</th>
            <th>Chế độ</th>
            <th>Skills mặc định</th>
            <th />
          </tr>
        </thead>
        <tbody>
          {profiles.map((profile) => (
            <tr key={profile.slug} data-testid={`profile-row-${profile.slug}`}>
              <td className="mono">{profile.slug}</td>
              <td>
                <div>{profile.name}</div>
                <div className="muted" style={{ fontSize: "0.8rem" }}>
                  {profile.description}
                </div>
              </td>
              <td>{profile.base_mode}</td>
              <td className="mono">{profile.default_skills.join(", ") || "Chưa chọn"}</td>
              <td>
                {canManage && !profile.is_builtin && profile.profile_id ? (
                  <button
                    type="button"
                    data-variant="ghost"
                    data-testid={`delete-profile-${profile.slug}`}
                    onClick={() => deleteMutation.mutate(profile.profile_id!)}
                  >
                    Xóa
                  </button>
                ) : (
                  <span className="muted">{profile.is_builtin ? "Mặc định" : ""}</span>
                )}
              </td>
            </tr>
          ))}
        </tbody>
      </table>

      {canManage ? (
        <div className="stack" style={{ gap: 8, marginTop: 14 }}>
          <strong>Tạo Custom Profile</strong>
          <div className="row" style={{ gap: 8, flexWrap: "wrap" }}>
            <input
              aria-label="Profile slug"
              data-testid="new-profile-slug"
              placeholder="Slug (vd: release-gate)"
              value={slug}
              onChange={(event) => setSlug(event.target.value)}
            />
            <input
              aria-label="Tên profile"
              data-testid="new-profile-name"
              placeholder="Tên hiển thị"
              value={name}
              onChange={(event) => setName(event.target.value)}
            />
            <SelectMenu
              ariaLabel="Chế độ gốc profile"
              testId="new-profile-mode"
              value={baseMode}
              options={[
                { value: "plan", label: "Plan (chỉ đọc)", dotColor: "plan" },
                { value: "build", label: "Build (đọc + ghi + chạy)", dotColor: "build" },
              ]}
              onChange={(next) => setBaseMode(next as AgentBaseMode)}
            />
          </div>
          <input
            aria-label="Mô tả profile"
            data-testid="new-profile-description"
            placeholder="Mô tả mục đích profile"
            value={description}
            onChange={(event) => setDescription(event.target.value)}
          />
          <textarea
            aria-label="System prompt profile"
            data-testid="new-profile-prompt"
            rows={3}
            placeholder="System prompt bổ sung cho profile này..."
            value={systemPrompt}
            onChange={(event) => setSystemPrompt(event.target.value)}
          />
          {skills.length > 0 ? (
            <div className="row" style={{ gap: 8, flexWrap: "wrap" }}>
              <span className="muted">Skills mặc định:</span>
              {skills.map((s) => (
                <label key={s.slug} className="row" style={{ gap: 4 }}>
                  <input
                    type="checkbox"
                    checked={defaultSkills.includes(s.slug)}
                    onChange={() => toggleSkill(s.slug)}
                  />
                  <span className="mono">{s.slug}</span>
                </label>
              ))}
            </div>
          ) : null}
          <div>
            <button
              type="button"
              data-variant="primary"
              data-testid="create-profile-button"
              disabled={createMutation.isPending || !slug.trim() || !name.trim()}
              onClick={() => createMutation.mutate()}
            >
              Thêm Profile
            </button>
          </div>
        </div>
      ) : null}

      {message ? (
        <p className="muted" data-testid="agent-profiles-status" style={{ marginTop: 8 }}>
          {message}
        </p>
      ) : null}
    </section>
  );
}
