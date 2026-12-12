import { useEffect, useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";

import { ApiClientError } from "../../api/client";
import { useApi } from "../../api/context";
import { SelectMenu } from "../../components/SelectMenu";

export function InstructionsEditor({
  workspaceId,
  canManage,
}: {
  workspaceId: string;
  canManage: boolean;
}) {
  const api = useApi();
  const queryClient = useQueryClient();

  const settingsQuery = useQuery({
    queryKey: ["agent-settings", workspaceId],
    queryFn: () => api.getAgentSettings(workspaceId),
  });
  const profilesQuery = useQuery({
    queryKey: ["agent-profiles", workspaceId],
    queryFn: () => api.listAgentProfiles(workspaceId),
  });

  const [instructions, setInstructions] = useState("");
  const [defaultProfile, setDefaultProfile] = useState("build");
  const [compactionPct, setCompactionPct] = useState(80);
  const [statusMessage, setStatusMessage] = useState<string | null>(null);

  useEffect(() => {
    if (settingsQuery.data) {
      setInstructions(settingsQuery.data.instructions_markdown);
      setDefaultProfile(settingsQuery.data.default_profile_slug || "build");
      setCompactionPct(settingsQuery.data.compaction_threshold_pct);
    }
  }, [settingsQuery.data]);

  const saveMutation = useMutation({
    mutationFn: () =>
      api.updateAgentSettings(workspaceId, {
        instructions_markdown: instructions,
        default_profile_slug: defaultProfile,
        compaction_threshold_pct: compactionPct,
      }),
    onSuccess: async () => {
      setStatusMessage("Đã lưu Workspace Instructions và cấu hình mặc định.");
      await queryClient.invalidateQueries({ queryKey: ["agent-settings", workspaceId] });
    },
    onError: (error) => {
      setStatusMessage(
        error instanceof ApiClientError ? error.message : "Không thể lưu Workspace Instructions.",
      );
    },
  });

  const profiles = profilesQuery.data ?? [];

  return (
    <section className="panel" data-testid="agent-instructions-section">
      <h3 className="panel__title">Workspace Instructions & Mặc định</h3>
      <p className="muted">
        Hướng dẫn Markdown áp dụng cho mọi phiên chat trong workspace (tương đương quy ước dự án
        QA).
      </p>
      <div className="stack" style={{ gap: 10 }}>
        <label className="stack" style={{ gap: 4 }}>
          <span>Instructions (Markdown)</span>
          <textarea
            aria-label="Workspace Instructions"
            data-testid="agent-instructions-input"
            rows={5}
            disabled={!canManage}
            value={instructions}
            onChange={(event) => setInstructions(event.target.value)}
            placeholder="Ví dụ: Luôn xác minh qua RunCoordinator, ưu tiên kiểm tra luồng đăng nhập trước..."
          />
        </label>
        <div className="row" style={{ gap: 12, flexWrap: "wrap", alignItems: "flex-end" }}>
          <div className="stack" style={{ gap: 4, minWidth: 220 }}>
            <span>Profile mặc định</span>
            <SelectMenu
              ariaLabel="Profile mặc định"
              testId="agent-default-profile-select"
              disabled={!canManage}
              value={defaultProfile}
              options={
                profiles.length > 0
                  ? profiles.map((p) => ({
                      value: p.slug,
                      label: p.name,
                      badge: p.base_mode,
                      dotColor: p.base_mode === "plan" ? "plan" : "build",
                    }))
                  : [{ value: defaultProfile, label: defaultProfile }]
              }
              onChange={(next) => setDefaultProfile(next)}
            />
          </div>
          <label className="stack" style={{ gap: 4, width: 180 }}>
            <span>Ngưỡng nén tự động (%)</span>
            <input
              aria-label="Ngưỡng nén tự động"
              data-testid="agent-compaction-threshold-input"
              type="number"
              min={50}
              max={95}
              disabled={!canManage}
              value={compactionPct}
              onChange={(event) => setCompactionPct(Number(event.target.value))}
            />
          </label>
          {canManage ? (
            <button
              type="button"
              data-variant="primary"
              data-testid="save-agent-instructions-button"
              disabled={saveMutation.isPending}
              onClick={() => saveMutation.mutate()}
            >
              Lưu cấu hình
            </button>
          ) : null}
        </div>
        {statusMessage ? (
          <p className="muted" data-testid="agent-instructions-status">
            {statusMessage}
          </p>
        ) : null}
      </div>
    </section>
  );
}
