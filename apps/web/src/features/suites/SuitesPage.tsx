import { chooseSite, loadRunPolicy, loadSites, saveRunPolicy, siteKey } from "../workspace/sites";
import { useEffect, useMemo, useState } from "react";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import { Link } from "@tanstack/react-router";

import { ApiClientError } from "../../api/client";
import { useApi } from "../../api/context";
import type { BindResult, SubmitRunResult } from "../../api/types";
import { LayersIcon } from "../../components/Icons";
import { EmptyView, ErrorView, LoadingView } from "../../components/States";
import { SelectMenu } from "../../components/SelectMenu";
import { canEditCases, canManageSettings, canRunCases } from "../../app/permissions";
import { useWorkspaceRole } from "../../app/use-role";
import { SchedulePanel } from "./SchedulePanel";

function errorMessage(error: unknown): string {
  return error instanceof ApiClientError ? error.message : "Thao tác thất bại";
}

interface CaseRef {
  logical_key: string;
  revision_no: number;
}

export function SuitesPage({ workspaceId, suiteId }: { workspaceId: string; suiteId?: string }) {
  const api = useApi();
  const queryClient = useQueryClient();
  const role = useWorkspaceRole(workspaceId);
  const canEdit = canEditCases(role);
  const canManage = canManageSettings(role);
  const canRun = canRunCases(role);

  const suitesQuery = useQuery({
    queryKey: ["suites", workspaceId],
    queryFn: () => api.listSuites(workspaceId),
  });
  const casesQuery = useQuery({
    queryKey: ["cases", workspaceId],
    queryFn: () => api.listCases(workspaceId),
  });
  const datasetsQuery = useQuery({
    queryKey: ["datasets", workspaceId],
    queryFn: () => api.listDatasets(workspaceId),
  });
  const fixturesQuery = useQuery({
    queryKey: ["fixtures", workspaceId],
    queryFn: () => api.listFixtures(workspaceId),
  });
  const revisionsQuery = useQuery({
    queryKey: ["suite-revisions", workspaceId, suiteId],
    queryFn: () => api.listSuiteRevisions(workspaceId, suiteId as string),
    enabled: Boolean(suiteId),
  });

  const [caseRefs, setCaseRefs] = useState<CaseRef[]>([]);
  const [datasetRef, setDatasetRef] = useState("");
  const [fixtureRefs, setFixtureRefs] = useState("");
  const [message, setMessage] = useState<string | null>(null);
  const [bind, setBind] = useState<BindResult | null>(null);
  const [environments, setEnvironments] = useState<{ id: string; label: string }[]>([]);
  const [selectedEnvironment, setSelectedEnvironment] = useState("");
  const [selectedPolicy, setSelectedPolicy] = useState(() =>
    loadRunPolicy(workspaceId, suiteId ?? "suite"),
  );
  const [suiteRun, setSuiteRun] = useState<SubmitRunResult | null>(null);
  const [datasetKey, setDatasetKey] = useState("");
  const [datasetRows, setDatasetRows] = useState('[\n  {"item_name": "Việc A"}\n]');
  const [datasetMessage, setDatasetMessage] = useState<string | null>(null);

  const latestRevision =
    revisionsQuery.data?.filter((revision) => revision.lifecycle === "ready").at(-1) ?? null;
  const selectedCases = useMemo(() => casesQuery.data ?? [], [casesQuery.data]);
  const selectedDatasetId = datasetsQuery.data?.find((item) => item.logical_key === datasetRef)?.id;
  const datasetRevisionsQuery = useQuery({
    queryKey: ["dataset-revisions", workspaceId, selectedDatasetId],
    queryFn: () => api.listDatasetRevisions(workspaceId, selectedDatasetId as string),
    enabled: Boolean(selectedDatasetId),
  });

  useEffect(() => {
    if (!suiteId) {
      return;
    }
    void (async () => {
      try {
        const { options } = await loadSites(api, workspaceId);
        setEnvironments(options);
        setSelectedEnvironment((current) => chooseSite(options, workspaceId, current));
      } catch {
        setEnvironments([]);
        setSelectedEnvironment("");
      }
    })();
  }, [api, suiteId, workspaceId]);

  useEffect(() => {
    setSelectedPolicy(loadRunPolicy(workspaceId, suiteId ?? "suite"));
  }, [suiteId, workspaceId]);

  async function startSuiteRun() {
    if (!latestRevision) {
      return;
    }
    setMessage(null);
    try {
      const result = await api.submitRun(workspaceId, {
        suite_revision_id: latestRevision.revision_id,
        environment_revision_id: selectedEnvironment || null,
        policy: selectedPolicy,
      });
      setSuiteRun(result);
      await queryClient.invalidateQueries({ queryKey: ["runs", workspaceId] });
    } catch (error) {
      setMessage(errorMessage(error));
    }
  }

  async function createSuite(logicalKey: string) {
    setMessage(null);
    try {
      const created = await api.createSuite(workspaceId, logicalKey);
      await queryClient.invalidateQueries({ queryKey: ["suites", workspaceId] });
      return created;
    } catch (error) {
      setMessage(errorMessage(error));
      return null;
    }
  }

  async function saveRevision() {
    if (!suiteId) {
      return;
    }
    setMessage(null);
    try {
      await api.promoteSuiteRevision(workspaceId, suiteId, {
        schema_version: "suite/1",
        logical_key: suitesQuery.data?.find((item) => item.id === suiteId)?.logical_key ?? suiteId,
        case_refs: caseRefs,
        dataset_ref: datasetRef || null,
        fixture_refs: fixtureRefs
          .split(",")
          .map((item) => item.trim())
          .filter((item) => item !== ""),
      });
      setMessage("Đã tạo suite revision mới");
      await queryClient.invalidateQueries({ queryKey: ["suite-revisions", workspaceId, suiteId] });
    } catch (error) {
      setMessage(errorMessage(error));
    }
  }

  async function previewBind() {
    if (!suiteId || !latestRevision) {
      return;
    }
    setMessage(null);
    try {
      setBind(await api.bindSuite(workspaceId, suiteId, latestRevision.revision_id));
    } catch (error) {
      setMessage(errorMessage(error));
    }
  }

  async function saveDataset() {
    setDatasetMessage(null);
    try {
      const rows = JSON.parse(datasetRows) as unknown;
      if (
        !Array.isArray(rows) ||
        rows.some((row) => typeof row !== "object" || row === null || Array.isArray(row))
      ) {
        throw new Error("Rows phải là mảng object");
      }
      let datasetId = datasetsQuery.data?.find((item) => item.logical_key === datasetKey)?.id;
      if (!datasetId) {
        const created = await api.createDataset(workspaceId, datasetKey);
        datasetId = created.id;
        await queryClient.invalidateQueries({ queryKey: ["datasets", workspaceId] });
      }
      await api.promoteDatasetRevision(workspaceId, datasetId, {
        schema_version: "dataset/1",
        logical_key: datasetKey,
        rows,
      });
      setDatasetMessage(`Đã lưu dataset revision với ${rows.length} dòng`);
      setDatasetRef(datasetKey);
    } catch (error) {
      setDatasetMessage(errorMessage(error));
    }
  }

  if (suitesQuery.isLoading) {
    return <LoadingView label="Đang tải bộ ca" />;
  }
  if (suitesQuery.isError) {
    return <ErrorView message="Không tải được bộ ca" onRetry={() => void suitesQuery.refetch()} />;
  }
  const suites = suitesQuery.data ?? [];

  return (
    <div className="stack">
      <section className="oc-settings-section">
        <div className="oc-settings-section__head">
          <h2 className="oc-settings-section__title">Bộ ca</h2>
          <span className="muted" style={{ fontSize: 12 }}>
            {suites.length} bộ ca
          </span>
        </div>
        {suites.length === 0 ? (
          <div className="oc-settings-group">
            <div className="oc-settings-row">
              <span className="oc-settings-row__desc">Chưa có bộ ca nào.</span>
            </div>
          </div>
        ) : (
          <ul className="oc-entity-list">
            {suites.map((item) => (
              <li key={item.id}>
                <Link
                  to="/w/$workspaceId/suites/$suiteId"
                  params={{ workspaceId, suiteId: item.id }}
                  className="oc-entity-row"
                  data-status={item.id === suiteId ? "active" : undefined}
                >
                  <span className="oc-entity-row__lead">
                    <LayersIcon size={14} className="muted" />
                    <span className="oc-entity-row__title mono">{item.logical_key}</span>
                  </span>
                  <span className="oc-entity-row__trail" aria-hidden="true">
                    ›
                  </span>
                </Link>
              </li>
            ))}
          </ul>
        )}
        {canEdit ? (
          <CreateSuiteForm onCreate={(key) => void createSuite(key)} />
        ) : (
          <p className="muted" style={{ fontSize: 12.5, margin: 0 }}>
            Vai trò hiện tại chỉ đọc bộ ca.
          </p>
        )}
        {message ? (
          <p role="status" className="muted" style={{ fontSize: 12.5, margin: 0 }}>
            {message}
          </p>
        ) : null}
      </section>

      {suiteId ? (
        <>
          <section className="panel">
            <h3 className="panel__title">Revision mới nhất</h3>
            {latestRevision === null ? (
              <p className="muted">Bộ ca chưa có revision.</p>
            ) : (
              <p className="muted">
                Phiên bản {latestRevision.revision_no} có mã kiểm tra{" "}
                {latestRevision.content_digest.slice(0, 12)}…
                <br />
                {JSON.stringify(latestRevision.content.case_refs ?? [])}
              </p>
            )}
            <div className="oc-form-row" style={{ marginTop: 10 }}>
              <div className="oc-inline-create__field" style={{ flex: "0 1 220px" }}>
                <span className="oc-inline-create__label">Môi trường</span>
                <SelectMenu
                  ariaLabel="Chọn environment cho bộ ca"
                  value={selectedEnvironment}
                  placeholder="Không chỉ định"
                  options={[
                    { value: "", label: "Không chỉ định" },
                    ...environments.map((environment) => ({
                      value: environment.id,
                      label: environment.label,
                    })),
                  ]}
                  onChange={(next) => {
                    setSelectedEnvironment(next);
                    if (next) {
                      localStorage.setItem(siteKey(workspaceId), next);
                    } else {
                      localStorage.removeItem(siteKey(workspaceId));
                    }
                  }}
                />
              </div>
              <div className="oc-inline-create__field" style={{ flex: "0 1 250px" }}>
                <span className="oc-inline-create__label">Policy thực thi</span>
                <SelectMenu
                  ariaLabel="Chọn policy cho bộ ca"
                  value={selectedPolicy}
                  options={[
                    { value: "jev_cascade", label: "Decision–LLM Cascade" },
                    { value: "replay_healing", label: "Replay + Self-Healing (Decision)" },
                    { value: "replay", label: "Replay (Kịch bản cố định)" },
                    { value: "llm", label: "LLM Agent" },
                  ]}
                  onChange={(next) => {
                    setSelectedPolicy(next);
                    saveRunPolicy(workspaceId, suiteId ?? "suite", next);
                  }}
                />
              </div>
              <button
                type="button"
                disabled={latestRevision === null}
                onClick={() => void previewBind()}
              >
                Xem trước liên kết
              </button>
              <button
                type="button"
                data-variant="primary"
                disabled={!canRun || latestRevision === null}
                onClick={() => void startSuiteRun()}
              >
                Chạy bộ ca
              </button>
            </div>
            {suiteRun ? (
              <p role="status" className="oc-run-status-box" style={{ marginTop: 8 }}>
                <span className="badge badge--info">{suiteRun.status}</span>
                <Link
                  to="/w/$workspaceId/live/$runId"
                  params={{ workspaceId, runId: suiteRun.run_id }}
                  className="oc-table-link mono"
                >
                  run {suiteRun.run_id.slice(0, 8)} →
                </Link>
                <span className="muted" style={{ fontSize: 12 }}>
                  {suiteRun.planned_executions} lượt thực thi
                </span>
              </p>
            ) : null}
            {bind ? (
              <div className="stack">
                <p>
                  {bind.executions.length} lượt chạy dự kiến
                  <br />
                  Dữ liệu chuẩn bị: {bind.fixture_refs.join(", ") || "Chưa có"}
                </p>
                {bind.facts.length > 0 ? (
                  <ul>
                    {bind.facts.map((fact) => (
                      <li key={fact} className="badge badge--danger">
                        {fact}
                      </li>
                    ))}
                  </ul>
                ) : null}
                <table>
                  <thead>
                    <tr>
                      <th>Execution key</th>
                      <th>Ca</th>
                      <th>Revision</th>
                      <th>Dòng dữ liệu</th>
                    </tr>
                  </thead>
                  <tbody>
                    {bind.executions.map((execution) => (
                      <tr key={execution.execution_key}>
                        <td>
                          <code>{execution.execution_key}</code>
                        </td>
                        <td>{execution.case_logical_key}</td>
                        <td>{execution.case_revision_id ? "đã pin" : "thiếu"}</td>
                        <td>{execution.dataset_row_index ?? "Chưa có"}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            ) : null}
          </section>

          {canEdit ? (
            <section className="panel">
              <h3 className="panel__title">Soạn revision mới</h3>
              <div className="stack">
                <div className="row">
                  <div className="stack" style={{ flex: 1 }}>
                    <span>Ca (khóa logic)</span>
                    <SelectMenu
                      ariaLabel="Ca tham chiếu"
                      value={caseRefs.at(-1)?.logical_key ?? ""}
                      placeholder="Thêm ca"
                      options={[
                        { value: "", label: "Thêm ca" },
                        ...selectedCases.map((item) => ({
                          value: item.logical_key,
                          label: item.logical_key,
                        })),
                      ]}
                      onChange={(key) => {
                        if (key) {
                          setCaseRefs((current) => [
                            ...current,
                            { logical_key: key, revision_no: 1 },
                          ]);
                        }
                      }}
                    />
                  </div>
                  <div className="stack" style={{ minWidth: 160 }}>
                    <span>Tham chiếu bộ dữ liệu</span>
                    <SelectMenu
                      ariaLabel="Tham chiếu bộ dữ liệu"
                      value={datasetRef}
                      placeholder="Chọn bộ dữ liệu"
                      options={[
                        { value: "", label: "Chọn bộ dữ liệu" },
                        ...(datasetsQuery.data ?? []).map((item) => ({
                          value: item.logical_key,
                          label: item.logical_key,
                        })),
                      ]}
                      onChange={(next) => setDatasetRef(next)}
                    />
                  </div>
                  <label className="stack">
                    Tham chiếu fixture (phẩy)
                    <input
                      value={fixtureRefs}
                      list="fixture-options"
                      onChange={(event) => setFixtureRefs(event.target.value)}
                    />
                    <datalist id="fixture-options">
                      {(fixturesQuery.data ?? []).map((fixture) => (
                        <option key={fixture.id} value={fixture.logical_key} />
                      ))}
                    </datalist>
                  </label>
                </div>
                {caseRefs.length > 0 ? (
                  <table>
                    <thead>
                      <tr>
                        <th>Ca</th>
                        <th>Bản sửa đổi</th>
                        <th />
                      </tr>
                    </thead>
                    <tbody>
                      {caseRefs.map((ref, index) => (
                        <tr key={`${ref.logical_key}-${index}`}>
                          <td>{ref.logical_key}</td>
                          <td>
                            <input
                              aria-label={`Revision cho ${ref.logical_key}`}
                              type="number"
                              min={1}
                              value={ref.revision_no}
                              onChange={(event) =>
                                setCaseRefs((current) =>
                                  current.map((item, itemIndex) =>
                                    itemIndex === index
                                      ? { ...item, revision_no: Number(event.target.value) }
                                      : item,
                                  ),
                                )
                              }
                            />
                          </td>
                          <td>
                            <button
                              type="button"
                              onClick={() =>
                                setCaseRefs((current) =>
                                  current.filter((_, itemIndex) => itemIndex !== index),
                                )
                              }
                            >
                              Xoá
                            </button>
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                ) : null}
                <button type="button" data-variant="primary" onClick={() => void saveRevision()}>
                  Lưu revision mới
                </button>
              </div>
            </section>
          ) : null}

          <section className="panel">
            <h3 className="panel__title">Dòng bộ dữ liệu</h3>
            <div className="stack">
              <label className="stack">
                Khóa logic bộ dữ liệu
                <input value={datasetKey} onChange={(event) => setDatasetKey(event.target.value)} />
              </label>
              <label className="stack">
                Các dòng (mảng JSON)
                <textarea
                  aria-label="Các dòng bộ dữ liệu"
                  value={datasetRows}
                  onChange={(event) => setDatasetRows(event.target.value)}
                />
              </label>
              <button
                type="button"
                disabled={!canEdit || datasetKey.trim() === ""}
                onClick={() => void saveDataset()}
              >
                Lưu dataset revision
              </button>
              {datasetMessage ? <p role="status">{datasetMessage}</p> : null}
              {selectedDatasetId && (datasetRevisionsQuery.data ?? []).length > 0 ? (
                <table>
                  <thead>
                    <tr>
                      <th>Bản sửa đổi bộ dữ liệu</th>
                      <th>Vòng đời</th>
                      <th>Số dòng</th>
                      <th>Mã băm</th>
                    </tr>
                  </thead>
                  <tbody>
                    {(datasetRevisionsQuery.data ?? []).map((revision) => (
                      <tr key={revision.revision_id}>
                        <td>v{revision.revision_no}</td>
                        <td>{revision.lifecycle}</td>
                        <td>
                          {Array.isArray(revision.content.rows)
                            ? (revision.content.rows as unknown[]).length
                            : 0}
                        </td>
                        <td>
                          <code>{revision.content_digest.slice(0, 12)}…</code>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              ) : null}
            </div>
          </section>

          {latestRevision ? (
            <SchedulePanel
              workspaceId={workspaceId}
              suiteRevisionId={latestRevision.revision_id}
              canManage={canManage}
              defaultLogicalKey={
                suitesQuery.data?.find((item) => item.id === suiteId)?.logical_key ?? "suite"
              }
            />
          ) : null}
        </>
      ) : (
        <EmptyView
          title="Chọn một bộ ca"
          hint="Chọn bộ ca để soạn revision, dataset rows và bind preview."
        />
      )}
    </div>
  );
}

function CreateSuiteForm({ onCreate }: { onCreate: (key: string) => void }) {
  const [key, setKey] = useState("");
  return (
    <div className="oc-inline-create">
      <label className="oc-inline-create__field">
        <span className="oc-inline-create__label">Logical key bộ ca mới</span>
        <input
          value={key}
          placeholder="vd. regression_checkout"
          onChange={(event) => setKey(event.target.value)}
        />
      </label>
      <button
        type="button"
        className="oc-connect-btn oc-inline-create__btn"
        disabled={key.trim() === ""}
        onClick={() => onCreate(key)}
      >
        Tạo bộ ca
      </button>
    </div>
  );
}
