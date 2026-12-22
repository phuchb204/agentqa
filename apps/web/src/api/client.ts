import createClient from "openapi-fetch";

import type { paths } from "../generated/schema";
import type {
  ApplyResult,
  ArtifactSummary,
  AuthoringJob,
  BindResult,
  DiffEntry,
  Draft,
  DraftRun,
  SubmitRunResult,
  DiagnosticSummary,
  Entity,
  ExperimentExecuteSummary,
  ExperimentPresetInfo,
  ExperimentResults,
  ExperimentRevision,
  ExperimentRevisionList,
  FieldError,
  HealingRecord,
  Impact,
  IssuePackageSummary,
  Membership,
  Promotion,
  ReportSummary,
  RetentionStatus,
  RetentionSweepResult,
  Revision,
  RunComparison,
  RunDetail,
  RunList,
  CredentialReferenceSummary,
  CredentialRevokeInfo,
  CredentialVersionInfo,
  RunState,
  ScheduleOccurrence,
  ScheduleRevisionSummary,
  ScheduleSummary,
  SessionInfo,
  SourceDetail,
  SourceRevision,
  ProviderConnectionCreateInput,
  ProviderConnectionSpec,
  ProviderConnectionUpdateInput,
  ProviderDefinition,
  ProviderOAuthFlow,
  ProviderProbeResult,
  ProviderRole,
  Workspace,
  WorkspaceModelBinding,
  WorkspaceModelBindingUpdateInput,
  AgentBaseMode,
  AgentProfileCreateInput,
  AgentProfileSpec,
  ApprovalDecision,
  ChatApplyProposalResponse,
  ChatAttachment,
  ChatCompactResponse,
  ChatSessionDetailResponse,
  ChatSessionSpec,
  ChatTurnResponse,
  ContextPin,
  McpServerCreateInput,
  McpServerSpec,
  PermissionEffect,
  SkillCreateInput,
  SkillSpec,
  SkillUpdateInput,
  SlashCommandCreateInput,
  SlashCommandSpec,
  WorkspaceAgentSettings,
  WorkspaceAgentSettingsUpdateInput,
} from "./types";

export class ApiClientError extends Error {
  constructor(
    readonly status: number,
    readonly code: string,
    message: string,
    readonly fieldErrors: FieldError[] = [],
  ) {
    super(message);
    this.name = "ApiClientError";
  }
}

type ClientResult = { data?: unknown; error?: unknown; response: Response };

export type SitePage = {
  url: string;
  title: string;
  forms: number;
  controls: { role: string; name: string }[];
};
export interface ApiClient {
  createApplication(workspaceId: string, slug: string): Promise<Entity>;
  addEnvironment(
    workspaceId: string,
    appId: string,
    content: Record<string, unknown>,
  ): Promise<{ revision_id: string }>;
  exploreSite(
    workspaceId: string,
    envId: string,
  ): Promise<{ job_id: string; pages: SitePage[]; coverage_gaps: unknown[] }>;
  siteObservation(
    workspaceId: string,
    jobId: string,
  ): Promise<{ environment_revision_id: string; pages: SitePage[] }>;
  session(): Promise<SessionInfo | null>;
  authMode?(): Promise<{ local_auto_login: boolean }>;
  ensureCsrf(): Promise<void>;
  login(username: string, password: string): Promise<{ csrfToken: string; user: SessionInfo }>;
  localBootstrap(nonce: string): Promise<{ csrfToken: string; user: SessionInfo }>;
  localSession?(): Promise<{ csrfToken: string; user: SessionInfo } | null>;
  logout(): Promise<void>;
  listWorkspaces(): Promise<Workspace[]>;
  createWorkspace?(slug: string, name: string, folderPath?: string | null): Promise<Workspace>;
  renameWorkspace?(workspaceId: string, name: string): Promise<Workspace>;
  deleteWorkspace?(workspaceId: string): Promise<{ workspace_id: string; deleted: boolean }>;
  pickWorkspaceFolder?(): Promise<{ path: string | null; name: string | null }>;
  listMemberships(workspaceId: string): Promise<Membership[]>;
  listCases(workspaceId: string): Promise<Entity[]>;
  createCase(workspaceId: string, logicalKey: string): Promise<Entity>;
  getDraft(workspaceId: string, caseId: string): Promise<Draft | null>;
  saveDraft(
    workspaceId: string,
    caseId: string,
    content: unknown,
    editVersion: number,
  ): Promise<Draft>;
  promoteDraft(workspaceId: string, caseId: string, editVersion: number): Promise<Promotion>;
  listCaseRevisions(workspaceId: string, caseId: string): Promise<Revision[]>;
  confirmSources(
    workspaceId: string,
    caseId: string,
    names: string[],
    editVersion: number,
  ): Promise<Draft>;
  runDraft(
    workspaceId: string,
    caseId: string,
    idempotencyKey: string,
    environmentRevisionId?: string | null,
    policy?: string,
  ): Promise<DraftRun>;
  submitRun(
    workspaceId: string,
    body: {
      case_revision_ids?: string[];
      suite_revision_id?: string | null;
      environment_revision_id?: string | null;
      policy?: string;
      gate_profile?: string;
      idempotency_key?: string;
    },
  ): Promise<SubmitRunResult>;
  createAuthoringJob(workspaceId: string, payload: Record<string, unknown>): Promise<AuthoringJob>;
  getJob(workspaceId: string, jobId: string): Promise<AuthoringJob>;
  applyProposal(
    workspaceId: string,
    proposalId: string,
    caseId: string,
    editVersion: number,
  ): Promise<ApplyResult>;
  listRequirements(workspaceId: string): Promise<Entity[]>;
  createRequirement(workspaceId: string, logicalKey: string): Promise<Entity>;
  listRequirementRevisions(workspaceId: string, requirementId: string): Promise<Revision[]>;
  promoteRequirementRevision(
    workspaceId: string,
    requirementId: string,
    content: unknown,
  ): Promise<Promotion>;
  requirementImpact(workspaceId: string, requirementId: string): Promise<Impact>;
  listSources(workspaceId: string): Promise<Entity[]>;
  createSource(workspaceId: string, logicalKey: string): Promise<Entity>;
  uploadSource(
    workspaceId: string,
    sourceId: string,
    logicalKey: string,
    file: File,
  ): Promise<SourceDetail>;
  listSourceRevisions(workspaceId: string, sourceId: string): Promise<SourceRevision[]>;
  getSourceRevision(
    workspaceId: string,
    sourceId: string,
    revisionNo: number,
  ): Promise<SourceDetail>;
  listSuites(workspaceId: string): Promise<Entity[]>;
  createSuite(workspaceId: string, logicalKey: string): Promise<Entity>;
  listSuiteRevisions(workspaceId: string, suiteId: string): Promise<Revision[]>;
  promoteSuiteRevision(workspaceId: string, suiteId: string, content: unknown): Promise<Promotion>;
  bindSuite(workspaceId: string, suiteId: string, revisionId: string): Promise<BindResult>;
  listDatasets(workspaceId: string): Promise<Entity[]>;
  createDataset(workspaceId: string, logicalKey: string): Promise<Entity>;
  listDatasetRevisions(workspaceId: string, datasetId: string): Promise<Revision[]>;
  promoteDatasetRevision(
    workspaceId: string,
    datasetId: string,
    content: unknown,
  ): Promise<Promotion>;
  listFixtures(workspaceId: string): Promise<Entity[]>;
  listSchedules(workspaceId: string): Promise<ScheduleSummary[]>;
  createSchedule(workspaceId: string, logicalKey: string): Promise<ScheduleSummary>;
  addScheduleRevision(
    workspaceId: string,
    scheduleId: string,
    content: unknown,
  ): Promise<ScheduleRevisionSummary>;
  setScheduleEnabled(
    workspaceId: string,
    scheduleId: string,
    enabled: boolean,
  ): Promise<ScheduleSummary>;
  listScheduleOccurrences(workspaceId: string, scheduleId: string): Promise<ScheduleOccurrence[]>;
  listCredentialReferences(workspaceId: string): Promise<CredentialReferenceSummary[]>;
  createCredentialReference(
    workspaceId: string,
    credentialRef: string,
    envVarName: string,
  ): Promise<CredentialVersionInfo>;
  rotateCredentialReference(
    workspaceId: string,
    credentialRef: string,
    value: string,
  ): Promise<CredentialVersionInfo>;
  revokeCredentialReference(
    workspaceId: string,
    credentialRef: string,
    reason: string,
  ): Promise<CredentialRevokeInfo>;
  listApplications(workspaceId: string): Promise<Entity[]>;
  listEnvironmentRevisions(workspaceId: string, applicationId: string): Promise<Revision[]>;
  listRuns(
    workspaceId: string,
    filters: Record<string, string | boolean | undefined>,
  ): Promise<RunList>;
  getRunState(workspaceId: string, runId: string): Promise<RunState>;
  getRunDetail(workspaceId: string, runId: string): Promise<RunDetail>;
  listRunHealing(workspaceId: string, runId: string): Promise<HealingRecord[]>;
  createRunReport(workspaceId: string, runId: string, format: string): Promise<ReportSummary>;
  listRunReports(workspaceId: string, runId: string): Promise<ReportSummary[]>;
  reportContentUrl(workspaceId: string, reportId: string): string;
  createIssuePackage(workspaceId: string, runId: string): Promise<IssuePackageSummary>;
  issuePackageContentUrl(workspaceId: string, packageId: string): string;
  createRunDiagnostic(workspaceId: string, runId: string): Promise<DiagnosticSummary>;
  listRunDiagnostics(workspaceId: string, runId: string): Promise<DiagnosticSummary[]>;
  compareRuns(workspaceId: string, runId: string, against: string): Promise<RunComparison>;
  requestControl(
    workspaceId: string,
    runId: string,
    action: string,
  ): Promise<{ control_id: string; control_revision: number }>;
  getArtifact(workspaceId: string, artifactId: string): Promise<ArtifactSummary>;
  artifactContentUrl(workspaceId: string, artifactId: string): string;
  listExperimentPresets(workspaceId: string): Promise<ExperimentPresetInfo[]>;
  importExperimentPreset(workspaceId: string, presetId: string): Promise<ExperimentRevision>;
  listExperimentRevisions(workspaceId: string): Promise<ExperimentRevisionList>;
  createExperimentRevision(
    workspaceId: string,
    logicalKey: string,
    content: Record<string, unknown>,
  ): Promise<ExperimentRevision>;
  executeExperimentRevision(
    workspaceId: string,
    revisionId: string,
  ): Promise<ExperimentExecuteSummary>;
  getExperimentResults(workspaceId: string, revisionId: string): Promise<ExperimentResults>;
  getRetentionStatus(workspaceId: string): Promise<RetentionStatus>;
  sweepRetention(workspaceId: string): Promise<RetentionSweepResult>;
  listProviderCatalog(workspaceId: string, role?: ProviderRole): Promise<ProviderDefinition[]>;
  listProviderConnections(workspaceId: string): Promise<ProviderConnectionSpec[]>;
  createProviderConnection(
    workspaceId: string,
    body: ProviderConnectionCreateInput,
  ): Promise<ProviderConnectionSpec>;
  updateProviderConnection(
    workspaceId: string,
    connectionId: string,
    body: ProviderConnectionUpdateInput,
  ): Promise<ProviderConnectionSpec>;
  probeProviderConnection(workspaceId: string, connectionId: string): Promise<ProviderProbeResult>;
  rotateProviderConnection(
    workspaceId: string,
    connectionId: string,
    apiKey: string,
  ): Promise<ProviderConnectionSpec>;
  revokeProviderConnection(
    workspaceId: string,
    connectionId: string,
    reason?: string,
  ): Promise<ProviderConnectionSpec>;
  getModelBindings(workspaceId: string): Promise<WorkspaceModelBinding>;
  updateModelBindings(
    workspaceId: string,
    body: WorkspaceModelBindingUpdateInput,
  ): Promise<WorkspaceModelBinding>;
  startProviderOAuth(
    workspaceId: string,
    body: { provider_id: string; method_id: string; label?: string | null },
  ): Promise<ProviderOAuthFlow>;
  getProviderOAuthStatus(workspaceId: string, flowId: string): Promise<ProviderOAuthFlow>;
  cancelProviderOAuth(workspaceId: string, flowId: string): Promise<ProviderOAuthFlow>;
  getAgentSettings(workspaceId: string): Promise<WorkspaceAgentSettings>;
  updateAgentSettings(
    workspaceId: string,
    body: WorkspaceAgentSettingsUpdateInput,
  ): Promise<WorkspaceAgentSettings>;
  listAgentSkills(workspaceId: string): Promise<SkillSpec[]>;
  createAgentSkill(workspaceId: string, body: SkillCreateInput): Promise<SkillSpec>;
  importAgentSkill(workspaceId: string, skillMarkdown: string): Promise<SkillSpec>;
  exportAgentSkill(
    workspaceId: string,
    skillId: string,
  ): Promise<{ slug: string; skill_markdown: string }>;
  updateAgentSkill(
    workspaceId: string,
    skillId: string,
    body: SkillUpdateInput,
  ): Promise<SkillSpec>;
  deleteAgentSkill(workspaceId: string, skillId: string): Promise<void>;
  listAgentProfiles(workspaceId: string): Promise<AgentProfileSpec[]>;
  createAgentProfile(workspaceId: string, body: AgentProfileCreateInput): Promise<AgentProfileSpec>;
  deleteAgentProfile(workspaceId: string, profileId: string): Promise<void>;
  listMcpServers(workspaceId: string): Promise<McpServerSpec[]>;
  createMcpServer(workspaceId: string, body: McpServerCreateInput): Promise<McpServerSpec>;
  syncMcpServer(workspaceId: string, serverId: string): Promise<McpServerSpec>;
  updateMcpServer(
    workspaceId: string,
    serverId: string,
    body: { enabled?: boolean; url?: string },
  ): Promise<McpServerSpec>;
  deleteMcpServer(workspaceId: string, serverId: string): Promise<void>;
  listAgentCommands(workspaceId: string): Promise<SlashCommandSpec[]>;
  createAgentCommand(workspaceId: string, body: SlashCommandCreateInput): Promise<SlashCommandSpec>;
  deleteAgentCommand(workspaceId: string, commandId: string): Promise<void>;
  listChatSessions(workspaceId: string): Promise<ChatSessionSpec[]>;
  createChatSession(
    workspaceId: string,
    body?: {
      title?: string;
      profile_slug?: string;
      mode?: AgentBaseMode;
      llm_connection_id?: string | null;
      llm_model_id?: string | null;
      decision_connection_id?: string | null;
      decision_model_id?: string | null;
      pinned_context?: ContextPin[];
    },
  ): Promise<ChatSessionSpec>;
  getChatSession(workspaceId: string, sessionId: string): Promise<ChatSessionDetailResponse>;
  updateChatSession(
    workspaceId: string,
    sessionId: string,
    body: {
      title?: string;
      profile_slug?: string;
      mode?: AgentBaseMode;
      llm_connection_id?: string | null;
      llm_model_id?: string | null;
      pinned_context?: ContextPin[];
      active_skills?: string[];
      permission_overrides?: Record<string, PermissionEffect>;
    },
  ): Promise<ChatSessionSpec>;
  deleteChatSession(workspaceId: string, sessionId: string): Promise<void>;
  sendChatMessage(
    workspaceId: string,
    sessionId: string,
    body: {
      messageId?: string;
      content: string;
      attachments?: ChatAttachment[];
      pins?: ContextPin[];
      reasoning_variant?: string | null;
    },
  ): Promise<ChatTurnResponse>;
  resolveChatApproval(
    workspaceId: string,
    sessionId: string,
    approvalId: string,
    decision: ApprovalDecision,
  ): Promise<ChatTurnResponse>;
  compactChatSession(workspaceId: string, sessionId: string): Promise<ChatCompactResponse>;
  cancelChatSession(
    workspaceId: string,
    sessionId: string,
    activeRunId?: string | null,
  ): Promise<ChatSessionSpec>;
  applyChatProposal(
    workspaceId: string,
    sessionId: string,
    body: { kind: string; payload: Record<string, unknown>; expected_edit_version?: number | null },
    ifMatch?: number | null,
  ): Promise<ChatApplyProposalResponse>;
  chatStreamUrl(workspaceId: string, sessionId: string, afterSeq?: number): string;
}

function fieldErrorsFrom(error: unknown): FieldError[] {
  if (
    error &&
    typeof error === "object" &&
    Array.isArray((error as { field_errors?: unknown }).field_errors)
  ) {
    return (error as { field_errors: FieldError[] }).field_errors;
  }
  return [];
}

export function createApiClient(
  options: { getCsrf?: () => string | null; setCsrf?: (token: string) => void } = {},
): ApiClient {
  const client = createClient<paths>({ baseUrl: "", credentials: "include" });
  client.use({
    onRequest({ request }) {
      if (request.method !== "GET" && request.method !== "HEAD") {
        const token = options.getCsrf?.();
        if (token) {
          request.headers.set("X-CSRF-Token", token);
        }
      }
      return request;
    },
  });

  async function unwrap<T>(result: ClientResult): Promise<T> {
    if (!result.response.ok || result.error !== undefined) {
      const raw = result.error as
        | { code?: string; message?: string; detail?: unknown; error?: { message?: string } }
        | string
        | undefined;
      const body = typeof raw === "object" && raw !== null ? raw : {};
      const detailText =
        typeof body.detail === "string"
          ? body.detail
          : Array.isArray(body.detail)
            ? body.detail
                .map((item) =>
                  typeof item === "object" && item !== null && "msg" in item
                    ? String((item as { msg?: unknown }).msg ?? "")
                    : String(item),
                )
                .filter(Boolean)
                .join("; ")
            : undefined;
      const message =
        (typeof raw === "string" && raw.trim() ? raw.trim() : undefined) ??
        body.message ??
        body.error?.message ??
        detailText ??
        `Yêu cầu thất bại (HTTP ${result.response.status})`;
      throw new ApiClientError(
        result.response.status,
        body.code ?? "error",
        message,
        fieldErrorsFrom(result.error),
      );
    }
    return result.data as T;
  }

  function ifMatch(editVersion: number): Record<string, string> {
    return { "If-Match": `"${editVersion}"` };
  }

  async function ensureCsrf(): Promise<void> {
    const result = await client.POST("/api/v1/auth/csrf");
    const body = await unwrap<{ csrf_token: string }>(result);
    options.setCsrf?.(body.csrf_token);
  }

  async function withCsrfRetry<T>(operation: () => Promise<T>): Promise<T> {
    try {
      return await operation();
    } catch (error) {
      if (error instanceof ApiClientError && error.status === 403 && /csrf/i.test(error.message)) {
        await ensureCsrf();
        return await operation();
      }
      throw error;
    }
  }

  return {
    async authMode() {
      return unwrap<{ local_auto_login: boolean }>(await client.GET("/api/v1/auth/mode"));
    },
    async session() {
      const result = await client.GET("/api/v1/auth/session");
      if (result.response.status === 401) {
        return null;
      }
      const principal = await unwrap<{
        user_id: string;
        username: string;
        local_mode?: boolean;
      }>(result);
      return {
        user_id: principal.user_id,
        username: principal.username,
        local_mode: Boolean(principal.local_mode),
      };
    },
    ensureCsrf,
    async login(username, password) {
      const result = await client.POST("/api/v1/auth/login", { body: { username, password } });
      const body = await unwrap<{
        user_id: string;
        username: string;
        csrf_token: string | null;
        local_mode?: boolean;
      }>(result);
      return {
        csrfToken: body.csrf_token ?? "",
        user: {
          user_id: body.user_id,
          username: body.username,
          local_mode: Boolean(body.local_mode),
        },
      };
    },
    async localBootstrap(nonce) {
      const result = await client.POST("/api/v1/auth/local-bootstrap", { body: { nonce } });
      const body = await unwrap<{
        user_id: string;
        username: string;
        csrf_token: string | null;
        local_mode?: boolean;
      }>(result);
      return {
        csrfToken: body.csrf_token ?? "",
        user: {
          user_id: body.user_id,
          username: body.username,
          local_mode: Boolean(body.local_mode),
        },
      };
    },
    async localSession() {
      const result = await client.POST("/api/v1/auth/local-session");
      if (result.response.status === 403 || result.response.status === 404) {
        return null;
      }
      const body = await unwrap<{
        user_id: string;
        username: string;
        csrf_token: string | null;
        local_mode?: boolean;
      }>(result);
      return {
        csrfToken: body.csrf_token ?? "",
        user: {
          user_id: body.user_id,
          username: body.username,
          local_mode: Boolean(body.local_mode),
        },
      };
    },
    async logout() {
      await client.POST("/api/v1/auth/logout");
    },
    async listWorkspaces() {
      const result = await client.GET("/api/v1/workspaces");
      return unwrap<Workspace[]>(result);
    },
    async createWorkspace(slug, name, folderPath) {
      return withCsrfRetry(async () => {
        const result = await client.POST("/api/v1/workspaces", {
          body: { slug, name, folder_path: folderPath ?? null },
        });
        return unwrap<Workspace>(result);
      });
    },
    async renameWorkspace(workspaceId, name) {
      return withCsrfRetry(async () => {
        const result = await client.PATCH("/api/v1/workspaces/{workspace_id}", {
          params: { path: { workspace_id: workspaceId } },
          body: { name },
        });
        return unwrap<Workspace>(result);
      });
    },
    async deleteWorkspace(workspaceId) {
      return withCsrfRetry(async () => {
        const result = await client.DELETE("/api/v1/workspaces/{workspace_id}", {
          params: { path: { workspace_id: workspaceId } },
        });
        return unwrap<{ workspace_id: string; deleted: boolean }>(result);
      });
    },
    async pickWorkspaceFolder() {
      return withCsrfRetry(async () => {
        const result = await client.POST("/api/v1/workspaces/pick-folder");
        return unwrap<{ path: string | null; name: string | null }>(result);
      });
    },
    async listMemberships(workspaceId) {
      const result = await client.GET("/api/v1/workspaces/{workspace_id}/memberships", {
        params: { path: { workspace_id: workspaceId } },
      });
      return unwrap<Membership[]>(result);
    },
    async listCases(workspaceId) {
      const result = await client.GET("/api/v1/workspaces/{workspace_id}/cases", {
        params: { path: { workspace_id: workspaceId } },
      });
      return unwrap<Entity[]>(result);
    },
    async createCase(workspaceId, logicalKey) {
      const result = await client.POST("/api/v1/workspaces/{workspace_id}/cases", {
        params: { path: { workspace_id: workspaceId } },
        body: { logical_key: logicalKey },
      });
      return unwrap<Entity>(result);
    },
    async getDraft(workspaceId, caseId) {
      const result = await client.GET("/api/v1/workspaces/{workspace_id}/cases/{case_id}/draft", {
        params: { path: { workspace_id: workspaceId, case_id: caseId }, query: { optional: true } },
      });
      if (result.response.status === 204 || result.response.status === 404) {
        return null;
      }
      return unwrap<Draft>(result);
    },
    async saveDraft(workspaceId, caseId, content, editVersion) {
      const result = await client.PATCH("/api/v1/workspaces/{workspace_id}/cases/{case_id}/draft", {
        params: { path: { workspace_id: workspaceId, case_id: caseId } },
        body: { content: content as Record<string, unknown> },
        headers: ifMatch(editVersion),
      });
      return unwrap<Draft>(result);
    },
    async promoteDraft(workspaceId, caseId, editVersion) {
      const result = await client.POST(
        "/api/v1/workspaces/{workspace_id}/cases/{case_id}/draft/promote",
        {
          params: { path: { workspace_id: workspaceId, case_id: caseId } },
          headers: ifMatch(editVersion),
        },
      );
      return unwrap<Promotion>(result);
    },
    async listCaseRevisions(workspaceId, caseId) {
      const result = await client.GET(
        "/api/v1/workspaces/{workspace_id}/cases/{case_id}/revisions",
        {
          params: { path: { workspace_id: workspaceId, case_id: caseId } },
        },
      );
      return unwrap<Revision[]>(result);
    },
    async confirmSources(workspaceId, caseId, names, editVersion) {
      const result = await client.POST(
        "/api/v1/workspaces/{workspace_id}/cases/{case_id}/draft/confirm-sources",
        {
          params: { path: { workspace_id: workspaceId, case_id: caseId } },
          body: { source_names: names },
          headers: ifMatch(editVersion),
        },
      );
      const body = await unwrap<{
        entity_id: string;
        edit_version: number;
        content: Record<string, unknown>;
      }>(result);
      return {
        entity_id: body.entity_id,
        edit_version: body.edit_version,
        content: body.content,
        updated_by: "",
        updated_at: new Date().toISOString(),
      };
    },
    async runDraft(workspaceId, caseId, idempotencyKey, environmentRevisionId, policy) {
      const result = await client.POST(
        "/api/v1/workspaces/{workspace_id}/cases/{case_id}/draft/run",
        {
          params: { path: { workspace_id: workspaceId, case_id: caseId } },
          body: {
            idempotency_key: idempotencyKey,
            environment_revision_id: environmentRevisionId ?? null,
            gate_profile: "strict",
            policy: policy ?? "replay",
          },
        },
      );
      return unwrap<DraftRun>(result);
    },
    async submitRun(workspaceId, body) {
      return withCsrfRetry(async () => {
        const result = await client.POST("/api/v1/workspaces/{workspace_id}/runs", {
          params: { path: { workspace_id: workspaceId } },
          body: {
            case_revision_ids: body.case_revision_ids ?? [],
            suite_revision_id: body.suite_revision_id ?? null,
            environment_revision_id: body.environment_revision_id ?? null,
            policy: body.policy ?? "jev_cascade",
            gate_profile: body.gate_profile ?? "strict",
            budgets: {},
            provided_capabilities: [],
            idempotency_key: body.idempotency_key ?? crypto.randomUUID(),
          },
        });
        return unwrap<SubmitRunResult>(result);
      });
    },
    async createAuthoringJob(workspaceId, payload) {
      const result = await client.POST("/api/v1/workspaces/{workspace_id}/authoring-jobs", {
        params: { path: { workspace_id: workspaceId } },
        body: payload as never,
      });
      return unwrap<AuthoringJob>(result);
    },
    async getJob(workspaceId, jobId) {
      const result = await client.GET("/api/v1/workspaces/{workspace_id}/jobs/{job_id}", {
        params: { path: { workspace_id: workspaceId, job_id: jobId } },
      });
      return unwrap<AuthoringJob>(result);
    },
    async applyProposal(workspaceId, proposalId, caseId, editVersion) {
      const result = await client.POST(
        "/api/v1/workspaces/{workspace_id}/proposals/{proposal_id}/apply",
        {
          params: { path: { workspace_id: workspaceId, proposal_id: proposalId } },
          body: { case_id: caseId, expected_edit_version: editVersion },
          headers: ifMatch(editVersion),
        },
      );
      const body = await unwrap<{
        proposal_id: string;
        case_id: string;
        edit_version: number;
        content: Record<string, unknown>;
        diff: DiffEntry[];
      }>(result);
      return body;
    },
    async listRequirements(workspaceId) {
      const result = await client.GET("/api/v1/workspaces/{workspace_id}/{kind}s", {
        params: { path: { workspace_id: workspaceId, kind: "requirement" } },
      });
      return unwrap<Entity[]>(result);
    },
    async createRequirement(workspaceId, logicalKey) {
      const result = await client.POST("/api/v1/workspaces/{workspace_id}/{kind}s", {
        params: { path: { workspace_id: workspaceId, kind: "requirement" } },
        body: { logical_key: logicalKey },
      });
      return unwrap<Entity>(result);
    },
    async listRequirementRevisions(workspaceId, requirementId) {
      const result = await client.GET(
        "/api/v1/workspaces/{workspace_id}/{kind}s/{entity_id}/revisions",
        {
          params: {
            path: { workspace_id: workspaceId, kind: "requirement", entity_id: requirementId },
          },
        },
      );
      return unwrap<Revision[]>(result);
    },
    async promoteRequirementRevision(workspaceId, requirementId, content) {
      const result = await client.POST(
        "/api/v1/workspaces/{workspace_id}/{kind}s/{entity_id}/revisions",
        {
          params: {
            path: { workspace_id: workspaceId, kind: "requirement", entity_id: requirementId },
          },
          body: { content: content as Record<string, unknown> },
        },
      );
      return unwrap<Promotion>(result);
    },
    async requirementImpact(workspaceId, requirementId) {
      const result = await client.GET(
        "/api/v1/workspaces/{workspace_id}/requirements/{requirement_id}/impact",
        {
          params: { path: { workspace_id: workspaceId, requirement_id: requirementId } },
        },
      );
      return unwrap<Impact>(result);
    },
    async listSources(workspaceId) {
      const result = await client.GET("/api/v1/workspaces/{workspace_id}/sources", {
        params: { path: { workspace_id: workspaceId } },
      });
      return unwrap<Entity[]>(result);
    },
    async createSource(workspaceId, logicalKey) {
      const result = await client.POST("/api/v1/workspaces/{workspace_id}/sources", {
        params: { path: { workspace_id: workspaceId } },
        body: { logical_key: logicalKey },
      });
      return unwrap<Entity>(result);
    },
    async uploadSource(workspaceId, sourceId, logicalKey, file) {
      const form = new FormData();
      form.append("logical_key", logicalKey);
      form.append("file", file);
      const result = await client.POST(
        "/api/v1/workspaces/{workspace_id}/sources/{source_id}/revisions",
        {
          params: { path: { workspace_id: workspaceId, source_id: sourceId } },
          body: form as never,
          bodySerializer: (body) => body as unknown as FormData,
        },
      );
      return unwrap<SourceDetail>(result);
    },
    async listSourceRevisions(workspaceId, sourceId) {
      const result = await client.GET(
        "/api/v1/workspaces/{workspace_id}/sources/{source_id}/revisions",
        {
          params: { path: { workspace_id: workspaceId, source_id: sourceId } },
        },
      );
      return unwrap<SourceRevision[]>(result);
    },
    async getSourceRevision(workspaceId, sourceId, revisionNo) {
      const result = await client.GET(
        "/api/v1/workspaces/{workspace_id}/sources/{source_id}/revisions/{revision_no}",
        {
          params: {
            path: { workspace_id: workspaceId, source_id: sourceId, revision_no: revisionNo },
          },
        },
      );
      return unwrap<SourceDetail>(result);
    },
    async listSuites(workspaceId) {
      const result = await client.GET("/api/v1/workspaces/{workspace_id}/{kind}s", {
        params: { path: { workspace_id: workspaceId, kind: "suite" } },
      });
      return unwrap<Entity[]>(result);
    },
    async createSuite(workspaceId, logicalKey) {
      const result = await client.POST("/api/v1/workspaces/{workspace_id}/{kind}s", {
        params: { path: { workspace_id: workspaceId, kind: "suite" } },
        body: { logical_key: logicalKey },
      });
      return unwrap<Entity>(result);
    },
    async listSuiteRevisions(workspaceId, suiteId) {
      const result = await client.GET(
        "/api/v1/workspaces/{workspace_id}/{kind}s/{entity_id}/revisions",
        {
          params: { path: { workspace_id: workspaceId, kind: "suite", entity_id: suiteId } },
        },
      );
      return unwrap<Revision[]>(result);
    },
    async promoteSuiteRevision(workspaceId, suiteId, content) {
      const result = await client.POST(
        "/api/v1/workspaces/{workspace_id}/{kind}s/{entity_id}/revisions",
        {
          params: { path: { workspace_id: workspaceId, kind: "suite", entity_id: suiteId } },
          body: { content: content as Record<string, unknown> },
        },
      );
      return unwrap<Promotion>(result);
    },
    async bindSuite(workspaceId, suiteId, revisionId) {
      const result = await client.POST(
        "/api/v1/workspaces/{workspace_id}/suites/{suite_id}/revisions/{revision_id}/bind",
        {
          params: {
            path: { workspace_id: workspaceId, suite_id: suiteId, revision_id: revisionId },
          },
        },
      );
      return unwrap<BindResult>(result);
    },
    async listDatasets(workspaceId) {
      const result = await client.GET("/api/v1/workspaces/{workspace_id}/{kind}s", {
        params: { path: { workspace_id: workspaceId, kind: "dataset" } },
      });
      return unwrap<Entity[]>(result);
    },
    async createDataset(workspaceId, logicalKey) {
      const result = await client.POST("/api/v1/workspaces/{workspace_id}/{kind}s", {
        params: { path: { workspace_id: workspaceId, kind: "dataset" } },
        body: { logical_key: logicalKey },
      });
      return unwrap<Entity>(result);
    },
    async listDatasetRevisions(workspaceId, datasetId) {
      const result = await client.GET(
        "/api/v1/workspaces/{workspace_id}/{kind}s/{entity_id}/revisions",
        {
          params: { path: { workspace_id: workspaceId, kind: "dataset", entity_id: datasetId } },
        },
      );
      return unwrap<Revision[]>(result);
    },
    async promoteDatasetRevision(workspaceId, datasetId, content) {
      const result = await client.POST(
        "/api/v1/workspaces/{workspace_id}/{kind}s/{entity_id}/revisions",
        {
          params: { path: { workspace_id: workspaceId, kind: "dataset", entity_id: datasetId } },
          body: { content: content as Record<string, unknown> },
        },
      );
      return unwrap<Promotion>(result);
    },
    async listFixtures(workspaceId) {
      const result = await client.GET("/api/v1/workspaces/{workspace_id}/{kind}s", {
        params: { path: { workspace_id: workspaceId, kind: "fixture" } },
      });
      return unwrap<Entity[]>(result);
    },
    async listSchedules(workspaceId) {
      const result = await client.GET("/api/v1/workspaces/{workspace_id}/schedules", {
        params: { path: { workspace_id: workspaceId } },
      });
      const body = await unwrap<{ items: ScheduleSummary[] }>(result);
      return body.items;
    },
    async createSchedule(workspaceId, logicalKey) {
      const result = await client.POST("/api/v1/workspaces/{workspace_id}/schedules", {
        params: { path: { workspace_id: workspaceId } },
        body: { logical_key: logicalKey },
      });
      return unwrap<ScheduleSummary>(result);
    },
    async addScheduleRevision(workspaceId, scheduleId, content) {
      const result = await client.POST(
        "/api/v1/workspaces/{workspace_id}/schedules/{schedule_id}/revisions",
        {
          params: { path: { workspace_id: workspaceId, schedule_id: scheduleId } },
          body: { content: content as Record<string, unknown> },
        },
      );
      return unwrap<ScheduleRevisionSummary>(result);
    },
    async setScheduleEnabled(workspaceId, scheduleId, enabled) {
      const result = await client.POST(
        enabled
          ? "/api/v1/workspaces/{workspace_id}/schedules/{schedule_id}/enable"
          : "/api/v1/workspaces/{workspace_id}/schedules/{schedule_id}/disable",
        {
          params: { path: { workspace_id: workspaceId, schedule_id: scheduleId } },
        },
      );
      return unwrap<ScheduleSummary>(result);
    },
    async listScheduleOccurrences(workspaceId, scheduleId) {
      const result = await client.GET(
        "/api/v1/workspaces/{workspace_id}/schedules/{schedule_id}/occurrences",
        { params: { path: { workspace_id: workspaceId, schedule_id: scheduleId } } },
      );
      const body = await unwrap<{ items: ScheduleOccurrence[] }>(result);
      return body.items;
    },
    async listCredentialReferences(workspaceId) {
      const result = await client.GET("/api/v1/workspaces/{workspace_id}/credential-references", {
        params: { path: { workspace_id: workspaceId } },
      });
      const body = await unwrap<{ items: CredentialReferenceSummary[] }>(result);
      return body.items;
    },
    async createCredentialReference(workspaceId, credentialRef, envVarName) {
      const result = await client.POST("/api/v1/workspaces/{workspace_id}/credential-references", {
        params: { path: { workspace_id: workspaceId } },
        body: { credential_ref: credentialRef, env_var_name: envVarName },
      });
      return unwrap<CredentialVersionInfo>(result);
    },
    async rotateCredentialReference(workspaceId, credentialRef, value) {
      const result = await client.POST(
        "/api/v1/workspaces/{workspace_id}/credential-references/{credential_ref}/rotate",
        {
          params: { path: { workspace_id: workspaceId, credential_ref: credentialRef } },
          body: { value },
        },
      );
      return unwrap<CredentialVersionInfo>(result);
    },
    async revokeCredentialReference(workspaceId, credentialRef, reason) {
      const result = await client.POST(
        "/api/v1/workspaces/{workspace_id}/credential-references/{credential_ref}/revoke",
        {
          params: { path: { workspace_id: workspaceId, credential_ref: credentialRef } },
          body: { reason },
        },
      );
      return unwrap<CredentialRevokeInfo>(result);
    },
    async createApplication(workspaceId, slug) {
      return unwrap<Entity>(
        await client.POST("/api/v1/workspaces/{workspace_id}/applications", {
          params: { path: { workspace_id: workspaceId } },
          body: { slug, name: slug },
        }),
      );
    },
    async addEnvironment(workspaceId, appId, content) {
      return unwrap<{ revision_id: string }>(
        await client.POST(
          "/api/v1/workspaces/{workspace_id}/applications/{application_id}/environment-revisions",
          {
            params: { path: { workspace_id: workspaceId, application_id: appId } },
            body: { content },
          },
        ),
      );
    },
    async exploreSite(workspaceId, envId) {
      return unwrap<{ job_id: string; pages: SitePage[]; coverage_gaps: unknown[] }>(
        await client.POST("/api/v1/workspaces/{workspace_id}/exploration-jobs", {
          params: { path: { workspace_id: workspaceId } },
          body: {
            environment_revision_id: envId,
            goal: "Nhận diện trang và điều khiển công khai",
            max_pages: 5,
            max_depth: 1,
          },
        }),
      );
    },
    async siteObservation(workspaceId, jobId) {
      return unwrap<{ environment_revision_id: string; pages: SitePage[] }>(
        await client.GET("/api/v1/workspaces/{workspace_id}/exploration-jobs/{job_id}", {
          params: { path: { workspace_id: workspaceId, job_id: jobId } },
        }),
      );
    },
    async listApplications(workspaceId) {
      const result = await client.GET("/api/v1/workspaces/{workspace_id}/applications", {
        params: { path: { workspace_id: workspaceId } },
      });
      return unwrap<Entity[]>(result);
    },
    async listEnvironmentRevisions(workspaceId, applicationId) {
      const result = await client.GET(
        "/api/v1/workspaces/{workspace_id}/applications/{application_id}/environment-revisions",
        { params: { path: { workspace_id: workspaceId, application_id: applicationId } } },
      );
      return unwrap<Revision[]>(result);
    },
    async listRuns(workspaceId, filters) {
      const query: Record<string, string | number | boolean> = {};
      for (const [key, value] of Object.entries(filters)) {
        if (value === undefined || value === "" || value === null) {
          continue;
        }
        query[key] = value;
      }
      const result = await client.GET("/api/v1/workspaces/{workspace_id}/runs", {
        params: { path: { workspace_id: workspaceId }, query: query as never },
      });
      return unwrap<RunList>(result);
    },
    async getRunState(workspaceId, runId) {
      const result = await client.GET("/api/v1/workspaces/{workspace_id}/runs/{run_id}", {
        params: { path: { workspace_id: workspaceId, run_id: runId } },
      });
      return unwrap<RunState>(result);
    },
    async getRunDetail(workspaceId, runId) {
      const result = await client.GET("/api/v1/workspaces/{workspace_id}/runs/{run_id}/detail", {
        params: { path: { workspace_id: workspaceId, run_id: runId } },
      });
      return unwrap<RunDetail>(result);
    },
    async listRunHealing(workspaceId, runId) {
      const result = await client.GET("/api/v1/workspaces/{workspace_id}/runs/{run_id}/healing", {
        params: { path: { workspace_id: workspaceId, run_id: runId } },
      });
      const body = await unwrap<{ items: HealingRecord[] }>(result);
      return body.items;
    },
    async createRunReport(workspaceId, runId, format) {
      const result = await client.POST("/api/v1/workspaces/{workspace_id}/runs/{run_id}/reports", {
        params: { path: { workspace_id: workspaceId, run_id: runId } },
        body: { format },
      });
      return unwrap<ReportSummary>(result);
    },
    async listRunReports(workspaceId, runId) {
      const result = await client.GET("/api/v1/workspaces/{workspace_id}/runs/{run_id}/reports", {
        params: { path: { workspace_id: workspaceId, run_id: runId } },
      });
      const body = await unwrap<{ items: ReportSummary[] }>(result);
      return body.items;
    },
    reportContentUrl(workspaceId, reportId) {
      return `/api/v1/workspaces/${workspaceId}/reports/${reportId}/content`;
    },
    async createIssuePackage(workspaceId, runId) {
      const result = await client.POST(
        "/api/v1/workspaces/{workspace_id}/runs/{run_id}/issue-packages",
        {
          params: { path: { workspace_id: workspaceId, run_id: runId } },
        },
      );
      return unwrap<IssuePackageSummary>(result);
    },
    issuePackageContentUrl(workspaceId, packageId) {
      return `/api/v1/workspaces/${workspaceId}/issue-packages/${packageId}/content`;
    },
    async createRunDiagnostic(workspaceId, runId) {
      const result = await client.POST(
        "/api/v1/workspaces/{workspace_id}/runs/{run_id}/diagnostics",
        {
          params: { path: { workspace_id: workspaceId, run_id: runId } },
        },
      );
      return unwrap<DiagnosticSummary>(result);
    },
    async listRunDiagnostics(workspaceId, runId) {
      const result = await client.GET(
        "/api/v1/workspaces/{workspace_id}/runs/{run_id}/diagnostics",
        {
          params: { path: { workspace_id: workspaceId, run_id: runId } },
        },
      );
      const body = await unwrap<{ items: DiagnosticSummary[] }>(result);
      return body.items;
    },
    async compareRuns(workspaceId, runId, against) {
      const result = await client.GET(
        "/api/v1/workspaces/{workspace_id}/runs/{run_id}/comparison",
        {
          params: { path: { workspace_id: workspaceId, run_id: runId }, query: { against } },
        },
      );
      return unwrap<RunComparison>(result);
    },
    async requestControl(workspaceId, runId, action) {
      return withCsrfRetry(async () => {
        const result = await client.POST(
          "/api/v1/workspaces/{workspace_id}/runs/{run_id}/controls",
          {
            params: { path: { workspace_id: workspaceId, run_id: runId } },
            body: { action, reason: null } as never,
          },
        );
        return unwrap<{ control_id: string; control_revision: number }>(result);
      });
    },
    async getArtifact(workspaceId, artifactId) {
      const result = await client.GET("/api/v1/workspaces/{workspace_id}/artifacts/{artifact_id}", {
        params: { path: { workspace_id: workspaceId, artifact_id: artifactId } },
      });
      return unwrap<ArtifactSummary>(result);
    },
    artifactContentUrl(workspaceId, artifactId) {
      return `/api/v1/workspaces/${workspaceId}/artifacts/${artifactId}/content`;
    },
    async listExperimentPresets(workspaceId) {
      const result = await client.GET("/api/v1/workspaces/{workspace_id}/experiments/presets", {
        params: { path: { workspace_id: workspaceId } },
      });
      const body = await unwrap<{ items: ExperimentPresetInfo[] }>(result);
      return body.items;
    },
    async importExperimentPreset(workspaceId, presetId) {
      const result = await client.POST(
        "/api/v1/workspaces/{workspace_id}/experiments/import-preset",
        {
          params: { path: { workspace_id: workspaceId } },
          body: { preset_id: presetId },
        },
      );
      return unwrap<ExperimentRevision>(result);
    },
    async listExperimentRevisions(workspaceId) {
      const result = await client.GET("/api/v1/workspaces/{workspace_id}/experiments/revisions", {
        params: { path: { workspace_id: workspaceId } },
      });
      return unwrap<ExperimentRevisionList>(result);
    },
    async createExperimentRevision(workspaceId, logicalKey, content) {
      const result = await client.POST("/api/v1/workspaces/{workspace_id}/experiments/revisions", {
        params: { path: { workspace_id: workspaceId } },
        body: { logical_key: logicalKey, content } as never,
      });
      return unwrap<ExperimentRevision>(result);
    },
    async executeExperimentRevision(workspaceId, revisionId) {
      const result = await client.POST(
        "/api/v1/workspaces/{workspace_id}/experiments/revisions/{revision_id}/execute",
        { params: { path: { workspace_id: workspaceId, revision_id: revisionId } } },
      );
      return unwrap<ExperimentExecuteSummary>(result);
    },
    async getExperimentResults(workspaceId, revisionId) {
      const result = await client.GET(
        "/api/v1/workspaces/{workspace_id}/experiments/revisions/{revision_id}/results",
        { params: { path: { workspace_id: workspaceId, revision_id: revisionId } } },
      );
      return unwrap<ExperimentResults>(result);
    },
    async getRetentionStatus(workspaceId) {
      const result = await client.GET("/api/v1/workspaces/{workspace_id}/settings/retention", {
        params: { path: { workspace_id: workspaceId } },
      });
      return unwrap<RetentionStatus>(result);
    },
    async sweepRetention(workspaceId) {
      const result = await client.POST(
        "/api/v1/workspaces/{workspace_id}/settings/retention/sweep",
        {
          params: { path: { workspace_id: workspaceId } },
        },
      );
      return unwrap<RetentionSweepResult>(result);
    },
    async listProviderCatalog(workspaceId, role) {
      const result = await client.GET("/api/v1/workspaces/{workspace_id}/providers/catalog", {
        params: { path: { workspace_id: workspaceId }, query: role ? { role } : {} },
      });
      const body = await unwrap<{ items: ProviderDefinition[] }>(result);
      return body.items;
    },
    async listProviderConnections(workspaceId) {
      const result = await client.GET("/api/v1/workspaces/{workspace_id}/providers/connections", {
        params: { path: { workspace_id: workspaceId } },
      });
      const body = await unwrap<{ items: ProviderConnectionSpec[] }>(result);
      return body.items;
    },
    async createProviderConnection(workspaceId, body) {
      return withCsrfRetry(async () => {
        const result = await client.POST(
          "/api/v1/workspaces/{workspace_id}/providers/connections",
          {
            params: { path: { workspace_id: workspaceId } },
            body: {
              custom_headers_meta: [],
              enabled_models: [],
              ...body,
            } as never,
          },
        );
        return unwrap<ProviderConnectionSpec>(result);
      });
    },
    async updateProviderConnection(workspaceId, connectionId, body) {
      return withCsrfRetry(async () => {
        const result = await client.PATCH(
          "/api/v1/workspaces/{workspace_id}/providers/connections/{connection_id}",
          {
            params: { path: { workspace_id: workspaceId, connection_id: connectionId } },
            body: body as never,
          },
        );
        return unwrap<ProviderConnectionSpec>(result);
      });
    },
    async probeProviderConnection(workspaceId, connectionId) {
      return withCsrfRetry(async () => {
        const result = await client.POST(
          "/api/v1/workspaces/{workspace_id}/providers/connections/{connection_id}/probe",
          {
            params: { path: { workspace_id: workspaceId, connection_id: connectionId } },
          },
        );
        return unwrap<ProviderProbeResult>(result);
      });
    },
    async rotateProviderConnection(workspaceId, connectionId, apiKey) {
      return withCsrfRetry(async () => {
        const result = await client.POST(
          "/api/v1/workspaces/{workspace_id}/providers/connections/{connection_id}/rotate",
          {
            params: { path: { workspace_id: workspaceId, connection_id: connectionId } },
            body: { api_key: apiKey } as never,
          },
        );
        return unwrap<ProviderConnectionSpec>(result);
      });
    },
    async revokeProviderConnection(workspaceId, connectionId, reason = "owner revoke") {
      return withCsrfRetry(async () => {
        const result = await client.POST(
          "/api/v1/workspaces/{workspace_id}/providers/connections/{connection_id}/revoke",
          {
            params: { path: { workspace_id: workspaceId, connection_id: connectionId } },
            body: { reason } as never,
          },
        );
        return unwrap<ProviderConnectionSpec>(result);
      });
    },
    async getModelBindings(workspaceId) {
      const result = await client.GET("/api/v1/workspaces/{workspace_id}/providers/bindings", {
        params: { path: { workspace_id: workspaceId } },
      });
      return unwrap<WorkspaceModelBinding>(result);
    },
    async updateModelBindings(workspaceId, body) {
      return withCsrfRetry(async () => {
        const result = await client.PUT("/api/v1/workspaces/{workspace_id}/providers/bindings", {
          params: { path: { workspace_id: workspaceId } },
          body: body as never,
        });
        return unwrap<WorkspaceModelBinding>(result);
      });
    },
    async getAgentSettings(workspaceId) {
      const result = await client.GET("/api/v1/workspaces/{workspace_id}/agent/settings", {
        params: { path: { workspace_id: workspaceId } },
      });
      return unwrap<WorkspaceAgentSettings>(result);
    },
    async updateAgentSettings(workspaceId, body) {
      return withCsrfRetry(async () => {
        const result = await client.PUT("/api/v1/workspaces/{workspace_id}/agent/settings", {
          params: { path: { workspace_id: workspaceId } },
          body: body as never,
        });
        return unwrap<WorkspaceAgentSettings>(result);
      });
    },
    async listAgentSkills(workspaceId) {
      const result = await client.GET("/api/v1/workspaces/{workspace_id}/agent/skills", {
        params: { path: { workspace_id: workspaceId } },
      });
      const body = await unwrap<{ items: SkillSpec[] }>(result);
      return body.items;
    },
    async createAgentSkill(workspaceId, body) {
      return withCsrfRetry(async () => {
        const result = await client.POST("/api/v1/workspaces/{workspace_id}/agent/skills", {
          params: { path: { workspace_id: workspaceId } },
          body: { allowed_tools: [], enabled: true, ...body } as never,
        });
        return unwrap<SkillSpec>(result);
      });
    },
    async importAgentSkill(workspaceId, skillMarkdown) {
      return withCsrfRetry(async () => {
        const result = await client.POST("/api/v1/workspaces/{workspace_id}/agent/skills/import", {
          params: { path: { workspace_id: workspaceId } },
          body: { skill_markdown: skillMarkdown, enabled: true } as never,
        });
        return unwrap<SkillSpec>(result);
      });
    },
    async exportAgentSkill(workspaceId, skillId) {
      const result = await client.GET(
        "/api/v1/workspaces/{workspace_id}/agent/skills/{skill_id}/export",
        { params: { path: { workspace_id: workspaceId, skill_id: skillId } } },
      );
      return unwrap<{ slug: string; skill_markdown: string }>(result);
    },
    async updateAgentSkill(workspaceId, skillId, body) {
      return withCsrfRetry(async () => {
        const result = await client.PATCH(
          "/api/v1/workspaces/{workspace_id}/agent/skills/{skill_id}",
          {
            params: { path: { workspace_id: workspaceId, skill_id: skillId } },
            body: body as never,
          },
        );
        return unwrap<SkillSpec>(result);
      });
    },
    async deleteAgentSkill(workspaceId, skillId) {
      return withCsrfRetry(async () => {
        const result = await client.DELETE(
          "/api/v1/workspaces/{workspace_id}/agent/skills/{skill_id}",
          { params: { path: { workspace_id: workspaceId, skill_id: skillId } } },
        );
        await unwrap(result);
      });
    },
    async listAgentProfiles(workspaceId) {
      const result = await client.GET("/api/v1/workspaces/{workspace_id}/agent/profiles", {
        params: { path: { workspace_id: workspaceId } },
      });
      const body = await unwrap<{ items: AgentProfileSpec[] }>(result);
      return body.items;
    },
    async createAgentProfile(workspaceId, body) {
      return withCsrfRetry(async () => {
        const result = await client.POST("/api/v1/workspaces/{workspace_id}/agent/profiles", {
          params: { path: { workspace_id: workspaceId } },
          body: {
            description: "",
            base_mode: "build",
            system_prompt: "",
            allowed_tools: [],
            default_skills: [],
            permission_overrides: {},
            ...body,
          } as never,
        });
        return unwrap<AgentProfileSpec>(result);
      });
    },
    async deleteAgentProfile(workspaceId, profileId) {
      return withCsrfRetry(async () => {
        const result = await client.DELETE(
          "/api/v1/workspaces/{workspace_id}/agent/profiles/{profile_id}",
          { params: { path: { workspace_id: workspaceId, profile_id: profileId } } },
        );
        await unwrap(result);
      });
    },
    async listMcpServers(workspaceId) {
      const result = await client.GET("/api/v1/workspaces/{workspace_id}/agent/mcp-servers", {
        params: { path: { workspace_id: workspaceId } },
      });
      const body = await unwrap<{ items: McpServerSpec[] }>(result);
      return body.items;
    },
    async createMcpServer(workspaceId, body) {
      return withCsrfRetry(async () => {
        const result = await client.POST("/api/v1/workspaces/{workspace_id}/agent/mcp-servers", {
          params: { path: { workspace_id: workspaceId } },
          body: {
            transport: "streamable_http",
            custom_headers_meta: [],
            enabled: true,
            ...body,
          } as never,
        });
        return unwrap<McpServerSpec>(result);
      });
    },
    async syncMcpServer(workspaceId, serverId) {
      return withCsrfRetry(async () => {
        const result = await client.POST(
          "/api/v1/workspaces/{workspace_id}/agent/mcp-servers/{server_id}/sync",
          { params: { path: { workspace_id: workspaceId, server_id: serverId } } },
        );
        return unwrap<McpServerSpec>(result);
      });
    },
    async updateMcpServer(workspaceId, serverId, body) {
      return withCsrfRetry(async () => {
        const result = await client.PATCH(
          "/api/v1/workspaces/{workspace_id}/agent/mcp-servers/{server_id}",
          {
            params: { path: { workspace_id: workspaceId, server_id: serverId } },
            body: body as never,
          },
        );
        return unwrap<McpServerSpec>(result);
      });
    },
    async deleteMcpServer(workspaceId, serverId) {
      return withCsrfRetry(async () => {
        const result = await client.DELETE(
          "/api/v1/workspaces/{workspace_id}/agent/mcp-servers/{server_id}",
          { params: { path: { workspace_id: workspaceId, server_id: serverId } } },
        );
        await unwrap(result);
      });
    },
    async listAgentCommands(workspaceId) {
      const result = await client.GET("/api/v1/workspaces/{workspace_id}/agent/commands", {
        params: { path: { workspace_id: workspaceId } },
      });
      const body = await unwrap<{ items: SlashCommandSpec[] }>(result);
      return body.items;
    },
    async createAgentCommand(workspaceId, body) {
      return withCsrfRetry(async () => {
        const result = await client.POST("/api/v1/workspaces/{workspace_id}/agent/commands", {
          params: { path: { workspace_id: workspaceId } },
          body: {
            slug: body.slug,
            description: body.description,
            template_markdown: body.template_markdown,
            arg_schema: body.arg_schema ?? [],
            default_profile_slug: body.default_profile_slug ?? null,
            enabled: body.enabled ?? true,
          },
        });
        return unwrap<SlashCommandSpec>(result);
      });
    },
    async deleteAgentCommand(workspaceId, commandId) {
      return withCsrfRetry(async () => {
        const result = await client.DELETE(
          "/api/v1/workspaces/{workspace_id}/agent/commands/{command_id}",
          { params: { path: { workspace_id: workspaceId, command_id: commandId } } },
        );
        await unwrap(result);
      });
    },
    async listChatSessions(workspaceId) {
      const result = await client.GET("/api/v1/workspaces/{workspace_id}/chat/sessions", {
        params: { path: { workspace_id: workspaceId } },
      });
      const body = await unwrap<{ items: ChatSessionSpec[] }>(result);
      return body.items;
    },
    async createChatSession(workspaceId, body = {}) {
      return withCsrfRetry(async () => {
        const result = await client.POST("/api/v1/workspaces/{workspace_id}/chat/sessions", {
          signal: AbortSignal.timeout(15000),
          params: { path: { workspace_id: workspaceId } },
          body: {
            title: body.title ?? "Phiên chat mới",
            profile_slug: body.profile_slug ?? "build",
            llm_connection_id: body.llm_connection_id ?? null,
            llm_model_id: body.llm_model_id ?? null,
            decision_connection_id: body.decision_connection_id ?? null,
            decision_model_id: body.decision_model_id ?? null,
            pinned_context: body.pinned_context ?? [],
          },
        });
        return unwrap<ChatSessionSpec>(result);
      });
    },
    async getChatSession(workspaceId, sessionId) {
      const [sessionResult, messagesResult, approvalsResult] = await Promise.all([
        client.GET("/api/v1/workspaces/{workspace_id}/chat/sessions/{session_id}", {
          signal: AbortSignal.timeout(12000),
          params: { path: { workspace_id: workspaceId, session_id: sessionId } },
        }),
        client.GET("/api/v1/workspaces/{workspace_id}/chat/sessions/{session_id}/messages", {
          signal: AbortSignal.timeout(12000),
          params: { path: { workspace_id: workspaceId, session_id: sessionId } },
        }),
        client.GET("/api/v1/workspaces/{workspace_id}/chat/sessions/{session_id}/approvals", {
          signal: AbortSignal.timeout(12000),
          params: { path: { workspace_id: workspaceId, session_id: sessionId } },
        }),
      ]);
      const raw = await unwrap<ChatSessionDetailResponse | ChatSessionSpec>(sessionResult);
      if ("session" in raw && raw.session) {
        return raw;
      }
      const session = raw as ChatSessionSpec;
      const msgList = await unwrap<{ items?: ChatSessionDetailResponse["messages"] }>(
        messagesResult,
      );
      const approvalList = await unwrap<{ items?: ChatSessionDetailResponse["pending_approvals"] }>(
        approvalsResult,
      );
      const messages = msgList.items ?? [];
      const pendingApprovals = (approvalList.items ?? []).filter(
        (item) => item.status === "pending",
      );
      const tokensUsed = session.context_tokens_used ?? 0;
      const tokensLimit = session.context_tokens_limit || 128000;
      const usagePct = Math.min(100, Math.round((tokensUsed / tokensLimit) * 10000) / 100);
      return {
        session,
        messages,
        pending_approvals: pendingApprovals,
        meter: {
          tokens_used: tokensUsed,
          tokens_limit: tokensLimit,
          usage_pct: usagePct,
          threshold_pct: 80,
          should_compact: usagePct >= 80,
        },
      };
    },
    async updateChatSession(workspaceId, sessionId, body) {
      return withCsrfRetry(async () => {
        const result = await client.PATCH(
          "/api/v1/workspaces/{workspace_id}/chat/sessions/{session_id}",
          {
            params: { path: { workspace_id: workspaceId, session_id: sessionId } },
            body,
          },
        );
        return unwrap<ChatSessionSpec>(result);
      });
    },
    async deleteChatSession(workspaceId, sessionId) {
      return withCsrfRetry(async () => {
        const result = await client.DELETE(
          "/api/v1/workspaces/{workspace_id}/chat/sessions/{session_id}",
          { params: { path: { workspace_id: workspaceId, session_id: sessionId } } },
        );
        await unwrap(result);
      });
    },
    async sendChatMessage(workspaceId, sessionId, body) {
      return withCsrfRetry(async () => {
        const result = await client.POST(
          "/api/v1/workspaces/{workspace_id}/chat/sessions/{session_id}/messages",
          {
            signal: AbortSignal.timeout(150000),
            headers: body.messageId ? { "X-Chat-Message-Id": body.messageId } : {},
            params: { path: { workspace_id: workspaceId, session_id: sessionId } },
            body: {
              content: body.content,
              attachments: (body.attachments ?? []).map((att, idx) => ({
                attachment_id: att.attachment_id || `att-${Date.now()}-${idx}`,
                name: att.name,
                media_type: att.media_type,
                size_bytes: att.size_bytes,
                artifact_id: att.artifact_id ?? null,
                excerpt: att.excerpt ?? null,
                is_image: Boolean(att.is_image),
              })),
              pins: body.pins ?? [],
              reasoning_variant: body.reasoning_variant ?? null,
            },
          },
        );
        return unwrap<ChatTurnResponse>(result);
      });
    },
    async startProviderOAuth(workspaceId, body) {
      return withCsrfRetry(async () => {
        const result = await client.POST(
          "/api/v1/workspaces/{workspace_id}/providers/oauth/start",
          {
            params: { path: { workspace_id: workspaceId } },
            body: {
              provider_id: body.provider_id,
              method_id: body.method_id,
              label: body.label ?? null,
            },
          },
        );
        return unwrap<ProviderOAuthFlow>(result);
      });
    },
    async getProviderOAuthStatus(workspaceId, flowId) {
      const result = await client.GET(
        "/api/v1/workspaces/{workspace_id}/providers/oauth/{flow_id}",
        {
          params: { path: { workspace_id: workspaceId, flow_id: flowId } },
        },
      );
      return unwrap<ProviderOAuthFlow>(result);
    },
    async cancelProviderOAuth(workspaceId, flowId) {
      return withCsrfRetry(async () => {
        const result = await client.POST(
          "/api/v1/workspaces/{workspace_id}/providers/oauth/{flow_id}/cancel",
          {
            params: { path: { workspace_id: workspaceId, flow_id: flowId } },
          },
        );
        return unwrap<ProviderOAuthFlow>(result);
      });
    },
    async resolveChatApproval(workspaceId, sessionId, approvalId, decision) {
      return withCsrfRetry(async () => {
        const result = await client.POST(
          "/api/v1/workspaces/{workspace_id}/chat/sessions/{session_id}/approvals/{approval_id}",
          {
            signal: AbortSignal.timeout(150000),
            params: {
              path: {
                workspace_id: workspaceId,
                session_id: sessionId,
                approval_id: approvalId,
              },
            },
            body: { decision },
          },
        );
        return unwrap<ChatTurnResponse>(result);
      });
    },
    async compactChatSession(workspaceId, sessionId) {
      return withCsrfRetry(async () => {
        const result = await client.POST(
          "/api/v1/workspaces/{workspace_id}/chat/sessions/{session_id}/compact",
          {
            signal: AbortSignal.timeout(150000),
            params: { path: { workspace_id: workspaceId, session_id: sessionId } },
          },
        );
        return unwrap<ChatCompactResponse>(result);
      });
    },
    async cancelChatSession(workspaceId, sessionId, activeRunId) {
      return withCsrfRetry(async () => {
        const result = await client.POST(
          "/api/v1/workspaces/{workspace_id}/chat/sessions/{session_id}/cancel",
          {
            signal: AbortSignal.timeout(15000),
            params: { path: { workspace_id: workspaceId, session_id: sessionId } },
            body: activeRunId ? { active_run_id: activeRunId } : undefined,
          },
        );
        return unwrap<ChatSessionSpec>(result);
      });
    },
    async applyChatProposal(workspaceId, sessionId, body, ifMatch) {
      return withCsrfRetry(async () => {
        const headers: Record<string, string> = {};
        if (ifMatch !== undefined && ifMatch !== null) {
          headers["If-Match"] = `"${ifMatch}"`;
        }
        const result = await client.POST(
          "/api/v1/workspaces/{workspace_id}/chat/sessions/{session_id}/proposals/apply",
          {
            params: { path: { workspace_id: workspaceId, session_id: sessionId } },
            headers,
            body,
          },
        );
        return unwrap<ChatApplyProposalResponse>(result);
      });
    },
    chatStreamUrl(workspaceId, sessionId, afterSeq = 0) {
      return `/api/v1/workspaces/${workspaceId}/chat/sessions/${sessionId}/stream?after_seq=${afterSeq}&follow=true`;
    },
  };
}
