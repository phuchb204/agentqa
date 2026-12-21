import { useEffect, useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { useSearch } from "@tanstack/react-router";

import { useApi } from "../../api/context";
import { EmptyView, ErrorView, LoadingView } from "../../components/States";
import { SelectMenu } from "../../components/SelectMenu";
import { formatCost } from "../live/money";

export function ComparePage({ workspaceId }: { workspaceId: string }) {
  const api = useApi();
  const search = useSearch({ strict: false }) as { run_a?: string; run_b?: string };
  const [runA, setRunA] = useState(search.run_a ?? "");
  const [runB, setRunB] = useState(search.run_b ?? "");

  const runsQuery = useQuery({
    queryKey: ["runs", workspaceId, "compare-picker"],
    queryFn: () => api.listRuns(workspaceId, { limit: "50" }),
  });

  useEffect(() => {
    if (!runsQuery.data) {
      return;
    }
    const ids = runsQuery.data.items.map((item) => item.run_id);
    if (runA === "" && ids.length > 0) {
      setRunA(ids[0]);
    }
    if (runB === "" && ids.length > 1) {
      setRunB(ids[1]);
    }
  }, [runsQuery.data, runA, runB]);

  const comparisonQuery = useQuery({
    queryKey: ["comparison", workspaceId, runA, runB],
    queryFn: () => api.compareRuns(workspaceId, runA, runB),
    enabled: runA !== "" && runB !== "" && runA !== runB,
  });

  if (runsQuery.isLoading) {
    return <LoadingView label="Đang tải danh sách lượt chạy" />;
  }
  if (runsQuery.isError) {
    return (
      <ErrorView
        message="Không tải được danh sách lượt chạy"
        onRetry={() => void runsQuery.refetch()}
      />
    );
  }
  const items = runsQuery.data?.items ?? [];
  if (items.length < 2) {
    return (
      <EmptyView
        title="Cần ít nhất hai lượt chạy"
        hint="Chạy thêm một lượt để so sánh cấu hình và kết quả."
      />
    );
  }

  return (
    <div className="stack">
      <section className="panel">
        <h2 className="panel__title">So sánh lượt chạy</h2>
        <div className="row">
          <div className="stack" style={{ minWidth: 230 }}>
            <span className="muted" style={{ fontSize: "12px" }}>
              Run A
            </span>
            <SelectMenu
              ariaLabel="Chọn run A"
              value={runA}
              options={items.map((item) => ({
                value: item.run_id,
                label: `${item.run_id.slice(0, 8)} (${item.status}, ${item.verdict ?? "chưa có kết luận"})`,
              }))}
              onChange={(next) => setRunA(next)}
            />
          </div>
          <div className="stack" style={{ minWidth: 230 }}>
            <span className="muted" style={{ fontSize: "12px" }}>
              Run B
            </span>
            <SelectMenu
              ariaLabel="Chọn run B"
              value={runB}
              options={items.map((item) => ({
                value: item.run_id,
                label: `${item.run_id.slice(0, 8)} (${item.status}, ${item.verdict ?? "chưa có kết luận"})`,
              }))}
              onChange={(next) => setRunB(next)}
            />
          </div>
        </div>
        {runA !== "" && runA === runB ? (
          <p role="alert" className="text-danger" style={{ marginTop: 8, marginBottom: 0 }}>
            Hãy chọn hai lượt chạy khác nhau để so sánh.
          </p>
        ) : null}
      </section>

      {comparisonQuery.isLoading ? <LoadingView label="Đang so sánh" /> : null}
      {comparisonQuery.isError ? (
        <ErrorView
          message="Không so sánh được hai lượt chạy"
          onRetry={() => void comparisonQuery.refetch()}
        />
      ) : null}
      {comparisonQuery.data ? (
        <>
          <section className="panel">
            <h3 className="panel__title">Khác biệt cấu hình (kiểm tra trước khi đọc metrics)</h3>
            <div className="table-wrap">
              <table>
                <thead>
                  <tr>
                    <th>Trường</th>
                    <th>Run A</th>
                    <th>Run B</th>
                    <th>Khớp</th>
                  </tr>
                </thead>
                <tbody>
                  {comparisonQuery.data.config_diff.map((entry) => (
                    <tr key={entry.field}>
                      <td className="mono">{entry.field}</td>
                      <td className="mono break-cell">{JSON.stringify(entry.a)}</td>
                      <td className="mono break-cell">{JSON.stringify(entry.b)}</td>
                      <td>
                        {entry.equal ? (
                          <span className="badge badge--passed">khớp</span>
                        ) : (
                          <span className="badge badge--warning">khác</span>
                        )}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </section>

          <section className="panel">
            <h3 className="panel__title">Metrics</h3>
            <div className="table-wrap">
              <table>
                <thead>
                  <tr>
                    <th>Run</th>
                    <th>Verdict</th>
                    <th>Gate</th>
                    <th>Usage</th>
                    <th>Chi phí</th>
                  </tr>
                </thead>
                <tbody>
                  {(["a", "b"] as const).map((side) => {
                    const metric = comparisonQuery.data.metrics[side];
                    return (
                      <tr key={side}>
                        <td className="mono">
                          {side === "a" ? runA.slice(0, 8) : runB.slice(0, 8)}
                        </td>
                        <td>{metric.verdict ?? "Chưa có"}</td>
                        <td>{metric.gate ?? "Chưa có"}</td>
                        <td>
                          {metric.usage_state === "unknown"
                            ? "Không có dữ liệu usage"
                            : `${metric.usage_input_tokens} / ${metric.usage_output_tokens}`}
                        </td>
                        <td>
                          {formatCost(metric.cost_state, metric.cost_total, metric.cost_currency)}
                        </td>
                      </tr>
                    );
                  })}
                </tbody>
              </table>
            </div>
          </section>

          <section className="panel">
            <h3 className="panel__title">Alignment theo checkpoint (không theo step index)</h3>
            {comparisonQuery.data.alignment.map((entry) => (
              <div key={entry.logical_key} className="stack">
                <h4>
                  {entry.logical_key}{" "}
                  {entry.aligned ? (
                    <span className="badge">
                      {entry.a_status ?? "Chưa có"} so với {entry.b_status ?? "Chưa có"}
                    </span>
                  ) : (
                    <span className="badge badge--danger">Không có bước tương ứng</span>
                  )}
                </h4>
                {entry.assertions.length > 0 ? (
                  <div className="table-wrap">
                    <table>
                      <thead>
                        <tr>
                          <th>Checkpoint</th>
                          <th>Assertion</th>
                          <th>Aligned</th>
                          <th>A expected → observed</th>
                          <th>B expected → observed</th>
                        </tr>
                      </thead>
                      <tbody>
                        {entry.assertions.map((row) => (
                          <tr key={`${row.checkpoint_id}:${row.assertion_id}`}>
                            <td className="mono">{row.checkpoint_id}</td>
                            <td className="mono">{row.assertion_id}</td>
                            <td>{row.aligned ? "có" : "không"}</td>
                            <td className="break-cell">
                              {row.a_expected ?? "Chưa có"} → {row.a_observed ?? "Chưa có"}
                            </td>
                            <td className="break-cell">
                              {row.b_expected ?? "Chưa có"} → {row.b_observed ?? "Chưa có"}
                            </td>
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </div>
                ) : null}
              </div>
            ))}
          </section>
        </>
      ) : null}
    </div>
  );
}
