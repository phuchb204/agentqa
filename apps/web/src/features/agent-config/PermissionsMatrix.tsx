import { useEffect, useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";

import { ApiClientError } from "../../api/client";
import { useApi } from "../../api/context";
import type { PermissionEffect } from "../../api/types";
import { SelectMenu } from "../../components/SelectMenu";

const DEFAULT_PATTERNS: Array<{ pattern: string; label: string; defaultEffect: PermissionEffect }> =
  [
    { pattern: "list_*", label: "Đọc danh sách tài nguyên QA (read-only)", defaultEffect: "allow" },
    { pattern: "get_*", label: "Xem chi tiết case / run / verdict", defaultEffect: "allow" },
    { pattern: "propose_*", label: "Đề xuất sửa đổi / tạo bản nháp", defaultEffect: "ask" },
    { pattern: "start_*", label: "Khởi chạy kiểm thử qua RunCoordinator", defaultEffect: "ask" },
    { pattern: "mcp.*", label: "Gọi công cụ từ Remote MCP Server", defaultEffect: "ask" },
  ];

export function PermissionsMatrix({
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

  const [rules, setRules] = useState<Record<string, PermissionEffect>>({});
  const [newPattern, setNewPattern] = useState("");
  const [newEffect, setNewEffect] = useState<PermissionEffect>("ask");
  const [message, setMessage] = useState<string | null>(null);

  useEffect(() => {
    const base: Record<string, PermissionEffect> = {};
    for (const item of DEFAULT_PATTERNS) {
      base[item.pattern] = item.defaultEffect;
    }
    if (settingsQuery.data?.permission_rules) {
      Object.assign(base, settingsQuery.data.permission_rules);
    }
    setRules(base);
  }, [settingsQuery.data]);

  const saveMutation = useMutation({
    mutationFn: () =>
      api.updateAgentSettings(workspaceId, {
        permission_rules: rules,
      }),
    onSuccess: async () => {
      setMessage("Đã lưu bảng Permissions Matrix cho workspace.");
      await queryClient.invalidateQueries({ queryKey: ["agent-settings", workspaceId] });
    },
    onError: (error) => {
      setMessage(
        error instanceof ApiClientError ? error.message : "Không thể lưu bảng phân quyền.",
      );
    },
  });

  function updateRule(pattern: string, effect: PermissionEffect) {
    setRules((prev) => ({ ...prev, [pattern]: effect }));
  }

  function addCustomPattern() {
    const clean = newPattern.trim();
    if (!clean) {
      return;
    }
    setRules((prev) => ({ ...prev, [clean]: newEffect }));
    setNewPattern("");
  }

  function removePattern(pattern: string) {
    setRules((prev) => {
      const next = { ...prev };
      delete next[pattern];
      return next;
    });
  }

  const labelByPattern = new Map(DEFAULT_PATTERNS.map((item) => [item.pattern, item.label]));
  const entries = Object.entries(rules);

  return (
    <section className="panel" data-testid="permissions-matrix-section">
      <h3 className="panel__title">Permissions Matrix (allow / ask / deny)</h3>
      <p className="muted">
        Quy tắc đánh giá theo mẫu tên công cụ (glob). Lưu ý: ở chế độ{" "}
        <span className="mono">Plan</span>, backend luôn chặn cứng mọi công cụ ghi, thực thi và MCP
        bất kể cấu hình tại đây.
      </p>

      <table>
        <thead>
          <tr>
            <th>Mẫu công cụ</th>
            <th>Mô tả</th>
            <th>Quyền</th>
            <th />
          </tr>
        </thead>
        <tbody>
          {entries.map(([pattern, effect]) => (
            <tr key={pattern} data-testid={`permission-row-${pattern}`}>
              <td className="mono">{pattern}</td>
              <td className="muted">{labelByPattern.get(pattern) ?? "Quy tắc tùy chỉnh"}</td>
              <td>
                <SelectMenu
                  ariaLabel={`Quyền cho ${pattern}`}
                  testId={`permission-select-${pattern}`}
                  disabled={!canManage}
                  value={effect}
                  options={[
                    { value: "allow", label: "allow (Tự động cho phép)", dotColor: "success" },
                    { value: "ask", label: "ask (Hỏi duyệt)", dotColor: "warning" },
                    { value: "deny", label: "deny (Chặn)", dotColor: "danger" },
                  ]}
                  onChange={(next) => updateRule(pattern, next as PermissionEffect)}
                />
              </td>
              <td>
                {canManage && !labelByPattern.has(pattern) ? (
                  <button type="button" data-variant="ghost" onClick={() => removePattern(pattern)}>
                    Xóa
                  </button>
                ) : null}
              </td>
            </tr>
          ))}
        </tbody>
      </table>

      {canManage ? (
        <div className="stack" style={{ gap: 10, marginTop: 12 }}>
          <div className="row" style={{ gap: 8, flexWrap: "wrap" }}>
            <input
              aria-label="Mẫu công cụ mới"
              data-testid="new-permission-pattern"
              placeholder="Mẫu mới (vd: mcp.jira.*)"
              value={newPattern}
              onChange={(event) => setNewPattern(event.target.value)}
            />
            <SelectMenu
              ariaLabel="Hiệu lực quy tắc mới"
              testId="new-permission-effect"
              value={newEffect}
              options={[
                { value: "allow", label: "allow", dotColor: "success" },
                { value: "ask", label: "ask", dotColor: "warning" },
                { value: "deny", label: "deny", dotColor: "danger" },
              ]}
              onChange={(next) => setNewEffect(next as PermissionEffect)}
            />
            <button
              type="button"
              data-testid="add-permission-pattern-button"
              disabled={!newPattern.trim()}
              onClick={addCustomPattern}
            >
              Thêm quy tắc
            </button>
          </div>
          <div>
            <button
              type="button"
              data-variant="primary"
              data-testid="save-permissions-matrix-button"
              disabled={saveMutation.isPending}
              onClick={() => saveMutation.mutate()}
            >
              Lưu Permissions Matrix
            </button>
          </div>
        </div>
      ) : null}

      {message ? (
        <p className="muted" data-testid="permissions-matrix-status" style={{ marginTop: 8 }}>
          {message}
        </p>
      ) : null}
    </section>
  );
}
