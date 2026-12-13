import { useMemo, useState } from "react";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import { Link, useNavigate } from "@tanstack/react-router";

import { ApiClientError } from "../../api/client";
import { useSubmissionLock } from "../../app/use-submission-lock";
import { useApi } from "../../api/context";
import type { ApplyResult, AuthoringJob, SourceRevision } from "../../api/types";
import { FileTextIcon } from "../../components/Icons";
import { EmptyView, ErrorView, LoadingView } from "../../components/States";
import { SelectMenu } from "../../components/SelectMenu";
import { canEditCases } from "../../app/permissions";
import { useWorkspaceRole } from "../../app/use-role";

function errorMessage(error: unknown): string {
  return error instanceof ApiClientError ? error.message : "Thao tác thất bại";
}

function contentField(content: Record<string, unknown>, field: string): string {
  const value = content[field];
  return value === undefined || value === null ? "" : String(value);
}

export function RequirementsPage({
  workspaceId,
  requirementId,
}: {
  workspaceId: string;
  requirementId?: string;
}) {
  const createLock = useSubmissionLock();
  const api = useApi();
  const navigate = useNavigate();
  const queryClient = useQueryClient();
  const role = useWorkspaceRole(workspaceId);
  const canEdit = canEditCases(role);

  const requirementsQuery = useQuery({
    queryKey: ["requirements", workspaceId],
    queryFn: () => api.listRequirements(workspaceId),
  });
  const sourcesQuery = useQuery({
    queryKey: ["sources", workspaceId],
    queryFn: () => api.listSources(workspaceId),
  });
  const casesQuery = useQuery({
    queryKey: ["cases", workspaceId],
    queryFn: () => api.listCases(workspaceId),
  });
  const revisionsQuery = useQuery({
    queryKey: ["requirement-revisions", workspaceId, requirementId],
    queryFn: () => api.listRequirementRevisions(workspaceId, requirementId as string),
    enabled: Boolean(requirementId),
  });
  const impactQuery = useQuery({
    queryKey: ["requirement-impact", workspaceId, requirementId],
    queryFn: () => api.requirementImpact(workspaceId, requirementId as string),
    enabled: Boolean(requirementId),
  });
  const sourceRevisionsQuery = useQuery({
    queryKey: [
      "source-revisions",
      workspaceId,
      sourcesQuery.data?.map((item) => item.id).join(","),
    ],
    queryFn: async () => {
      const entries: { sourceId: string; logicalKey: string; latest: SourceRevision | null }[] = [];
      for (const source of sourcesQuery.data ?? []) {
        const revisions = await api.listSourceRevisions(workspaceId, source.id);
        entries.push({
          sourceId: source.id,
          logicalKey: source.logical_key,
          latest: revisions.at(-1) ?? null,
        });
      }
      return entries;
    },
    enabled: Boolean(sourcesQuery.data),
  });

  const [newReqKey, setNewReqKey] = useState("");
  const [newReqTitle, setNewReqTitle] = useState("");
  const [newReqStatement, setNewReqStatement] = useState("");
  const [reqCreateError, setReqCreateError] = useState<string | null>(null);
  const [creatingReq, setCreatingReq] = useState(false);
  const [newSourceKey, setNewSourceKey] = useState("");
  const [uploadSourceId, setUploadSourceId] = useState("");
  const [uploadFile, setUploadFile] = useState<File | null>(null);
  const [sourceMessage, setSourceMessage] = useState<string | null>(null);
  const [goal, setGoal] = useState("");
  const [expectations, setExpectations] = useState("");
  const [authoringSourceId, setAuthoringSourceId] = useState("");
  const [proposing, setProposing] = useState(false);
  const [job, setJob] = useState<AuthoringJob | null>(null);
  const [authoringError, setAuthoringError] = useState<string | null>(null);
  const [targetCaseByProposal, setTargetCaseByProposal] = useState<Record<string, string>>({});
  const [newCaseKeyByProposal, setNewCaseKeyByProposal] = useState<Record<string, string>>({});
  const [applyResult, setApplyResult] = useState<ApplyResult | null>(null);

  const selected = useMemo(
    () => requirementsQuery.data?.find((item) => item.id === requirementId) ?? null,
    [requirementId, requirementsQuery.data],
  );
  const latestRevision =
    revisionsQuery.data?.filter((revision) => revision.lifecycle === "ready").at(-1) ?? null;
  const impact = impactQuery.data ?? null;

  async function createRequirement() {
    if (newReqKey.trim() === "") {
      return;
    }
    if (!createLock.acquire()) return;
    setReqCreateError(null);
    setCreatingReq(true);
    try {
      const entity = await api.createRequirement(workspaceId, newReqKey.trim());
      if (newReqTitle.trim() !== "" || newReqStatement.trim() !== "") {
        await api.promoteRequirementRevision(workspaceId, entity.id, {
          schema_version: "requirement/1",
          logical_key: entity.logical_key,
          text: newReqTitle.trim() || newReqStatement.trim() || entity.logical_key,
          acceptance_statements: newReqStatement.trim() ? [newReqStatement.trim()] : [],
          source_refs: [],
          tags: [],
        });
      }
      setNewReqKey("");
      setNewReqTitle("");
      setNewReqStatement("");
      await queryClient.invalidateQueries({ queryKey: ["requirements", workspaceId] });
      void navigate({
        to: "/w/$workspaceId/requirements/$requirementId",
        params: { workspaceId, requirementId: entity.id },
      });
    } catch (error) {
      setReqCreateError(errorMessage(error));
    } finally {
      createLock.release();
      setCreatingReq(false);
    }
  }

  async function createSource() {
    setSourceMessage(null);
    try {
      const created = await api.createSource(workspaceId, newSourceKey);
      setNewSourceKey("");
      setUploadSourceId(created.id);
      await queryClient.invalidateQueries({ queryKey: ["sources", workspaceId] });
    } catch (error) {
      setSourceMessage(errorMessage(error));
    }
  }

  async function upload() {
    if (!uploadFile || uploadSourceId === "") {
      return;
    }
    setSourceMessage(null);
    try {
      const detail = await api.uploadSource(
        workspaceId,
        uploadSourceId,
        uploadFile.name,
        uploadFile,
      );
      setSourceMessage(
        detail.revision.state === "extracted"
          ? `Đã trích xuất ${detail.segments.length} đoạn (privacy: ${detail.revision.privacy_class})`
          : `Trạng thái: ${detail.revision.state}${detail.revision.unextractable_reason ? ` (${detail.revision.unextractable_reason})` : ""}`,
      );
      setUploadFile(null);
      await queryClient.invalidateQueries({ queryKey: ["source-revisions"] });
    } catch (error) {
      setSourceMessage(errorMessage(error));
    }
  }

  async function proposeCases() {
    if (selected === null || proposing) {
      return;
    }
    setProposing(true);
    setAuthoringError(null);
    setJob(null);
    setApplyResult(null);
    try {
      const sourceEntry = (sourceRevisionsQuery.data ?? []).find(
        (entry) => entry.sourceId === authoringSourceId,
      );
      const result = await api.createAuthoringJob(workspaceId, {
        goal,
        expectations: expectations
          .split("\n")
          .map((line) => line.trim())
          .filter((line) => line !== ""),
        requirement_keys: [selected.logical_key],
        sources:
          sourceEntry && sourceEntry.latest
            ? [{ source_id: sourceEntry.sourceId, revision_no: sourceEntry.latest.revision_no }]
            : [],
      });
      setJob(result);
    } catch (error) {
      setAuthoringError(errorMessage(error));
    } finally {
      setProposing(false);
    }
  }

  async function applyProposal(proposalId: string) {
    setAuthoringError(null);
    try {
      let caseId = targetCaseByProposal[proposalId] ?? "";
      let expectedEditVersion = 0;
      if (caseId === "") {
        const key = (newCaseKeyByProposal[proposalId] ?? "").trim();
        const created = await api.createCase(workspaceId, key);
        caseId = created.id;
        await queryClient.invalidateQueries({ queryKey: ["cases", workspaceId] });
      } else {
        const existingDraft = await api.getDraft(workspaceId, caseId);
        expectedEditVersion = existingDraft ? existingDraft.edit_version : 0;
      }
      const result = await api.applyProposal(workspaceId, proposalId, caseId, expectedEditVersion);
      setApplyResult(result);
    } catch (error) {
      setAuthoringError(errorMessage(error));
    }
  }

  if (requirementsQuery.isLoading) {
    return <LoadingView label="Đang tải yêu cầu" />;
  }
  if (requirementsQuery.isError) {
    return (
      <ErrorView
        message="Không tải được yêu cầu"
        onRetry={() => void requirementsQuery.refetch()}
      />
    );
  }
  const requirements = requirementsQuery.data ?? [];

  return (
    <div className="stack">
      <section className="oc-settings-section">
        <div className="oc-settings-section__head">
          <h2 className="oc-settings-section__title">Yêu cầu</h2>
          <span className="muted" style={{ fontSize: 12 }}>
            {requirements.length} yêu cầu
          </span>
        </div>
        {canEdit ? (
          <div className="panel stack" style={{ marginBottom: 12 }}>
            <div className="row" style={{ gap: 8, flexWrap: "wrap" }}>
              <input
                aria-label="Mã yêu cầu mới"
                placeholder="req_dang_nhap"
                value={newReqKey}
                onChange={(event) => setNewReqKey(event.target.value)}
              />
              <input
                aria-label="Tiêu đề yêu cầu"
                placeholder="Tiêu đề ngắn"
                value={newReqTitle}
                onChange={(event) => setNewReqTitle(event.target.value)}
              />
              <input
                aria-label="Mô tả yêu cầu"
                placeholder="Mô tả tiêu chí kiểm thử"
                value={newReqStatement}
                onChange={(event) => setNewReqStatement(event.target.value)}
                style={{ flex: 1, minWidth: 200 }}
              />
              <button
                type="button"
                data-variant="primary"
                disabled={creatingReq || newReqKey.trim() === ""}
                onClick={() => void createRequirement()}
              >
                {creatingReq ? "Đang tạo…" : "Tạo yêu cầu"}
              </button>
            </div>
            {reqCreateError ? (
              <p role="alert" className="text-danger" style={{ margin: 0 }}>
                {reqCreateError}
              </p>
            ) : null}
          </div>
        ) : null}
        {requirements.length === 0 ? (
          <div className="oc-settings-group">
            <div className="oc-settings-row">
              <span className="oc-settings-row__desc">Chưa có yêu cầu nào trong workspace.</span>
            </div>
          </div>
        ) : (
          <ul className="oc-entity-list">
            {requirements.map((item) => (
              <li key={item.id}>
                <Link
                  to="/w/$workspaceId/requirements/$requirementId"
                  params={{ workspaceId, requirementId: item.id }}
                  className="oc-entity-row"
                  data-status={item.id === requirementId ? "active" : undefined}
                >
                  <span className="oc-entity-row__lead">
                    <FileTextIcon size={14} className="muted" />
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
      </section>

      {requirementId ? (
        <>
          <section className="panel">
            <h3 className="panel__title">Revision mới nhất</h3>
            {latestRevision === null ? (
              <p className="muted">Yêu cầu chưa có revision.</p>
            ) : (
              <div className="stack">
                <p>{contentField(latestRevision.content, "text")}</p>
                <p className="muted">
                  Revision {latestRevision.revision_no} · digest{" "}
                  {latestRevision.content_digest.slice(0, 12)}… · author {latestRevision.author}
                </p>
                <h4>Tiêu chí nghiệm thu</h4>
                <ul className="oc-revision-list">
                  {(Array.isArray(latestRevision.content.acceptance_statements)
                    ? (latestRevision.content.acceptance_statements as unknown[])
                    : []
                  ).map((statement, index) => (
                    <li key={index} className="oc-revision-row">
                      {String(statement)}
                    </li>
                  ))}
                </ul>
                <h4>Source refs</h4>
                <p>
                  {(Array.isArray(latestRevision.content.source_refs)
                    ? (latestRevision.content.source_refs as unknown[])
                    : []
                  )
                    .map((item) => String(item))
                    .join(", ") || "—"}
                </p>
              </div>
            )}
          </section>

          <section className="panel">
            <h3 className="panel__title">Impact và coverage</h3>
            <p className="muted">
              Coverage theo liên kết ca–yêu cầu: {impact?.links.length ?? 0} ca liên kết. Đây không
              phải phần trăm coverage website.
            </p>
            {impact && impact.links.length > 0 ? (
              <table>
                <thead>
                  <tr>
                    <th>Ca</th>
                    <th>Revision</th>
                    <th>Trạng thái</th>
                    <th>Assertion bị ảnh hưởng</th>
                  </tr>
                </thead>
                <tbody>
                  {impact.links.map((link) => (
                    <tr key={link.case_revision_id}>
                      <td>
                        <Link
                          to="/w/$workspaceId/cases/$caseId"
                          params={{ workspaceId, caseId: link.case_id }}
                          className="oc-table-link mono"
                        >
                          {link.logical_key}
                        </Link>
                      </td>
                      <td>v{link.revision_no}</td>
                      <td>
                        {link.needs_review ? (
                          <span className="badge badge--warning">Cần xem lại theo yêu cầu mới</span>
                        ) : (
                          <span className="badge badge--passed">Theo yêu cầu hiện tại</span>
                        )}
                      </td>
                      <td>{link.affected_assertions.join(", ") || "—"}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            ) : (
              <p className="muted">Chưa có ca nào liên kết requirement này.</p>
            )}
          </section>

          <section className="panel">
            <h3 className="panel__title">Nguồn tài liệu</h3>
            {canEdit ? (
              <div className="oc-form-row">
                <label className="oc-inline-create__field" style={{ minWidth: 200 }}>
                  <span className="oc-inline-create__label">Logical key nguồn mới</span>
                  <input
                    value={newSourceKey}
                    placeholder="vd. auth_spec"
                    onChange={(event) => setNewSourceKey(event.target.value)}
                  />
                </label>
                <button
                  type="button"
                  disabled={newSourceKey.trim() === ""}
                  onClick={() => void createSource()}
                >
                  Tạo nguồn
                </button>
                <div className="oc-inline-create__field" style={{ minWidth: 200 }}>
                  <span className="oc-inline-create__label">Nguồn để upload</span>
                  <SelectMenu
                    ariaLabel="Nguồn để upload"
                    nativeAriaLabel="Nguồn để upload"
                    value={uploadSourceId}
                    options={[
                      { value: "", label: "—" },
                      ...(sourcesQuery.data ?? []).map((source) => ({
                        value: source.id,
                        label: source.logical_key,
                      })),
                    ]}
                    onChange={(next) => setUploadSourceId(next)}
                  />
                </div>
                <label className="oc-file-picker">
                  <span>{uploadFile ? uploadFile.name : "Chọn tệp tài liệu…"}</span>
                  <input
                    aria-label="File nguồn"
                    type="file"
                    className="sr-only"
                    onChange={(event) => setUploadFile(event.target.files?.[0] ?? null)}
                  />
                </label>
                <button
                  type="button"
                  data-variant="primary"
                  disabled={!uploadFile || uploadSourceId === ""}
                  onClick={() => void upload()}
                >
                  Upload an toàn
                </button>
              </div>
            ) : null}
            {sourceMessage ? <p role="status">{sourceMessage}</p> : null}
            {(sourceRevisionsQuery.data ?? []).length === 0 ? (
              <p className="muted">Chưa có nguồn nào.</p>
            ) : (
              <table>
                <thead>
                  <tr>
                    <th>Nguồn</th>
                    <th>Revision</th>
                    <th>Trạng thái</th>
                    <th>Privacy</th>
                    <th>Segments</th>
                  </tr>
                </thead>
                <tbody>
                  {(sourceRevisionsQuery.data ?? []).map((entry) => (
                    <tr key={entry.sourceId}>
                      <td>{entry.logicalKey}</td>
                      <td>{entry.latest ? `v${entry.latest.revision_no}` : "—"}</td>
                      <td>{entry.latest?.state ?? "—"}</td>
                      <td>{entry.latest?.privacy_class ?? "—"}</td>
                      <td>{entry.latest?.segment_count ?? 0}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            )}
          </section>

          <section className="panel">
            <h3 className="panel__title">Đề xuất ca từ yêu cầu</h3>
            {canEdit ? (
              <div className="stack">
                <label className="stack">
                  Mục tiêu
                  <textarea
                    aria-label="Mục tiêu đề xuất"
                    value={goal}
                    onChange={(event) => setGoal(event.target.value)}
                  />
                </label>
                <label className="stack">
                  Kỳ vọng (mỗi dòng một ý)
                  <textarea
                    aria-label="Kỳ vọng đề xuất"
                    value={expectations}
                    onChange={(event) => setExpectations(event.target.value)}
                  />
                </label>
                <div className="stack">
                  <span>Nguồn tham chiếu</span>
                  <SelectMenu
                    ariaLabel="Nguồn tham chiếu"
                    nativeAriaLabel="Nguồn tham chiếu"
                    value={authoringSourceId}
                    options={[
                      { value: "", label: "—" },
                      ...(sourceRevisionsQuery.data ?? []).map((entry) => ({
                        value: entry.sourceId,
                        label: entry.logicalKey,
                      })),
                    ]}
                    onChange={(next) => setAuthoringSourceId(next)}
                  />
                </div>
                <button
                  type="button"
                  data-variant="primary"
                  disabled={proposing || goal.trim() === ""}
                  onClick={() => void proposeCases()}
                >
                  {proposing ? "Đang đề xuất ca…" : "Đề xuất ca"}
                </button>
              </div>
            ) : (
              <p className="muted">Vai trò hiện tại không thể tạo đề xuất.</p>
            )}
            {authoringError ? (
              <p role="alert" className="text-danger">
                {authoringError}
              </p>
            ) : null}
            {job ? (
              <div className="stack">
                <p>
                  Job {job.job_id.slice(0, 8)} · {job.state}
                  {job.error_reason ? ` · ${job.error_reason}` : ""}
                </p>
                {job.proposals.map((proposal) => (
                  <article className="node-card" key={proposal.proposal_id}>
                    <div className="row">
                      <strong>{proposal.title}</strong>
                      <span className="badge">{proposal.case_kind}</span>
                      <span
                        className={`badge${proposal.status === "rejected" ? " badge--danger" : ""}`}
                      >
                        {proposal.status}
                        {proposal.rejection_reason ? `: ${proposal.rejection_reason}` : ""}
                      </span>
                    </div>
                    <p className="muted">
                      Provenance:{" "}
                      {proposal.provenance
                        .map((entry) => `${entry.path} (${entry.source})`)
                        .join(", ") || "—"}
                    </p>
                    {proposal.status === "proposed" ? (
                      <div className="row">
                        <div style={{ minWidth: 200 }}>
                          <SelectMenu
                            ariaLabel={`Ca đích cho ${proposal.title}`}
                            nativeAriaLabel={`Ca đích cho ${proposal.title}`}
                            value={targetCaseByProposal[proposal.proposal_id] ?? ""}
                            options={[
                              { value: "", label: "— Tạo ca mới —" },
                              ...(casesQuery.data ?? []).map((item) => ({
                                value: item.id,
                                label: item.logical_key,
                              })),
                            ]}
                            onChange={(next) =>
                              setTargetCaseByProposal((prev) => ({
                                ...prev,
                                [proposal.proposal_id]: next,
                              }))
                            }
                          />
                        </div>
                        {(targetCaseByProposal[proposal.proposal_id] ?? "") === "" ? (
                          <input
                            aria-label="Logical key ca mới"
                            placeholder="logical key ca mới"
                            value={newCaseKeyByProposal[proposal.proposal_id] ?? ""}
                            onChange={(event) =>
                              setNewCaseKeyByProposal((prev) => ({
                                ...prev,
                                [proposal.proposal_id]: event.target.value,
                              }))
                            }
                          />
                        ) : null}
                        <button
                          type="button"
                          disabled={
                            (targetCaseByProposal[proposal.proposal_id] ?? "") === "" &&
                            (newCaseKeyByProposal[proposal.proposal_id] ?? "").trim() === ""
                          }
                          onClick={() => void applyProposal(proposal.proposal_id)}
                        >
                          Áp dụng vào draft
                        </button>
                      </div>
                    ) : null}
                  </article>
                ))}
              </div>
            ) : null}
            {applyResult ? (
              <div className="stack">
                <h4>Diff áp dụng (edit_version {applyResult.edit_version})</h4>
                <ul className="diff-list">
                  {applyResult.diff.map((entry, index) => (
                    <li key={index}>
                      <code>{entry.op}</code> {entry.node_id ?? entry.name ?? entry.field ?? ""}
                      {entry.kind ? ` (${entry.kind})` : ""}
                    </li>
                  ))}
                </ul>
                <button
                  type="button"
                  onClick={() =>
                    void navigate({
                      to: "/w/$workspaceId/cases/$caseId",
                      params: { workspaceId, caseId: applyResult.case_id },
                    })
                  }
                >
                  Mở ca trong editor
                </button>
              </div>
            ) : null}
          </section>
        </>
      ) : (
        <EmptyView
          title="Chọn một yêu cầu"
          hint="Chọn yêu cầu ở danh sách phía trên để xem revision, impact và đề xuất ca."
        />
      )}
    </div>
  );
}
