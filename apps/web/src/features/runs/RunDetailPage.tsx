import { useMutation, useQuery } from "@tanstack/react-query";
import { Link } from "@tanstack/react-router";
import { useState } from "react";

import { useApi } from "../../api/context";
import type { HealingRecord } from "../../api/types";
import { ErrorView, LoadingView } from "../../components/States";
import { SummaryHeader } from "../../components/SummaryHeader";
import { applyHealingPatch, summarizeDecision, summarizeTarget } from "./healing";
import { formatUsage, verdictLabel } from "../live/money";
import { RunCosts } from "../live/RunCosts";

export function RunDetailPage({ workspaceId, runId }: { workspaceId: string; runId: string }) {
  const api = useApi();
  const [applyState, setApplyState] = useState<{
    recordId: string;
    message: string;
    error?: string;
  } | null>(null);
  const detailQuery = useQuery({
    queryKey: ["run-detail", workspaceId, runId],
    queryFn: () => api.getRunDetail(workspaceId, runId),
  });
  const healingQuery = useQuery({
    queryKey: ["run-healing", workspaceId, runId],
    queryFn: () => api.listRunHealing(workspaceId, runId),
  });
  const reportsQuery = useQuery({
    queryKey: ["run-reports", workspaceId, runId],
    queryFn: () => api.listRunReports(workspaceId, runId),
  });
  const diagnosticsQuery = useQuery({
    queryKey: ["run-diagnostics", workspaceId, runId],
    queryFn: () => api.listRunDiagnostics(workspaceId, runId),
  });
  const reportMutation = useMutation({
    mutationFn: (format: string) => api.createRunReport(workspaceId, runId, format),
    onSuccess: () => void reportsQuery.refetch(),
  });
  const issuePackageMutation = useMutation({
    mutationFn: () => api.createIssuePackage(workspaceId, runId),
  });
  const diagnosticMutation = useMutation({
    mutationFn: () => api.createRunDiagnostic(workspaceId, runId),
    onSuccess: () => void diagnosticsQuery.refetch(),
  });
  const applyMutation = useMutation({
    mutationFn: async (record: HealingRecord) => {
      if (!record.case_id || !record.proposal?.proposed) {
        throw new Error("Bản ghi phục hồi thiếu case hoặc đề xuất locator");
      }
      const draft = await api.getDraft(workspaceId, record.case_id);
      let base = draft?.content ?? null;
      if (!base) {
        const revisions = await api.listCaseRevisions(workspaceId, record.case_id);
        base = revisions.length > 0 ? revisions[revisions.length - 1].content : null;
      }
      if (!base) {
        throw new Error("Không tìm thấy nội dung ca để tạo bản chỉnh sửa");
      }
      const patched = applyHealingPatch(base, record);
      if (!patched.applied) {
        throw new Error("Không tìm thấy node/assertion để áp dụng đề xuất");
      }
      return api.saveDraft(workspaceId, record.case_id, patched.content, draft?.edit_version ?? 0);
    },
    onSuccess: (_draft, record) =>
      setApplyState({
        recordId: record.record_id,
        message: "Đã lưu đề xuất vào bản chỉnh sửa (chưa promote).",
      }),
    onError: (error, record) =>
      setApplyState({
        recordId: record.record_id,
        message: "",
        error: error instanceof Error ? error.message : "Không lưu được bản chỉnh sửa",
      }),
  });

  if (detailQuery.isLoading) {
    return <LoadingView label="Đang tải chi tiết lượt chạy" />;
  }
  if (detailQuery.isError || !detailQuery.data) {
    return (
      <ErrorView
        message="Không tải được chi tiết lượt chạy"
        onRetry={() => void detailQuery.refetch()}
      />
    );
  }
  const detail = detailQuery.data;
  const assertions = detail.executions.flatMap((execution) =>
    execution.assertions.map((assertion) => ({ ...assertion, execution })),
  );
  const evidenceAssertions = assertions.filter((assertion) => {
    const evidence = assertion.proof.evidence;
    return evidence !== undefined && evidence !== null && evidence !== "" && evidence !== "Chưa có";
  });
  const firstProblem = assertions.find(
    (assertion) => assertion.result === "failed" || assertion.result === "error",
  );
  const evidenceIssues = detail.artifacts.filter((artifact) => artifact.state !== "available");

  return (
    <div className="stack">
      <section className="panel">
        <SummaryHeader
          title={
            <>
              Kết luận lượt chạy{" "}
              <span className="summary-header__id mono">{runId.slice(0, 8)}</span>
            </>
          }
          actions={
            <Link
              to="/w/$workspaceId/live/$runId"
              params={{ workspaceId, runId }}
              className="oc-action-link"
            >
              Mở trình duyệt trực tiếp →
            </Link>
          }
          detail={
            <>
              Số kiểm chứng có bằng chứng: {evidenceAssertions.length}
              <br />
              Thiếu, đã che hoặc hết hạn: {evidenceIssues.length}
            </>
          }
        >
          <span
            className={`badge${detail.verdict === "passed" ? " badge--passed" : detail.verdict === "failed" ? " badge--danger" : " badge--provisional"}`}
          >
            {verdictLabel(detail.verdict, detail.terminal)}
          </span>
          <span className="badge">
            {detail.status === "succeeded" ? "Đã hoàn tất" : detail.status}
          </span>
          <span className="badge">Cổng kiểm tra: {detail.gate ?? "chưa có"}</span>
          {detail.annotations.map((annotation) => (
            <span key={annotation} className="badge badge--warning">
              {annotation}
            </span>
          ))}
        </SummaryHeader>
      </section>

      {firstProblem ? (
        <section className="panel" role="alert">
          <h3 className="panel__title">
            Vấn đề đầu tiên có căn cứ: {firstProblem.execution.logical_key} /{" "}
            {firstProblem.checkpoint_id} / {firstProblem.assertion_id}
          </h3>
          <table>
            <tbody>
              <tr>
                <th>Kỳ vọng</th>
                <td>{String(firstProblem.proof.expected ?? "Chưa có")}</td>
              </tr>
              <tr>
                <th>Quan sát</th>
                <td>{String(firstProblem.proof.observed ?? "Chưa có")}</td>
              </tr>
              <tr>
                <th>Bằng chứng</th>
                <td>
                  {String(firstProblem.proof.evidence ?? "Chưa có")}
                  {detail.artifacts.length > 0 ? (
                    <>
                      {" "}
                      <a
                        href={api.artifactContentUrl(workspaceId, detail.artifacts[0].artifact_id)}
                        target="_blank"
                        rel="noreferrer"
                      >
                        Mở tệp bằng chứng của lượt chạy
                      </a>
                    </>
                  ) : (
                    " (không có tệp bằng chứng)"
                  )}
                </td>
              </tr>
              <tr>
                <th>Lý do</th>
                <td>{String(firstProblem.proof.reason ?? "Chưa có")}</td>
              </tr>
            </tbody>
          </table>
        </section>
      ) : null}

      {(healingQuery.data?.length ?? 0) > 0 ? (
        <section className="panel" data-testid="healing-section">
          <h3 className="panel__title">Phục hồi ({healingQuery.data?.length})</h3>
          <p className="muted">
            So sánh cách định vị trong ca kiểm thử với phần tử hệ thống tìm được. Bạn có thể tạo bản
            nháp từ đề xuất và xem lại trước khi chốt phiên bản mới.
          </p>
          {(healingQuery.data ?? []).map((record) => {
            const original = summarizeTarget(record.original_target);
            const actual = summarizeTarget(record.actual_target);
            const decision = summarizeDecision(record.ranking);
            return (
              <div key={record.record_id} className="stack" data-testid="healing-record">
                <div className="row">
                  <span
                    className={`badge${record.decision === "recovered" ? " badge--warning" : " badge--danger"}`}
                  >
                    {record.decision === "recovered" ? "Đã phục hồi" : "Từ chối phục hồi"}
                  </span>
                  <span className="badge">
                    {record.actor === "evidence" ? "bằng chứng" : "hành động"}
                  </span>
                  <strong>{record.node_id}</strong>
                  {record.source_run_id ? (
                    <Link
                      to="/w/$workspaceId/runs/$runId"
                      params={{ workspaceId, runId: record.source_run_id }}
                      className="oc-table-action"
                    >
                      Lượt chạy nguồn
                    </Link>
                  ) : null}
                </div>
                <table>
                  <tbody>
                    <tr>
                      <th>Mục tiêu ban đầu</th>
                      <td>
                        {original.label}
                        {original.entityScope ? ` trong ${original.entityScope}` : ""}
                      </td>
                    </tr>
                    {decision ? (
                      <>
                        <tr>
                          <th>Đối chiếu bằng quy tắc</th>
                          <td>{decision.rule}</td>
                        </tr>
                        <tr>
                          <th>Mô hình AI</th>
                          <td>{decision.model}</td>
                        </tr>
                        <tr>
                          <th>Lựa chọn của AI</th>
                          <td>
                            {decision.choice} · Độ tin cậy {decision.confidence} · Chênh lệch giữa
                            hai phương án đầu {decision.margin}
                          </td>
                        </tr>
                      </>
                    ) : null}
                    <tr>
                      <th>Phần tử tìm được</th>
                      <td>
                        {record.actual_target
                          ? `${actual.label}${actual.entityScope ? ` trong ${actual.entityScope}` : ""}`
                          : "Chưa có"}
                      </td>
                    </tr>
                    <tr>
                      <th>Kiểm tra bảo vệ</th>
                      <td>{record.guard_checks.join(", ") || "Chưa có"}</td>
                    </tr>
                    <tr>
                      <th>Điều kiện sau cùng</th>
                      <td>
                        {record.postconditions_ok === null
                          ? "Chưa có"
                          : record.postconditions_ok
                            ? "đạt"
                            : "không đạt"}
                      </td>
                    </tr>
                    {record.refusal_reason ? (
                      <tr>
                        <th>Lý do từ chối</th>
                        <td>{record.refusal_reason}</td>
                      </tr>
                    ) : null}
                    {record.proposal?.locator ? (
                      <tr>
                        <th>Locator đề xuất</th>
                        <td>
                          {record.proposal.locator.kind}:{record.proposal.locator.value}
                        </td>
                      </tr>
                    ) : null}
                  </tbody>
                </table>
                {record.decision === "recovered" && record.proposal && record.case_id ? (
                  <div className="row">
                    <button
                      type="button"
                      onClick={() => applyMutation.mutate(record)}
                      disabled={applyMutation.isPending}
                    >
                      Tạo bản chỉnh sửa với locator đề xuất
                    </button>
                    {applyState?.recordId === record.record_id ? (
                      <span className={applyState.error ? "form-error" : "muted"}>
                        {applyState.error ?? applyState.message}
                      </span>
                    ) : null}
                  </div>
                ) : null}
              </div>
            );
          })}
        </section>
      ) : null}

      <section className="panel">
        <h3 className="panel__title">Kiểm chứng</h3>
        {assertions.length === 0 ? (
          <p className="muted">Chưa có assertion result được lưu.</p>
        ) : (
          <table>
            <thead>
              <tr>
                <th>Ca</th>
                <th>Điểm kiểm tra</th>
                <th>Kiểm chứng</th>
                <th>Kết quả</th>
                <th>Kỳ vọng</th>
                <th>Quan sát</th>
                <th>Bằng chứng</th>
              </tr>
            </thead>
            <tbody>
              {assertions.map((assertion) => (
                <tr
                  key={`${assertion.execution.execution_id}:${assertion.checkpoint_id}:${assertion.assertion_id}`}
                >
                  <td>{assertion.execution.logical_key}</td>
                  <td>{assertion.checkpoint_id}</td>
                  <td>{assertion.assertion_id}</td>
                  <td>
                    <span
                      className={`badge${assertion.result === "failed" ? " badge--danger" : assertion.result === "passed" ? " badge--passed" : " badge--warning"}`}
                    >
                      {assertion.result}
                    </span>
                  </td>
                  <td>{String(assertion.proof.expected ?? "Chưa có")}</td>
                  <td>{String(assertion.proof.observed ?? "Chưa có")}</td>
                  <td>{String(assertion.proof.evidence ?? "Chưa có")}</td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </section>

      <section className="panel">
        <h3 className="panel__title">Bằng chứng và tệp</h3>
        {detail.artifacts.length === 0 ? (
          <p className="muted">Không có artifact cho lượt chạy này.</p>
        ) : (
          <table>
            <thead>
              <tr>
                <th>Loại</th>
                <th>Trạng thái</th>
                <th>Định dạng</th>
                <th>Đã che</th>
                <th>Ghi chú</th>
                <th />
              </tr>
            </thead>
            <tbody>
              {detail.artifacts.map((artifact) => (
                <tr key={artifact.artifact_id}>
                  <td>{artifact.kind}</td>
                  <td>{artifact.state}</td>
                  <td>{artifact.media_type ?? "Chưa có"}</td>
                  <td>{artifact.redacted ? "có" : "không"}</td>
                  <td>{artifact.unavailable_reason ?? "Chưa có"}</td>
                  <td>
                    {artifact.state === "available" ? (
                      <a
                        href={api.artifactContentUrl(workspaceId, artifact.artifact_id)}
                        target="_blank"
                        rel="noreferrer"
                      >
                        Tải
                      </a>
                    ) : (
                      <span className="muted">không khả dụng</span>
                    )}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </section>

      <section className="panel">
        <h3 className="panel__title">Mức dùng và chi phí</h3>
        <p>{formatUsage(detail.usage)}</p>
        <RunCosts usage={detail.usage} />
        {detail.usage.cost_breakdown?.some((item) => item.basis === "price_estimate") && (
          <p className="muted">
            Giá trị theo bảng giá là mức tham chiếu. Khi còn hạn mức Go, phí API có thể bằng 0 USD.
          </p>
        )}
      </section>

      <section className="panel">
        <h3 className="panel__title">Điều khiển</h3>
        <ul>
          {detail.controls.map((control) => (
            <li key={control.control_id}>
              {control.action} gửi lúc {control.requested_at.slice(11, 19)},{" "}
              {control.effective_at
                ? `có hiệu lực lúc ${control.effective_at.slice(11, 19)}`
                : "chưa có hiệu lực"}
            </li>
          ))}
          {detail.controls.length === 0 ? <li className="muted">Không có control nào.</li> : null}
        </ul>
      </section>

      <section className="panel" data-testid="reports-section">
        <h3 className="panel__title">Báo cáo và gói lỗi</h3>
        <p className="muted">
          Export dùng read model có version của server; gói lỗi chỉ tải về, hệ thống không tự gửi ra
          ngoài.
        </p>
        <div className="row">
          {["json", "csv", "jsonl", "html", "junit"].map((format) => (
            <button
              key={format}
              type="button"
              onClick={() => reportMutation.mutate(format)}
              disabled={!detail.terminal || reportMutation.isPending}
              title={!detail.terminal ? "Chỉ khả dụng sau khi lượt chạy kết thúc" : undefined}
            >
              Tạo báo cáo {format.toUpperCase()}
            </button>
          ))}
          <button
            type="button"
            onClick={() => issuePackageMutation.mutate()}
            disabled={!detail.terminal || issuePackageMutation.isPending}
            title={!detail.terminal ? "Chỉ khả dụng sau khi lượt chạy kết thúc" : undefined}
          >
            Tạo gói lỗi
          </button>
          <button
            type="button"
            onClick={() => diagnosticMutation.mutate()}
            disabled={!detail.terminal || diagnosticMutation.isPending}
            title={!detail.terminal ? "Chỉ khả dụng sau khi lượt chạy kết thúc" : undefined}
          >
            Tạo phân tích đề xuất
          </button>
        </div>
        {!detail.terminal ? (
          <p className="muted" style={{ fontSize: "12.5px" }}>
            Xuất báo cáo và gói lỗi sẽ mở khóa sau khi lượt chạy hoàn tất (trạng thái hiện tại:{" "}
            <span className="mono">{detail.status}</span>).
          </p>
        ) : null}
        {(reportsQuery.data ?? []).length > 0 ? (
          <ul className="oc-revision-list">
            {(reportsQuery.data ?? []).map((report) => (
              <li key={report.report_id} className="oc-revision-row">
                <a
                  href={api.reportContentUrl(workspaceId, report.report_id)}
                  target="_blank"
                  rel="noreferrer"
                  className="oc-table-link mono"
                >
                  {report.format.toUpperCase()} có mã kiểm tra{" "}
                  {report.digest?.slice(0, 12) ?? "Chưa có"}
                </a>
              </li>
            ))}
          </ul>
        ) : (
          <p className="muted">Chưa có báo cáo nào được tạo.</p>
        )}
        {issuePackageMutation.data ? (
          <div className="stack">
            <p className="muted">
              Gói lỗi có provenance và bản xem trước redacted; tải về để chia sẻ thủ công.
            </p>
            <pre data-testid="issue-package-preview">
              {JSON.stringify(issuePackageMutation.data.preview, null, 2)}
            </pre>
            <a
              href={api.issuePackageContentUrl(workspaceId, issuePackageMutation.data.package_id)}
              target="_blank"
              rel="noreferrer"
              className="oc-action-link"
            >
              Tải gói lỗi
            </a>
          </div>
        ) : null}
        {(diagnosticsQuery.data ?? []).length > 0 ? (
          <div className="stack" data-testid="diagnostics-list">
            {(diagnosticsQuery.data ?? []).map((diagnostic) => (
              <div key={diagnostic.diagnostic_id}>
                <span className="badge badge--warning">{diagnostic.label}</span>{" "}
                <span className="muted">
                  {diagnostic.state} (độ tin cậy {diagnostic.confidence ?? "chưa rõ"})
                </span>
                <p>{diagnostic.explanation ?? "Chưa có"}</p>
                <p className="muted">
                  Không thay kết luận cuối; đây là đề xuất có bằng chứng tham chiếu.
                </p>
              </div>
            ))}
          </div>
        ) : null}
      </section>

      <section className="panel">
        <Link
          to="/w/$workspaceId/compare"
          params={{ workspaceId }}
          search={{ run_a: runId, run_b: "" }}
          className="oc-action-link"
        >
          So sánh lượt chạy này →
        </Link>
      </section>
    </div>
  );
}
