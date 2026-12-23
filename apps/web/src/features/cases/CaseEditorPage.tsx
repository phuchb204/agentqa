import { chooseSite, loadRunPolicy, loadSites, saveRunPolicy, siteKey } from "../workspace/sites";
import { useCallback, useEffect, useMemo, useReducer, useRef, useState } from "react";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import { Link } from "@tanstack/react-router";

import { ApiClientError } from "../../api/client";
import { useSubmissionLock } from "../../app/use-submission-lock";
import { useApi } from "../../api/context";
import { SummaryHeader } from "../../components/SummaryHeader";
import type { DraftRun, Promotion, SubmitRunResult } from "../../api/types";
import { CheckSquareIcon } from "../../components/Icons";
import { Modal } from "../../components/Modal";
import { Tabs } from "../../components/Tabs";
import { EmptyView, ErrorView, LoadingView } from "../../components/States";
import { SelectMenu } from "../../components/SelectMenu";
import { canEditCases, canPromoteCases, canRunCases } from "../../app/permissions";
import { useWorkspaceRole } from "../../app/use-role";
import { listSources, requiredAssertions } from "./editor/content-ops";
import { editorReducer, initialEditorState } from "./editor/reducer";
import { StructuredView } from "./editor/StructuredView";
import { YamlEditor } from "./editor/YamlEditor";
import { parseCaseYaml, serializeCaseYaml, validateCaseContent } from "./editor/yaml";

function errorMessage(error: unknown): string {
  return error instanceof ApiClientError ? error.message : "Thao tác thất bại";
}

export function CaseEditorPage({ workspaceId, caseId }: { workspaceId: string; caseId: string }) {
  const api = useApi();
  const queryClient = useQueryClient();
  const role = useWorkspaceRole(workspaceId);
  const canEdit = canEditCases(role);
  const canPromote = canPromoteCases(role);
  const canRun = canRunCases(role);

  const [state, dispatch] = useReducer(editorReducer, initialEditorState);
  const [tab, setTab] = useState("structured");
  const [yamlText, setYamlText] = useState("");
  const [yamlError, setYamlError] = useState<string | null>(null);
  const [promoteOpen, setPromoteOpen] = useState(false);
  const [promoteReceipt, setPromoteReceipt] = useState<Promotion | null>(null);
  const [promoteError, setPromoteError] = useState<string | null>(null);
  const [draftRun, setDraftRun] = useState<DraftRun | null>(null);
  const [submittedRun, setSubmittedRun] = useState<SubmitRunResult | null>(null);
  const [runError, setRunError] = useState<string | null>(null);
  const [environments, setEnvironments] = useState<{ id: string; label: string }[]>([]);
  const [selectedEnvironment, setSelectedEnvironment] = useState("");
  const [selectedPolicy, setSelectedPolicy] = useState(() => loadRunPolicy(workspaceId, caseId));
  const savingRef = useRef(false);

  const revisionsQuery = useQuery({
    queryKey: ["case-revisions", workspaceId, caseId],
    queryFn: () => api.listCaseRevisions(workspaceId, caseId),
  });
  const draftQuery = useQuery({
    queryKey: ["case-draft", workspaceId, caseId],
    queryFn: () => api.getDraft(workspaceId, caseId),
  });

  const dirtyRef = useRef(false);
  dirtyRef.current = state.dirty;

  useEffect(() => {
    if (dirtyRef.current) {
      return;
    }
    const latest =
      revisionsQuery.data?.filter((revision) => revision.lifecycle === "ready").at(-1) ?? null;
    if (
      draftQuery.data &&
      (!latest?.promoted_at ||
        promoteReceipt?.revision_id === latest.revision_id ||
        Date.parse(draftQuery.data.updated_at) > Date.parse(latest.promoted_at) ||
        JSON.stringify(draftQuery.data.content) !== JSON.stringify(latest.content))
    ) {
      dispatch({ type: "load_draft", draft: draftQuery.data });
    } else if (revisionsQuery.data) {
      dispatch({ type: "load_ready", revision: latest });
    }
  }, [draftQuery.data, revisionsQuery.data, promoteReceipt]);

  useEffect(() => {
    if (state.mode !== "draft" || state.content === null) {
      return;
    }
    dispatch({ type: "validation", issues: validateCaseContent(state.content) });
  }, [state.content, state.mode]);

  useEffect(() => {
    if (state.content === null) {
      return;
    }
    setYamlText(serializeCaseYaml(state.content));
    setYamlError(null);
  }, [state.content]);

  const save = useCallback(async () => {
    if (state.content === null || state.mode !== "draft" || savingRef.current) {
      return;
    }
    savingRef.current = true;
    dispatch({ type: "save_started" });
    try {
      const draft = await api.saveDraft(workspaceId, caseId, state.content, state.editVersion);
      dispatch({ type: "saved", draft });
      await queryClient.invalidateQueries({ queryKey: ["case-draft", workspaceId, caseId] });
    } catch (error) {
      if (error instanceof ApiClientError && error.status === 412) {
        const remote = await api.getDraft(workspaceId, caseId);
        if (remote) {
          dispatch({ type: "conflict", remote });
        } else {
          dispatch({ type: "save_failed", message: "Bản trên server đã thay đổi" });
        }
      } else {
        dispatch({ type: "save_failed", message: errorMessage(error) });
      }
    } finally {
      savingRef.current = false;
    }
  }, [api, caseId, queryClient, state.content, state.editVersion, state.mode, workspaceId]);

  useEffect(() => {
    if (
      state.mode !== "draft" ||
      !state.dirty ||
      state.validation.length > 0 ||
      state.conflict !== null ||
      savingRef.current
    ) {
      return;
    }
    const handle = window.setTimeout(() => void save(), 800);
    return () => window.clearTimeout(handle);
  }, [save, state.conflict, state.dirty, state.mode, state.validation]);

  useEffect(() => {
    if (state.mode !== "draft" && state.mode !== "ready") {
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
  }, [api, state.mode, workspaceId]);

  useEffect(() => {
    setSelectedPolicy(loadRunPolicy(workspaceId, caseId));
  }, [caseId, workspaceId]);

  const sources = useMemo(() => (state.content ? listSources(state.content) : []), [state.content]);
  const unconfirmed = sources.filter(
    (source) => source.provenance === "inferred" && !source.confirmationRef,
  );
  const required = useMemo(
    () => (state.content ? requiredAssertions(state.content) : []),
    [state.content],
  );

  async function createDraft() {
    if (state.content === null) {
      return;
    }
    dispatch({ type: "save_started" });
    try {
      const draft = await api.saveDraft(workspaceId, caseId, state.content, 0);
      dispatch({ type: "saved", draft });
      await queryClient.invalidateQueries({ queryKey: ["case-draft", workspaceId, caseId] });
    } catch (error) {
      dispatch({ type: "save_failed", message: errorMessage(error) });
    }
  }

  async function confirmSources() {
    if (state.mode !== "draft" || unconfirmed.length === 0) {
      return;
    }
    try {
      const draft = await api.confirmSources(
        workspaceId,
        caseId,
        unconfirmed.map((source) => source.name),
        state.editVersion,
      );
      dispatch({ type: "saved", draft });
      await queryClient.invalidateQueries({ queryKey: ["case-draft", workspaceId, caseId] });
    } catch (error) {
      setPromoteError(errorMessage(error));
    }
  }

  async function promote() {
    if (state.mode !== "draft") {
      return;
    }
    setPromoteError(null);
    try {
      const receipt = await api.promoteDraft(workspaceId, caseId, state.editVersion);
      setPromoteReceipt(receipt);
      setPromoteOpen(false);
      await queryClient.invalidateQueries({ queryKey: ["case-revisions", workspaceId, caseId] });
    } catch (error) {
      setPromoteError(errorMessage(error));
    }
  }

  async function startDraftRun() {
    if (state.mode !== "draft") {
      return;
    }
    setRunError(null);
    try {
      const result = await api.runDraft(
        workspaceId,
        caseId,
        crypto.randomUUID(),
        selectedEnvironment || null,
        selectedPolicy,
      );
      setDraftRun(result);
    } catch (error) {
      setRunError(errorMessage(error));
    }
  }

  async function startReadyRun() {
    const latestReady =
      revisionsQuery.data?.filter((revision) => revision.lifecycle === "ready").at(-1) ?? null;
    if (!latestReady) {
      return;
    }
    setRunError(null);
    try {
      const result = await api.submitRun(workspaceId, {
        case_revision_ids: [latestReady.revision_id],
        environment_revision_id: selectedEnvironment || null,
        policy: selectedPolicy,
      });
      setSubmittedRun(result);
      await queryClient.invalidateQueries({ queryKey: ["runs", workspaceId] });
    } catch (error) {
      setRunError(errorMessage(error));
    }
  }

  function onYamlChange(text: string) {
    setYamlText(text);
    const parsed = parseCaseYaml(text);
    if (!parsed.ok) {
      setYamlError(parsed.message);
      dispatch({ type: "validation", issues: [{ path: "/", message: parsed.message }] });
      return;
    }
    const issues = validateCaseContent(parsed.content);
    if (issues.length > 0) {
      setYamlError(`${issues[0].path}: ${issues[0].message}`);
      dispatch({ type: "validation", issues });
      return;
    }
    setYamlError(null);
    dispatch({ type: "edit", content: parsed.content });
  }

  if (revisionsQuery.isLoading || draftQuery.isLoading) {
    return <LoadingView label="Đang tải ca kiểm thử" />;
  }
  if (revisionsQuery.isError) {
    return (
      <ErrorView
        message="Không tải được revision của ca"
        onRetry={() => void revisionsQuery.refetch()}
      />
    );
  }
  if (state.mode === "empty" || state.content === null) {
    return (
      <EmptyView
        title="Ca chưa có nội dung"
        hint="Tạo draft hoặc đề xuất ca từ trang Yêu cầu để bắt đầu."
        action={
          canEdit ? (
            <button
              type="button"
              data-variant="primary"
              onClick={() =>
                dispatch({
                  type: "edit",
                  content: {
                    schema_version: "case/1",
                    logical_key: `case_${caseId.slice(0, 8)}`,
                    title: "Ca kiểm thử mới",
                    goal: "Mô tả mục tiêu kiểm thử của ca này",
                    requirements: [],
                    source_defs: {},
                    nodes: [
                      {
                        id: "open_app",
                        kind: "action",
                        operation: "navigate",
                        value: { kind: "literal", value: "/" },
                        side_effect: "read",
                      },
                      {
                        id: "verify_loaded",
                        kind: "checkpoint",
                        assertions: [
                          {
                            id: "page_visible",
                            required: true,
                            target: {
                              intent: "page_root",
                              locators: [{ kind: "css", value: "body" }],
                            },
                            comparator: "visible",
                            expected: { kind: "literal", value: true },
                          },
                        ],
                      },
                    ],
                    completion: {
                      required_nodes: ["verify_loaded"],
                      required_assertions: ["page_visible"],
                    },
                  },
                })
              }
            >
              Tạo nội dung trống
            </button>
          ) : null
        }
      />
    );
  }

  const saveLabel =
    state.saveState === "saving"
      ? "Đang lưu…"
      : state.saveState === "saved"
        ? "Đã lưu"
        : state.saveState === "error"
          ? "Lỗi lưu"
          : state.dirty
            ? "Có thay đổi chưa lưu"
            : "Đã đồng bộ";

  return (
    <div className="stack">
      <section className="panel">
        <SummaryHeader
          title={`Ca: ${String(state.content.logical_key ?? caseId)}`}
          detail={
            <span role="status" aria-live="polite">
              {saveLabel}
            </span>
          }
          actions={
            <>
              {state.mode === "draft" &&
              revisionsQuery.data?.some((r) => r.lifecycle === "ready") ? (
                <button
                  type="button"
                  disabled={state.dirty || savingRef.current}
                  onClick={() =>
                    dispatch({
                      type: "load_ready",
                      revision:
                        revisionsQuery.data?.filter((r) => r.lifecycle === "ready").at(-1) ?? null,
                    })
                  }
                >
                  Xem bản sẵn sàng
                </button>
              ) : null}
              {state.mode === "ready" && draftQuery.data ? (
                <button
                  type="button"
                  onClick={() => {
                    if (draftQuery.data) dispatch({ type: "load_draft", draft: draftQuery.data });
                  }}
                >
                  Mở lại bản nháp
                </button>
              ) : null}
              {state.mode === "ready" && canEdit && !draftQuery.data ? (
                <button type="button" data-variant="primary" onClick={() => void createDraft()}>
                  Tạo bản chỉnh sửa
                </button>
              ) : null}
              {state.mode === "draft" ? (
                <>
                  <button
                    type="button"
                    disabled={state.history.length === 0}
                    onClick={() => dispatch({ type: "undo" })}
                  >
                    Hoàn tác
                  </button>
                  <button
                    type="button"
                    disabled={state.future.length === 0}
                    onClick={() => dispatch({ type: "redo" })}
                  >
                    Làm lại
                  </button>
                  <button
                    type="button"
                    disabled={!state.dirty || state.validation.length > 0}
                    onClick={() => void save()}
                  >
                    Lưu
                  </button>
                  <button
                    type="button"
                    data-variant="primary"
                    disabled={!canPromote || state.dirty || state.validation.length > 0}
                    onClick={() => setPromoteOpen(true)}
                  >
                    Promote…
                  </button>
                </>
              ) : null}
            </>
          }
        >
          <span className="badge">
            {state.mode === "ready" ? "Ready (chỉ đọc)" : `Draft v${state.editVersion}`}
          </span>
          {state.dirty ? <span className="badge badge--warning">Chưa lưu</span> : null}
        </SummaryHeader>
        {promoteReceipt ? (
          <p role="status" className="badge badge--passed">
            Đã chốt phiên bản {promoteReceipt.revision_no} với mã kiểm tra{" "}
            {promoteReceipt.content_digest.slice(0, 12)}…
          </p>
        ) : null}
      </section>

      {state.conflict ? (
        <section className="panel" role="alert">
          <h3 className="panel__title">Xung đột phiên bản với server</h3>
          <p>
            Bản server đang ở edit_version {state.conflict.edit_version}. Bản local của bạn được giữ
            nguyên, không tự ghi đè.
          </p>
          <div className="row">
            <button type="button" onClick={() => dispatch({ type: "resolve_keep_local" })}>
              Giữ bản của tôi (lưu lại trên bản server mới)
            </button>
            <button type="button" onClick={() => dispatch({ type: "resolve_use_remote" })}>
              Dùng bản server
            </button>
          </div>
        </section>
      ) : null}

      <div className="editor-grid">
        <section className="panel">
          <Tabs
            value={tab}
            onValueChange={setTab}
            items={[
              {
                value: "structured",
                label: "Cấu trúc",
                content: (
                  <StructuredView
                    content={state.content}
                    readOnly={state.mode !== "draft" || !canEdit}
                    onEdit={(next) => dispatch({ type: "edit", content: next })}
                  />
                ),
              },
              {
                value: "yaml",
                label: "YAML",
                content: (
                  <div className="stack">
                    <YamlEditor
                      value={yamlText}
                      onChange={onYamlChange}
                      readOnly={state.mode !== "draft" || !canEdit}
                    />
                    {yamlError ? (
                      <p role="alert" className="text-danger">
                        YAML chưa hợp lệ, buffer được giữ nguyên: {yamlError}
                      </p>
                    ) : null}
                  </div>
                ),
              },
            ]}
          />
        </section>

        <aside className="stack">
          <section className="panel">
            <h3 className="panel__title">Kiểm tra nội dung</h3>
            {state.validation.length === 0 ? (
              <p className="badge badge--passed">Nội dung hợp lệ theo case/1</p>
            ) : (
              <ul>
                {state.validation.map((issue) => (
                  <li key={`${issue.path}:${issue.message}`}>
                    <code>{issue.path}</code> {issue.message}
                  </li>
                ))}
              </ul>
            )}
          </section>

          <section className="panel">
            <h3 className="panel__title">Kiểm chứng bắt buộc</h3>
            {required.length === 0 ? (
              <p className="muted">Chưa khai báo assertion bắt buộc.</p>
            ) : (
              <p>{required.join(", ")}</p>
            )}
            <h3 className="panel__title">Nguồn suy luận</h3>
            {unconfirmed.length === 0 ? (
              <p className="muted">Không còn nguồn suy luận chưa xác nhận.</p>
            ) : (
              <ul>
                {unconfirmed.map((source) => (
                  <li key={source.name}>
                    {source.name} <span className="badge badge--warning">Suy luận từ quan sát</span>
                  </li>
                ))}
              </ul>
            )}
          </section>

          <section className="panel">
            <h3 className="panel__title">
              {state.mode === "draft" ? "Chạy thử draft" : "Chạy kiểm thử"}
            </h3>
            <div className="stack">
              <div className="stack">
                <span>Môi trường</span>
                <SelectMenu
                  ariaLabel="Chọn environment"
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
              <div className="stack">
                <span>Policy thực thi</span>
                <SelectMenu
                  ariaLabel="Chọn policy thực thi"
                  value={selectedPolicy}
                  options={[
                    { value: "jev_cascade", label: "Decision–LLM Cascade" },
                    { value: "replay_healing", label: "Replay + Self-Healing (Decision)" },
                    { value: "replay", label: "Replay (Kịch bản cố định)" },
                    { value: "llm", label: "LLM Agent" },
                  ]}
                  onChange={(next) => {
                    setSelectedPolicy(next);
                    saveRunPolicy(workspaceId, caseId, next);
                  }}
                />
              </div>
              {state.mode === "draft" ? (
                <button
                  type="button"
                  data-variant="primary"
                  disabled={!canRun || state.dirty || state.validation.length > 0}
                  onClick={() => void startDraftRun()}
                >
                  Chạy thử (provisional)
                </button>
              ) : (
                <button
                  type="button"
                  data-variant="primary"
                  disabled={
                    !canRun ||
                    !(revisionsQuery.data ?? []).some((revision) => revision.lifecycle === "ready")
                  }
                  onClick={() => void startReadyRun()}
                >
                  Chạy revision sẵn sàng
                </button>
              )}
              {draftRun ? (
                <p role="status" className="oc-run-status-box">
                  <span className="badge badge--provisional">Thử nghiệm</span>
                  <Link
                    to="/w/$workspaceId/live/$runId"
                    params={{ workspaceId, runId: draftRun.run_id }}
                    className="oc-table-link mono"
                  >
                    run {draftRun.run_id.slice(0, 8)} →
                  </Link>
                  <span className="muted mono" style={{ fontSize: 12 }}>
                    {draftRun.provisional ? "Chạy thử" : "Chạy chính thức"} (
                    {draftRun.planned_executions} lượt dự kiến)
                  </span>
                </p>
              ) : null}
              {submittedRun ? (
                <p role="status" className="oc-run-status-box">
                  <span className="badge badge--info">{submittedRun.status}</span>
                  <Link
                    to="/w/$workspaceId/live/$runId"
                    params={{ workspaceId, runId: submittedRun.run_id }}
                    className="oc-table-link mono"
                  >
                    run {submittedRun.run_id.slice(0, 8)} →
                  </Link>
                  <span className="muted" style={{ fontSize: 12 }}>
                    {submittedRun.planned_executions} lượt thực thi
                  </span>
                </p>
              ) : null}
              {runError ? (
                <p role="alert" className="text-danger">
                  {runError}
                </p>
              ) : null}
            </div>
          </section>

          <section className="panel">
            <h3 className="panel__title">Revision</h3>
            {(revisionsQuery.data ?? []).length === 0 ? (
              <p className="muted" style={{ fontSize: 12.5, margin: 0 }}>
                Chưa có revision nào.
              </p>
            ) : (
              <ul className="oc-revision-list">
                {(revisionsQuery.data ?? []).map((revision) => (
                  <li key={revision.revision_id} className="oc-revision-row">
                    <div className="row" style={{ gap: 6 }}>
                      <span className="mono" style={{ fontWeight: 600 }}>
                        v{revision.revision_no}
                      </span>
                      <span
                        className={`badge ${revision.lifecycle === "ready" ? "badge--passed" : ""}`}
                      >
                        {revision.lifecycle}
                      </span>
                    </div>
                    <span className="mono muted" style={{ fontSize: 11.5 }}>
                      {revision.content_digest.slice(0, 12)}…
                    </span>
                  </li>
                ))}
              </ul>
            )}
            <Link
              to="/w/$workspaceId/cases"
              params={{ workspaceId }}
              className="oc-action-link"
              style={{ marginTop: 10 }}
            >
              ← Danh sách ca
            </Link>
          </section>
        </aside>
      </div>

      <Modal
        open={promoteOpen}
        onOpenChange={setPromoteOpen}
        title="Promote draft thành ready"
        description="Kiểm tra kỳ vọng và nguồn trước khi tạo revision bất biến."
      >
        <div className="stack">
          <p>
            Điều kiện bắt buộc: {required.length > 0 ? required.join(", ") : "chưa có"}
            <br />
            Nguồn chờ xác nhận: {unconfirmed.length}
          </p>
          {unconfirmed.length > 0 ? (
            <button type="button" onClick={() => void confirmSources()}>
              Xác nhận nguồn suy luận ({unconfirmed.map((source) => source.name).join(", ")})
            </button>
          ) : null}
          <button
            type="button"
            data-variant="primary"
            disabled={unconfirmed.length > 0 || state.validation.length > 0 || state.dirty}
            onClick={() => void promote()}
          >
            Promote revision
          </button>
          {promoteError ? (
            <p role="alert" className="text-danger">
              {promoteError}
            </p>
          ) : null}
        </div>
      </Modal>
    </div>
  );
}

export function CasesListPage({ workspaceId }: { workspaceId: string }) {
  const createLock = useSubmissionLock();
  const api = useApi();
  const role = useWorkspaceRole(workspaceId);
  const canEdit = canEditCases(role);
  const [logicalKey, setLogicalKey] = useState("");
  const [error, setError] = useState<string | null>(null);
  const queryClient = useQueryClient();
  const casesQuery = useQuery({
    queryKey: ["cases", workspaceId],
    queryFn: () => api.listCases(workspaceId),
  });

  async function createCase() {
    if (!createLock.acquire()) return;
    setError(null);
    try {
      await api.createCase(workspaceId, logicalKey);
      setLogicalKey("");
      await queryClient.invalidateQueries({ queryKey: ["cases", workspaceId] });
    } catch (caught) {
      setError(errorMessage(caught));
    } finally {
      createLock.release();
    }
  }

  if (casesQuery.isLoading) {
    return <LoadingView label="Đang tải danh sách ca" />;
  }
  if (casesQuery.isError) {
    return (
      <ErrorView message="Không tải được danh sách ca" onRetry={() => void casesQuery.refetch()} />
    );
  }
  const cases = casesQuery.data ?? [];
  return (
    <div className="stack" style={{ gap: 20 }}>
      <section className="oc-settings-section">
        <div className="oc-settings-section__head">
          <h2 className="oc-settings-section__title">Ca kiểm thử</h2>
          <span className="muted" style={{ fontSize: 12 }}>
            {cases.length} ca
          </span>
        </div>
        {canEdit ? (
          <div className="oc-inline-create">
            <label className="oc-inline-create__field">
              <span className="oc-inline-create__label">Logical key ca mới</span>
              <input
                value={logicalKey}
                placeholder="vd. login_invalid_password"
                onChange={(event) => setLogicalKey(event.target.value)}
              />
            </label>
            <button
              type="button"
              data-variant="primary"
              className="oc-inline-create__btn"
              disabled={logicalKey.trim() === ""}
              onClick={() => void createCase()}
            >
              Tạo ca
            </button>
          </div>
        ) : (
          <p className="muted" style={{ fontSize: 12.5, margin: 0 }}>
            Vai trò hiện tại chỉ đọc ca.
          </p>
        )}
        {error ? (
          <p role="alert" className="text-danger" style={{ fontSize: 12.5, margin: 0 }}>
            {error}
          </p>
        ) : null}
      </section>
      {cases.length === 0 ? (
        <EmptyView title="Chưa có ca" hint="Tạo ca mới hoặc áp dụng đề xuất từ trang Yêu cầu." />
      ) : (
        <section className="oc-settings-section">
          <ul className="oc-entity-list">
            {cases.map((item) => (
              <li key={item.id}>
                <Link
                  to="/w/$workspaceId/cases/$caseId"
                  params={{ workspaceId, caseId: item.id }}
                  className="oc-entity-row"
                >
                  <span className="oc-entity-row__lead">
                    <CheckSquareIcon size={14} className="muted" />
                    <span className="oc-entity-row__title mono">{item.logical_key}</span>
                  </span>
                  <span className="oc-entity-row__trail" aria-hidden="true">
                    ›
                  </span>
                </Link>
              </li>
            ))}
          </ul>
        </section>
      )}
    </div>
  );
}
