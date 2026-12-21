import { useMemo, useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Link } from "@tanstack/react-router";

import { useSubmissionLock } from "../../app/use-submission-lock";
import { useApi } from "../../api/context";
import type { ExperimentSlot } from "../../api/types";
import { EmptyView, ErrorView, LoadingView } from "../../components/States";
import { SelectMenu } from "../../components/SelectMenu";
import { SummaryHeader } from "../../components/SummaryHeader";

function formatRatio(value: number | null): string {
  return value === null ? "Chưa có" : value.toFixed(3);
}

const formatPercent = new Intl.NumberFormat("vi", {
  style: "percent",
  maximumFractionDigits: 1,
});

export function ExperimentsListPage({ workspaceId }: { workspaceId: string }) {
  const importLock = useSubmissionLock();
  const api = useApi();
  const queryClient = useQueryClient();
  const revisionsQuery = useQuery({
    queryKey: ["experiment-revisions", workspaceId],
    queryFn: () => api.listExperimentRevisions(workspaceId),
  });
  const presetsQuery = useQuery({
    queryKey: ["experiment-presets", workspaceId],
    queryFn: () => api.listExperimentPresets(workspaceId),
  });
  const [selectedPreset, setSelectedPreset] = useState("");
  const [importError, setImportError] = useState<string | null>(null);
  const importMutation = useMutation({
    onSettled: () => importLock.release(),
    mutationFn: (presetId: string) => api.importExperimentPreset(workspaceId, presetId),
    onSuccess: () => {
      setImportError(null);
      void queryClient.invalidateQueries({ queryKey: ["experiment-revisions", workspaceId] });
    },
    onError: (err: unknown) => {
      setImportError(err instanceof Error ? err.message : "Không thể nạp preset manifest");
    },
  });
  const executeMutation = useMutation({
    mutationFn: (revisionId: string) => api.executeExperimentRevision(workspaceId, revisionId),
    onSuccess: () => {
      void queryClient.invalidateQueries({ queryKey: ["experiment-revisions", workspaceId] });
    },
  });

  if (revisionsQuery.isLoading) {
    return <LoadingView label="Đang tải experiment revisions" />;
  }
  if (revisionsQuery.isError) {
    return (
      <ErrorView
        message="Không tải được experiment revisions"
        onRetry={() => void revisionsQuery.refetch()}
      />
    );
  }
  const items = revisionsQuery.data?.items ?? [];
  const presets = presetsQuery.data ?? [];
  const activePreset = selectedPreset || presets[0]?.preset_id || "";

  const presetImporter = (
    <section className="panel" data-testid="experiment-preset-importer">
      <div className="row" style={{ gap: 8, flexWrap: "wrap", alignItems: "center" }}>
        <strong>Nạp manifest RQ1 đến RQ3:</strong>
        <div style={{ minWidth: 260 }}>
          <SelectMenu
            ariaLabel="Chọn preset thực nghiệm"
            nativeAriaLabel="Chọn preset thực nghiệm"
            value={activePreset}
            options={presets.map((preset) => ({
              value: preset.preset_id,
              label: `${preset.research_question.toUpperCase()} ${preset.experiment_id} (${preset.arms} nhóm, ${preset.cases} ca)`,
            }))}
            onChange={(next) => setSelectedPreset(next)}
          />
        </div>
        <button
          type="button"
          data-variant="primary"
          disabled={!activePreset || importMutation.isPending}
          onClick={() => {
            if (importLock.acquire()) importMutation.mutate(activePreset);
          }}
        >
          {importMutation.isPending ? "Đang nạp…" : "Nạp manifest"}
        </button>
      </div>
      {importError ? (
        <p role="alert" className="text-danger" style={{ marginTop: 8, marginBottom: 0 }}>
          {importError}
        </p>
      ) : null}
    </section>
  );

  if (items.length === 0) {
    return (
      <div className="stack" data-testid="experiments-list">
        {presetImporter}
        <EmptyView
          title="Chưa có experiment revision"
          hint="Chọn một preset RQ1 đến RQ3 ở trên hoặc tạo manifest qua API/CLI."
        />
      </div>
    );
  }
  return (
    <div className="stack" data-testid="experiments-list">
      {presetImporter}
      <section className="panel">
        <h2 className="panel__title">Thực nghiệm nghiên cứu</h2>
        <table>
          <thead>
            <tr>
              <th>Experiment</th>
              <th>Revision</th>
              <th>Digest</th>
              <th />
            </tr>
          </thead>
          <tbody>
            {items.map((item) => (
              <tr key={item.revision_id}>
                <td>{item.logical_key}</td>
                <td>{item.revision_no}</td>
                <td>{item.content_digest.slice(0, 12)}…</td>
                <td className="row">
                  <Link
                    to="/w/$workspaceId/experiments/$revisionId"
                    params={{ workspaceId, revisionId: item.revision_id }}
                  >
                    Mở kết quả
                  </Link>
                  <button
                    type="button"
                    onClick={() => executeMutation.mutate(item.revision_id)}
                    disabled={executeMutation.isPending}
                  >
                    Chạy slots
                  </button>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
        {executeMutation.data ? (
          <p className="muted" data-testid="experiment-execute-summary">
            Lần chạy {executeMutation.data.attempt_no}: {executeMutation.data.completed} completed,{" "}
            {executeMutation.data.blocked} blocked, {executeMutation.data.errors} error
          </p>
        ) : null}
      </section>
    </div>
  );
}

export function ExperimentDetailPage({
  workspaceId,
  revisionId,
}: {
  workspaceId: string;
  revisionId: string;
}) {
  const api = useApi();
  const resultsQuery = useQuery({
    queryKey: ["experiment-results", workspaceId, revisionId],
    queryFn: () => api.getExperimentResults(workspaceId, revisionId),
  });
  const [armFilter, setArmFilter] = useState("all");
  const [statusFilter, setStatusFilter] = useState("all");
  const [caseFilter, setCaseFilter] = useState("all");
  const [selectedSlot, setSelectedSlot] = useState<ExperimentSlot | null>(null);

  const slots = useMemo(() => resultsQuery.data?.slots ?? [], [resultsQuery.data]);
  const arms = useMemo(() => Array.from(new Set(slots.map((slot) => slot.arm_id))).sort(), [slots]);
  const cases = useMemo(
    () => Array.from(new Set(slots.map((slot) => slot.case_key))).sort(),
    [slots],
  );
  const filtered = slots.filter(
    (slot) =>
      (armFilter === "all" || slot.arm_id === armFilter) &&
      (statusFilter === "all" || slot.status === statusFilter) &&
      (caseFilter === "all" || slot.case_key === caseFilter),
  );

  if (resultsQuery.isLoading) {
    return <LoadingView label="Đang tải kết quả thực nghiệm" />;
  }
  if (resultsQuery.isError) {
    return (
      <ErrorView
        message="Không tải được kết quả thực nghiệm"
        onRetry={() => void resultsQuery.refetch()}
      />
    );
  }
  const results = resultsQuery.data;
  if (!results) {
    return <EmptyView title="Chưa có kết quả" hint="Chạy slots trước khi xem kết quả." />;
  }
  const analysis = results.analysis;

  return (
    <div className="stack" data-testid="experiment-results">
      <section className="panel">
        <SummaryHeader
          title="Kết quả thực nghiệm"
          detail={
            <span data-testid="metric-definitions">
              Oracle success: {analysis.metric_definitions.oracle_task_success}
            </span>
          }
        >
          <span className="badge mono">Digest {results.content_digest.slice(0, 12)}…</span>
          <span className="badge mono">Seed {analysis.seeds.join(", ")}</span>
        </SummaryHeader>
        <table data-testid="arm-summary">
          <thead>
            <tr>
              <th>Arm</th>
              <th>Sản phẩm (pass rate)</th>
              <th>Oracle (lower…upper)</th>
              <th>Unscorable</th>
              <th>Gate/slots</th>
              <th>False pass</th>
              <th>False heal</th>
              <th>Wall time</th>
            </tr>
          </thead>
          <tbody>
            {Object.entries(analysis.arms).map(([armId, arm]) => (
              <tr key={armId}>
                <td>{armId}</td>
                <td>{formatRatio(arm.product_pass_rate)}</td>
                <td data-testid={`oracle-uncertainty-${armId}`}>
                  {formatRatio(arm.oracle.success_lower_bound)} …{" "}
                  {formatRatio(arm.oracle.success_upper_bound)}
                </td>
                <td>{arm.oracle.unscorable}</td>
                <td>
                  {arm.completed}/{arm.slots_total} (blocked {arm.blocked}, error {arm.errors})
                </td>
                <td>{arm.false_passes}</td>
                <td>{arm.healing.false_heals}</td>
                <td>{arm.usage.wall_time_seconds}s</td>
              </tr>
            ))}
          </tbody>
        </table>
      </section>

      <section className="panel" data-testid="confound-flags">
        <h3 className="panel__title">Cờ nhiễu cần đọc trước kết luận</h3>
        <ul>
          {Object.entries(analysis.arms).map(([armId, arm]) => (
            <li key={armId}>
              {armId}: alias chưa xác minh{" "}
              {arm.confounds.unverified_model_alias.length
                ? arm.confounds.unverified_model_alias.join(", ")
                : "Chưa có"}
              <br />
              Bộ nhớ đệm của nhà cung cấp: {arm.confounds.provider_cache_observed ? "có" : "không"}
              <br />
              Cách tính chi phí:{" "}
              {arm.confounds.cost_basis_mixed
                ? `trộn (${arm.confounds.cost_bases.join(", ")})`
                : (arm.confounds.cost_bases[0] ?? "Chưa có")}
            </li>
          ))}
        </ul>
        {analysis.comparisons.length > 0 ? (
          <table>
            <thead>
              <tr>
                <th>So sánh</th>
                <th>Cặp</th>
                <th>Chênh lệch (CI)</th>
                <th>Đủ hỗ trợ</th>
                <th>Non-inferiority</th>
              </tr>
            </thead>
            <tbody>
              {analysis.comparisons.map((comparison) => (
                <tr key={`${comparison.left}-${comparison.right}`}>
                  <td>
                    {comparison.left} vs {comparison.right}
                  </td>
                  <td>{comparison.pairs}</td>
                  <td>
                    {formatRatio(comparison.estimate)} ({formatRatio(comparison.lower)} …{" "}
                    {formatRatio(comparison.upper)})
                  </td>
                  <td>{comparison.sufficient_support ? "có" : "insufficient_support"}</td>
                  <td>
                    {comparison.non_inferiority_margin === undefined
                      ? "Chưa có"
                      : comparison.non_inferior === null
                        ? "chưa kết luận"
                        : comparison.non_inferior
                          ? "đạt"
                          : "không đạt"}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        ) : null}
      </section>

      <section className="panel" data-testid="experiment-charts">
        <h3 className="panel__title">Biểu đồ trực quan thực nghiệm</h3>
        <div className="experiment-charts">
          <div className="experiment-chart">
            <h4>Khoảng oracle và tỷ lệ đạt theo sản phẩm</h4>
            {analysis.charts.oracle_success.length === 0 ? (
              <p className="muted">Chưa có số liệu.</p>
            ) : (
              <dl className="experiment-chart__series">
                {analysis.charts.oracle_success.map(({ arm, lower, upper }) => {
                  const product = analysis.arms[arm]?.product_pass_rate ?? null;
                  const unscorable = analysis.arms[arm]?.oracle.unscorable ?? 0;
                  return (
                    <div className="experiment-chart__arm" key={arm}>
                      <dt className="mono">{arm}</dt>
                      <dd>
                        <span>Khoảng oracle</span>
                        <span className="experiment-chart__track" aria-hidden="true">
                          {lower !== null && upper !== null ? (
                            <span
                              className="experiment-chart__interval"
                              style={{ insetInline: `${lower * 100}% ${(1 - upper) * 100}%` }}
                            />
                          ) : null}
                        </span>
                        <strong>
                          {lower === null || upper === null
                            ? "Chưa có"
                            : `${formatPercent.format(lower)} đến ${formatPercent.format(upper)}`}
                        </strong>
                      </dd>
                      <dd>
                        <span>Sản phẩm</span>
                        <span className="experiment-chart__track" aria-hidden="true">
                          {product !== null ? (
                            <span
                              className="experiment-chart__product"
                              style={{ inlineSize: `${product * 100}%` }}
                            />
                          ) : null}
                        </span>
                        <strong>
                          {product === null ? "Chưa có" : formatPercent.format(product)}
                        </strong>
                      </dd>
                      {unscorable > 0 ? (
                        <dd className="muted">{unscorable} lượt không chấm được bằng oracle</dd>
                      ) : null}
                    </div>
                  );
                })}
              </dl>
            )}
          </div>
          <div>
            <h4 style={{ margin: "0 0 8px" }}>Phục hồi (Correct / Refusal / False Heal)</h4>
            <svg
              viewBox="0 0 360 180"
              width="100%"
              height="180"
              role="img"
              aria-label="Biểu đồ Healing Breakdown"
            >
              {Object.entries(analysis.arms).map(([armId, arm], idx) => {
                const y = 14 + idx * 32;
                const total = Math.max(
                  1,
                  arm.healing.correct_heals + arm.healing.refusals + arm.healing.false_heals,
                );
                const cW = (arm.healing.correct_heals / total) * 190;
                const rW = (arm.healing.refusals / total) * 190;
                const fW = (arm.healing.false_heals / total) * 190;
                return (
                  <g key={armId} transform={`translate(0, ${y})`}>
                    <text x="0" y="11" fontSize="10" fill="currentColor">
                      {armId.slice(0, 18)}
                    </text>
                    <rect x="130" y="2" width={cW} height="12" fill="#16a34a" />
                    <rect x={130 + cW} y="2" width={rW} height="12" fill="#f59e0b" />
                    <rect x={130 + cW + rW} y="2" width={fW} height="12" fill="#dc2626" />
                    <text x="355" y="11" fontSize="9" fill="currentColor" textAnchor="end">
                      {arm.healing.correct_heals}/{arm.healing.refusals}/{arm.healing.false_heals}
                    </text>
                  </g>
                );
              })}
            </svg>
          </div>
        </div>
      </section>

      <section className="panel" data-testid="slot-filters">
        <h3 className="panel__title">Slots</h3>
        <div className="row">
          <div className="stack" style={{ minWidth: 160 }}>
            <span>Arm</span>
            <SelectMenu
              ariaLabel="Lọc arm"
              nativeAriaLabel="Lọc arm"
              value={armFilter}
              options={[
                { value: "all", label: "Tất cả" },
                ...arms.map((arm) => ({ value: arm, label: arm })),
              ]}
              onChange={(next) => setArmFilter(next)}
            />
          </div>
          <div className="stack" style={{ minWidth: 150 }}>
            <span>Trạng thái</span>
            <SelectMenu
              ariaLabel="Lọc trạng thái"
              value={statusFilter}
              options={[
                { value: "all", label: "Tất cả" },
                ...["completed", "blocked", "error", "scheduled", "running"].map((status) => ({
                  value: status,
                  label: status,
                })),
              ]}
              onChange={(next) => setStatusFilter(next)}
            />
          </div>
          <div className="stack" style={{ minWidth: 150 }}>
            <span>Ca</span>
            <SelectMenu
              ariaLabel="Lọc ca"
              value={caseFilter}
              options={[
                { value: "all", label: "Tất cả" },
                ...cases.map((caseKey) => ({
                  value: caseKey,
                  label: caseKey,
                })),
              ]}
              onChange={(next) => setCaseFilter(next)}
            />
          </div>
        </div>
        <table data-testid="slot-table">
          <thead>
            <tr>
              <th>Slot</th>
              <th>Arm</th>
              <th>Ca</th>
              <th>Variant</th>
              <th>Rep</th>
              <th>Lần</th>
              <th>Trạng thái</th>
              <th>Lý do</th>
            </tr>
          </thead>
          <tbody>
            {filtered.map((slot) => (
              <tr
                key={`${slot.slot_key}-${slot.attempt_no}`}
                onClick={() => setSelectedSlot(slot)}
                style={{ cursor: "pointer" }}
              >
                <td>{slot.slot_key.slice(-12)}</td>
                <td>{slot.arm_id}</td>
                <td>{slot.case_key}</td>
                <td>{slot.variant_token ?? "Chưa có"}</td>
                <td>{slot.repetition}</td>
                <td>{slot.attempt_no}</td>
                <td>{slot.status}</td>
                <td>{slot.blocked_reason ?? "Chưa có"}</td>
              </tr>
            ))}
          </tbody>
        </table>
        {selectedSlot ? (
          <div className="panel" data-testid="slot-detail">
            <h4 className="panel__title">Chi tiết slot</h4>
            <p>
              Sản phẩm:{" "}
              {String(
                (selectedSlot.payload.product as { verdict?: string } | undefined)?.verdict ??
                  "Chưa có",
              )}{" "}
              <br />
              Oracle:{" "}
              {String(
                (selectedSlot.payload.oracle as { task_outcome?: string } | undefined)
                  ?.task_outcome ?? "Chưa có",
              )}{" "}
              <br />
              Gate:{" "}
              {String(
                (selectedSlot.payload.gate as { result?: string } | undefined)?.result ?? "Chưa có",
              )}
            </p>
            <p className="muted">
              Tách biệt product/oracle/gate; unscorable không quy thành correct. Blocked hợp lệ vẫn
              thuộc denominator task-success.
            </p>
          </div>
        ) : null}
      </section>
    </div>
  );
}
