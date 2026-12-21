import { useQuery } from "@tanstack/react-query";
import { Link } from "@tanstack/react-router";

import { SiteSetup } from "./SiteSetup";
import { useApi } from "../../api/context";
import { LoadingView } from "../../components/States";

export function OverviewPage({ workspaceId }: { workspaceId: string }) {
  const api = useApi();
  const casesQuery = useQuery({
    queryKey: ["cases", workspaceId],
    queryFn: () => api.listCases(workspaceId),
  });
  const requirementsQuery = useQuery({
    queryKey: ["requirements", workspaceId],
    queryFn: () => api.listRequirements(workspaceId),
  });
  const sourcesQuery = useQuery({
    queryKey: ["sources", workspaceId],
    queryFn: () => api.listSources(workspaceId),
  });
  const suitesQuery = useQuery({
    queryKey: ["suites", workspaceId],
    queryFn: () => api.listSuites(workspaceId),
  });
  const runsQuery = useQuery({
    queryKey: ["runs", workspaceId, "overview-recent"],
    queryFn: () => api.listRuns(workspaceId, { limit: "5" }),
  });

  if (
    casesQuery.isLoading ||
    requirementsQuery.isLoading ||
    sourcesQuery.isLoading ||
    suitesQuery.isLoading
  ) {
    return <LoadingView label="Đang tải tổng quan" />;
  }

  const counts = [
    {
      label: "Ca kiểm thử",
      value: casesQuery.data?.length ?? 0,
      to: "/w/$workspaceId/cases" as const,
    },
    {
      label: "Yêu cầu",
      value: requirementsQuery.data?.length ?? 0,
      to: "/w/$workspaceId/requirements" as const,
    },
    { label: "Bộ ca", value: suitesQuery.data?.length ?? 0, to: "/w/$workspaceId/suites" as const },
    {
      label: "Nguồn tài liệu",
      value: sourcesQuery.data?.length ?? 0,
      to: "/w/$workspaceId/requirements" as const,
    },
  ];

  const recentRuns = runsQuery.data?.items ?? [];

  return (
    <div className="stack" style={{ gap: 16 }}>
      <SiteSetup key={workspaceId} workspaceId={workspaceId} />
      <section className="panel">
        <div className="page-header">
          <div>
            <h2 className="panel__title">Tổng quan workspace</h2>
            <p className="muted" style={{ margin: 0 }}>
              Dữ liệu lấy trực tiếp từ server theo quyền của bạn; giao diện không tự tính verdict
              hay trạng thái thay server.
            </p>
          </div>
          <div className="row">
            <Link to="/w/$workspaceId" params={{ workspaceId }} className="btn-ghost">
              Mở Chat
            </Link>
            <Link
              to="/w/$workspaceId/settings/$section"
              params={{ workspaceId, section: "providers" }}
              className="btn-ghost"
            >
              Cấu hình Providers
            </Link>
          </div>
        </div>
        <div className="kpi-grid">
          {counts.map((count) => (
            <Link key={count.label} to={count.to} params={{ workspaceId }} className="kpi-card">
              <span className="kpi-card__label">{count.label}</span>
              <span className="kpi-card__value mono">{count.value}</span>
            </Link>
          ))}
        </div>
      </section>

      <section className="panel">
        <div className="page-header">
          <h3 className="panel__title">Lượt chạy gần đây</h3>
          <Link to="/w/$workspaceId/runs" params={{ workspaceId }} className="oc-action-link">
            Xem tất cả →
          </Link>
        </div>
        {recentRuns.length === 0 ? (
          <p className="muted" style={{ margin: 0 }}>
            Chưa có lượt chạy nào trong workspace. Bắt đầu từ Chat hoặc trang Ca kiểm thử.
          </p>
        ) : (
          <div className="table-wrap">
            <table>
              <thead>
                <tr>
                  <th>Run</th>
                  <th>Trạng thái</th>
                  <th>Verdict</th>
                  <th>Policy</th>
                  <th />
                </tr>
              </thead>
              <tbody>
                {recentRuns.map((run) => (
                  <tr key={run.run_id}>
                    <td className="mono">{run.run_id.slice(0, 8)}</td>
                    <td>
                      <span className="badge">{run.status}</span>
                    </td>
                    <td>
                      {run.verdict ? (
                        <span
                          className={`badge ${run.verdict === "passed" ? "badge--passed" : run.verdict === "failed" ? "badge--danger" : "badge--warning"}`}
                        >
                          {run.verdict}
                        </span>
                      ) : (
                        "Chưa có"
                      )}
                    </td>
                    <td className="mono">{run.policy ?? "Chưa có"}</td>
                    <td style={{ textAlign: "right" }}>
                      <div className="oc-table-actions">
                        <Link
                          to="/w/$workspaceId/live/$runId"
                          params={{ workspaceId, runId: run.run_id }}
                          className="oc-table-action"
                        >
                          Trực tiếp
                        </Link>
                        <Link
                          to="/w/$workspaceId/runs/$runId"
                          params={{ workspaceId, runId: run.run_id }}
                          className="oc-table-action"
                        >
                          Chi tiết
                        </Link>
                      </div>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </section>
    </div>
  );
}
