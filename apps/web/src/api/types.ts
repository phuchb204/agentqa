export interface Entity {
  id: string;
  logical_key: string;
}

export interface Workspace {
  id: string;
  slug: string;
  name: string;
}

export interface Membership {
  user_id: string;
  role: string;
  permission_flags: string[];
}

export interface SessionInfo {
  user_id: string;
  username: string;
  local_mode?: boolean;
}

export interface Revision {
  revision_id: string;
  entity_id: string;
  revision_no: number;
  content: Record<string, unknown>;
  content_digest: string;
  lifecycle: string;
  author: string;
  promoted_by?: string | null;
  promoted_at?: string | null;
  supersedes?: string | null;
  archived_at?: string | null;
}

export interface Draft {
  entity_id: string;
  edit_version: number;
  content: Record<string, unknown>;
  updated_by: string;
  updated_at: string;
}

export interface Promotion {
  revision_id: string;
  entity_id: string;
  revision_no: number;
  content_digest: string;
  promoted_by: string;
  promoted_at: string;
  supersedes?: string | null;
}

export interface ImpactLink {
  case_id: string;
  logical_key: string;
  case_revision_id: string;
  revision_no: number;
  needs_review: boolean;
  source_names: string[];
  affected_assertions: string[];
  affected_nodes: string[];
  review_marked_at: string | null;
}

export interface Impact {
  requirement_id: string;
  logical_key: string;
  latest_revision_no: number | null;
  links: ImpactLink[];
  coverage?: { statement: string; ready: string[]; drafts: string[] }[];
}

export interface SourceRevision {
  revision_id: string;
  source_id: string;
  logical_key: string;
  revision_no: number;
  filename: string;
  media_type: string;
  size_bytes: number;
  file_digest: string;
  privacy_class: string;
  state: string;
  unextractable_reason: string | null;
  created_at: string;
  segment_count: number;
}

export interface SourceSegment {
  ordinal: number;
  anchor: Record<string, unknown>;
  text: string;
  text_digest: string;
  privacy: string;
}

export interface SourceDetail {
  revision: SourceRevision;
  segments: SourceSegment[];
}

export interface ProposalProvenance {
  path: string;
  source: string;
  ref?: string | null;
}

export interface Proposal {
  proposal_id: string;
  job_id: string;
  title: string;
  case_kind: string;
  requirement_keys: string[];
  content: Record<string, unknown>;
  provenance: ProposalProvenance[];
  status: string;
  rejection_reason: string | null;
}

export interface AuthoringJob {
  job_id: string;
  kind: string;
  state: string;
  model_requested: string | null;
  error_reason: string | null;
  created_at: string;
  started_at: string | null;
  finished_at: string | null;
  proposals: Proposal[];
}

export interface DiffEntry {
  op: string;
  node_id?: string;
  name?: string;
  field?: string;
  kind?: string;
  before?: unknown;
  after?: unknown;
  provenance?: string;
  assertions_added?: string[];
  assertions_removed?: string[];
  assertions_changed?: string[];
}

export interface ApplyResult {
  proposal_id: string;
  case_id: string;
  edit_version: number;
  content: Record<string, unknown>;
  diff: DiffEntry[];
}

export interface DraftRun {
  run_id: string;
  snapshot_digest: string;
  provisional: boolean;
  blocked: boolean;
  planned_executions: number;
}

export interface SubmitRunResult {
  run_id: string;
  snapshot_digest: string;
  planned_executions: number;
  blocked: boolean;
  blocked_reasons: string[];
  status: string;
}

export interface BindExecution {
  execution_key: string;
  case_logical_key: string;
  case_revision_id: string | null;
  dataset_row_index: number | null;
  parameters: Record<string, unknown>;
}

export interface BindResult {
  suite_revision_id: string;
  suite_logical_key: string;
  fixture_refs: string[];
  executions: BindExecution[];
  facts: string[];
}

export interface CredentialReferenceSummary {
  credential_ref: string;
  version: number;
  kind: string;
  status: string;
  algorithm: string | null;
  rotated_from: string | null;
}

export interface CredentialVersionInfo {
  credential_ref: string;
  version: number;
  status: string;
}

export interface CredentialRevokeInfo {
  credential_ref: string;
  revoked_versions: number;
}

export interface ScheduleRevisionSummary {
  revision_id: string;
  revision_no: number;
  content: Record<string, unknown>;
}

export interface ScheduleSummary {
  schedule_id: string;
  logical_key: string;
  enabled: boolean;
  latest_revision: ScheduleRevisionSummary | null;
}

export interface ScheduleOccurrence {
  occurrence_id: string;
  schedule_id: string;
  schedule_revision_id: string;
  occurrence_key: string;
  local_wall_time: string;
  scheduled_at: string | null;
  fold: number;
  state: string;
  reason: string | null;
  run_id: string | null;
}

export interface FieldError {
  path: (string | number)[];
  code: string;
  message: string;
}

export interface RunListItem {
  run_id: string;
  status: string;
  verdict: string | null;
  gate: string | null;
  annotations: string[];
  reasons: string[];
  policy: string | null;
  observation_mode: string | null;
  environment_revision_id: string | null;
  created_at: string;
  finalized_at: string | null;
  executions: {
    execution_id: string;
    logical_key: string;
    status: string;
    verdict: string | null;
  }[];
}

export interface RunList {
  items: RunListItem[];
  next_cursor: string | null;
  total: number;
}

export interface AssertionDetail {
  checkpoint_id: string;
  assertion_id: string;
  result: string;
  proof: Record<string, unknown>;
}

export interface ExecutionDetail {
  execution_id: string;
  logical_key: string;
  status: string;
  verdict: string | null;
  assertions: AssertionDetail[];
}

export interface ArtifactSummary {
  artifact_id: string;
  kind: string;
  state: string;
  media_type: string | null;
  digest: string | null;
  redacted: boolean;
  unavailable_reason: string | null;
}

export interface RunDetail {
  run_id: string;
  status: string;
  verdict: string | null;
  gate: string | null;
  reasons: string[];
  annotations: string[];
  terminal: boolean;
  snapshot: {
    policy: string | null;
    observation_mode: string | null;
    gate_profile: string | null;
    cache_profile: string | null;
    calibration_ref: string | null;
    budgets: Record<string, number> | null;
    content_digests: string[];
    environment_revision: string | null;
    provisional: boolean;
  };
  executions: ExecutionDetail[];
  controls: {
    control_id: string;
    action: string;
    requested_at: string;
    effective_at: string | null;
    effective_reason: string | null;
  }[];
  artifacts: ArtifactSummary[];
  usage: {
    state: string;
    input_tokens: number;
    output_tokens: number;
    settled_calls: number;
    unknown_calls: number;
    cost_state: string;
    cost_total: string | null;
    cost_currency: string | null;
    cost_breakdown?: RunCost[];
  };
}

export interface ComparisonAssertion {
  checkpoint_id: string;
  assertion_id: string;
  aligned: boolean;
  a_status: string | null;
  b_status: string | null;
  a_expected: string | null;
  b_expected: string | null;
  a_observed: string | null;
  b_observed: string | null;
}

export interface Alignment {
  logical_key: string;
  aligned: boolean;
  reason: string | null;
  a_status: string | null;
  b_status: string | null;
  a_verdict: string | null;
  b_verdict: string | null;
  assertions: ComparisonAssertion[];
}

export interface RunComparison {
  run_a: string;
  run_b: string;
  config_diff: { field: string; a: unknown; b: unknown; equal: boolean }[];
  metrics: Record<
    string,
    {
      verdict: string | null;
      status: string;
      gate: string | null;
      usage_state: string;
      usage_input_tokens: number;
      usage_output_tokens: number;
      cost_state: string;
      cost_total: string | null;
      cost_currency: string | null;
      cost_breakdown?: RunCost[];
    }
  >;
  alignment: Alignment[];
}

export interface RunState {
  run_id: string;
  status: string;
  verdict: string | null;
  gate: string | null;
  reasons: string[];
  snapshot_digest: string | null;
  last_run_seq: number;
  executions: {
    execution_id: string;
    logical_key: string;
    status: string;
    verdict: string | null;
  }[];
  controls: {
    control_id: string;
    action: string;
    requested_at: string;
    effective_at: string | null;
    effective_reason: string | null;
  }[];
}

export interface RunEventView {
  event_id: string;
  run_seq: number;
  execution_id: string | null;
  execution_seq: number | null;
  type: string;
}

export interface ReportSummary {
  report_id: string;
  run_id: string;
  format: string;
  artifact_id: string;
  digest: string | null;
  media_type: string;
  created_at: string;
}

export interface DiagnosticSummary {
  diagnostic_id: string;
  run_id: string;
  state: string;
  label: string;
  explanation: string | null;
  confidence: string | null;
  evidence_refs: string[];
  model_call_id: string | null;
  created_at: string;
}

export interface IssuePackageSummary {
  package_id: string;
  run_id: string;
  artifact_id: string;
  digest: string | null;
  preview: Record<string, unknown>;
  created_at: string;
}

export interface HealingRecord {
  record_id: string;
  run_id: string;
  execution_id: string | null;
  attempt_id: string | null;
  actor: "action" | "evidence";
  node_id: string;
  opportunity_id: string;
  attempt_ref: string;
  decision: "recovered" | "refused";
  ranking: Record<string, unknown> | null;
  expected_signature: string | null;
  actual_signature: string | null;
  original_target: Record<string, unknown> | null;
  actual_target: Record<string, unknown> | null;
  dispatch_outcome: string | null;
  guard_checks: string[];
  postconditions_ok: boolean | null;
  refusal_reason: string | null;
  error: string | null;
  proposal: {
    node_id: string;
    intent: string;
    proposed: Record<string, unknown>;
    locator: { kind: string; value: string } | null;
    source_run_id: string | null;
  } | null;
  source_run_id: string | null;
  case_id: string | null;
  case_revision_id: string | null;
  recorded_at: string;
}

export interface ErrorShape {
  code: string;
  message: string;
  field_errors?: FieldError[];
}

export interface ExperimentRevision {
  revision_id: string;
  experiment_id: string;
  logical_key: string;
  revision_no: number;
  content_digest: string;
}

export interface ExperimentRevisionList {
  items: ExperimentRevision[];
}

export interface ExperimentExecuteSummary {
  revision_id: string;
  attempt_no: number;
  slots: number;
  completed: number;
  blocked: number;
  errors: number;
}

export interface ExperimentSlot {
  slot_key: string;
  arm_id: string;
  case_key: string;
  variant_token: string | null;
  data_row: string | null;
  repetition: number;
  attempt_no: number;
  status: "scheduled" | "running" | "completed" | "blocked" | "error";
  blocked_reason: string | null;
  run_id: string | null;
  scoring_id: string | null;
  payload: Record<string, unknown>;
}

export interface ExperimentAnalysisArm {
  slots_total: number;
  valid_scheduled: number;
  completed: number;
  blocked: number;
  errors: number;
  product_pass_rate: number | null;
  oracle: {
    known_true: number;
    known_false: number;
    unscorable: number;
    success_lower_bound: number | null;
    success_upper_bound: number | null;
    coverage: number | null;
    unscorable_ratio: number | null;
  };
  detection: {
    detected: number;
    missed: number;
    detection_ratio: number | null;
    not_applicable: boolean;
  };
  healing: {
    attempts: number;
    correct_heals: number;
    false_heals: number;
    refusals: number;
  };
  false_passes: number;
  usage: { calls: number; input_tokens: number; output_tokens: number; wall_time_seconds: number };
  confounds: {
    unverified_model_alias: string[];
    provider_cache_observed: boolean;
    cost_basis_mixed: boolean;
    cost_bases: string[];
  };
}

export interface ExperimentAnalysis {
  arms: Record<string, ExperimentAnalysisArm>;
  comparisons: Array<{
    left: string;
    right: string;
    pairs: number;
    estimate: number | null;
    lower: number | null;
    upper: number | null;
    sufficient_support: boolean;
    non_inferior?: boolean | null;
    non_inferiority_margin?: number;
  }>;
  metric_definitions: Record<string, string>;
  seeds: number[];
  charts: {
    oracle_success: Array<{ arm: string; lower: number | null; upper: number | null }>;
    false_heals: Array<{ arm: string; false_heals: number }>;
    wall_time: Array<{ arm: string; wall_time_seconds: number }>;
  };
}

export interface ExperimentResults {
  revision_id: string;
  content_digest: string;
  manifest: Record<string, unknown>;
  slots: ExperimentSlot[];
  analysis: ExperimentAnalysis;
}

export type ProviderRole = "llm" | "decision";

export type WireProtocol = "openai_chat" | "google_gemini" | "anthropic_messages" | "systemone";

export type AuthScheme = "bearer" | "x_goog_api_key" | "x_api_key" | "custom_header" | "none";

export type ProviderAuthMethodType = "api_key" | "oauth_browser" | "oauth_device" | "env" | "none";

export interface ProviderAuthMethod {
  method_id: string;
  type: ProviderAuthMethodType;
  label: string;
  description?: string | null;
}

export interface ProviderOAuthFlow {
  flow_id: string;
  provider_id: string;
  method_id: string;
  mode: string;
  status: "pending" | "completed" | "failed" | "cancelled" | string;
  authorize_url: string;
  instructions: string;
  user_code?: string | null;
  error?: string | null;
  connection?: ProviderConnectionSpec | null;
}

export type DecisionMode = "native_systemone" | "structured_llm";

export type ConnectionStatus = "active" | "degraded" | "error" | "disabled";

export interface ProviderModelInfo {
  model_id: string;
  display_name: string;
  roles: ProviderRole[];
  decision_mode?: DecisionMode | null;
  context_window?: number | null;
  supports_tool_calling: boolean;
  supports_structured_output: boolean;
  supports_vision: boolean;
  supported_variants?: string[];
}

export interface ProviderDefinition {
  provider_id: string;
  display_name: string;
  roles: ProviderRole[];
  default_driver: WireProtocol;
  supported_drivers: WireProtocol[];
  default_base_url?: string | null;
  auth_scheme: AuthScheme;
  auth_header: string;
  decision_mode?: DecisionMode | null;
  key_env?: string | null;
  base_url_env?: string | null;
  model_env?: string | null;
  curated_models: ProviderModelInfo[];
  auth_methods?: ProviderAuthMethod[];
  supports_model_discovery: boolean;
  is_custom: boolean;
  legacy_route?: string | null;
}

export interface ProviderCapabilitiesReceipt {
  ok: boolean;
  checked_at?: string | null;
  latency_ms?: number | null;
  discovered_models: string[];
  tool_calling: boolean;
  structured_output: boolean;
  vision: boolean;
  context_window?: number | null;
  error?: string | null;
}

export interface ProviderConnectionSpec {
  connection_id: string;
  workspace_id: string;
  provider_id: string;
  label: string;
  driver: WireProtocol;
  roles: ProviderRole[];
  base_url: string;
  auth_scheme: AuthScheme;
  auth_header_name?: string | null;
  credential_ref?: string | null;
  key_hint?: string | null;
  custom_headers_meta: string[];
  enabled_models: string[];
  default_model?: string | null;
  decision_mode?: DecisionMode | null;
  status: ConnectionStatus;
  capabilities_receipt?: ProviderCapabilitiesReceipt | null;
  last_checked_at?: string | null;
  created_at?: string | null;
  updated_at?: string | null;
}

export interface ProviderConnectionCreateInput {
  provider_id: string;
  label: string;
  api_key: string;
  driver?: WireProtocol | null;
  roles?: ProviderRole[] | null;
  base_url?: string | null;
  auth_scheme?: AuthScheme | null;
  auth_header_name?: string | null;
  custom_headers_meta?: string[];
  enabled_models?: string[];
  default_model?: string | null;
  decision_mode?: DecisionMode | null;
}

export interface ProviderConnectionUpdateInput {
  label?: string | null;
  base_url?: string | null;
  enabled_models?: string[] | null;
  default_model?: string | null;
  status?: ConnectionStatus | null;
  custom_headers_meta?: string[] | null;
}

export interface ProviderProbeResult {
  connection: ProviderConnectionSpec;
  receipt: ProviderCapabilitiesReceipt;
}

export interface WorkspaceModelBinding {
  workspace_id: string;
  llm_connection_id?: string | null;
  llm_model_id?: string | null;
  decision_connection_id?: string | null;
  decision_model_id?: string | null;
  updated_at?: string | null;
}

export interface WorkspaceModelBindingUpdateInput {
  llm_connection_id?: string | null;
  llm_model_id?: string | null;
  decision_connection_id?: string | null;
  decision_model_id?: string | null;
}

export type AgentBaseMode = "build" | "plan";

export type PermissionEffect = "allow" | "ask" | "deny";

export type SkillSource = "builtin" | "custom";

export type McpTransport = "streamable_http" | "sse";

export type McpServerStatus = "active" | "degraded" | "error" | "disabled";

export type ChatSessionStatus = "idle" | "running" | "waiting_approval" | "cancelled" | "error";

export type ChatMessageRole = "user" | "assistant" | "system";

export type ApprovalDecision = "approved_once" | "approved_session" | "rejected";

export type ApprovalStatus =
  "pending" | "approved_once" | "approved_session" | "rejected" | "expired";

export type MentionKind = "case" | "req" | "suite" | "run" | "source" | "skill";

export interface WorkspaceAgentSettings {
  workspace_id: string;
  instructions_markdown: string;
  default_profile_id?: string | null;
  default_profile_slug: string;
  permission_rules: Record<string, PermissionEffect>;
  compaction_threshold_pct: number;
  updated_at?: string | null;
}

export interface WorkspaceAgentSettingsUpdateInput {
  instructions_markdown?: string | null;
  default_profile_id?: string | null;
  default_profile_slug?: string | null;
  permission_rules?: Record<string, PermissionEffect> | null;
  compaction_threshold_pct?: number | null;
}

export interface SkillSpec {
  skill_id?: string | null;
  workspace_id?: string | null;
  slug: string;
  name: string;
  description: string;
  source: SkillSource;
  allowed_tools: string[];
  body_markdown: string;
  enabled: boolean;
  created_at?: string | null;
  updated_at?: string | null;
}

export interface SkillCreateInput {
  slug: string;
  name: string;
  description: string;
  allowed_tools?: string[];
  body_markdown: string;
  enabled?: boolean;
}

export interface SkillUpdateInput {
  name?: string | null;
  description?: string | null;
  allowed_tools?: string[] | null;
  body_markdown?: string | null;
  enabled?: boolean | null;
}

export interface AgentProfileSpec {
  profile_id?: string | null;
  workspace_id?: string | null;
  slug: string;
  name: string;
  description: string;
  base_mode: AgentBaseMode;
  is_builtin: boolean;
  system_prompt: string;
  allowed_tools: string[];
  default_skills: string[];
  permission_overrides: Record<string, PermissionEffect>;
  preferred_llm_connection_id?: string | null;
  preferred_llm_model_id?: string | null;
  created_at?: string | null;
  updated_at?: string | null;
}

export interface AgentProfileCreateInput {
  slug: string;
  name: string;
  description?: string;
  base_mode?: AgentBaseMode;
  system_prompt?: string;
  allowed_tools?: string[];
  default_skills?: string[];
  permission_overrides?: Record<string, PermissionEffect>;
  preferred_llm_connection_id?: string | null;
  preferred_llm_model_id?: string | null;
}

export interface McpToolDescriptor {
  name: string;
  description: string;
  input_schema: Record<string, unknown>;
}

export interface McpServerSpec {
  server_id: string;
  workspace_id: string;
  name: string;
  transport: McpTransport;
  url: string;
  auth_credential_ref?: string | null;
  custom_headers_meta: string[];
  discovered_tools: McpToolDescriptor[];
  status: McpServerStatus;
  enabled: boolean;
  last_synced_at?: string | null;
  last_error?: string | null;
  created_at?: string | null;
  updated_at?: string | null;
}

export interface McpServerCreateInput {
  name: string;
  transport?: McpTransport;
  url: string;
  auth_token?: string | null;
  custom_headers_meta?: string[];
  enabled?: boolean;
}

export interface CommandArgSpec {
  name: string;
  description: string;
  required: boolean;
  default?: string | null;
}

export interface SlashCommandSpec {
  command_id?: string | null;
  workspace_id?: string | null;
  slug: string;
  description: string;
  template_markdown: string;
  arg_schema: CommandArgSpec[];
  default_profile_slug?: string | null;
  is_system: boolean;
  enabled: boolean;
  created_at?: string | null;
  updated_at?: string | null;
}

export interface SlashCommandCreateInput {
  slug: string;
  description: string;
  template_markdown: string;
  arg_schema?: CommandArgSpec[];
  default_profile_slug?: string | null;
  enabled?: boolean;
}

export interface ContextPin {
  kind: MentionKind;
  ref_id: string;
  label: string;
}

export interface ChatAttachment {
  attachment_id?: string;
  name: string;
  media_type: string;
  size_bytes: number;
  artifact_id?: string | null;
  excerpt?: string | null;
  is_image: boolean;
  data_url?: string | null;
}

export interface ContextBreakdownLayer {
  layer: string;
  label: string;
  tokens: number;
}

export interface ChatMessagePart {
  type:
    | "text"
    | "reasoning"
    | "context_chip"
    | "attachment"
    | "skill_loaded"
    | "tool_call"
    | "tool_result"
    | "diff_proposal"
    | "run_card"
    | "verdict_card"
    | "approval_card"
    | "compaction_marker"
    | "error";
  text?: string | null;
  data: Record<string, unknown>;
}

export interface ChatSessionSpec {
  session_id: string;
  workspace_id: string;
  created_by?: string;
  title: string;
  profile_id?: string | null;
  profile_slug: string;
  mode: AgentBaseMode;
  llm_connection_id?: string | null;
  llm_model_id?: string | null;
  decision_connection_id?: string | null;
  decision_model_id?: string | null;
  status: ChatSessionStatus;
  pinned_context: ContextPin[];
  active_skills: string[];
  permission_overrides: Record<string, PermissionEffect>;
  compacted_summary?: string | null;
  compacted_up_to_seq: number;
  context_tokens_used: number;
  context_tokens_limit: number;
  created_at?: string | null;
  updated_at?: string | null;
}

export interface ChatMessageSpec {
  message_id: string;
  session_id: string;
  workspace_id: string;
  seq: number;
  role: ChatMessageRole;
  parts: ChatMessagePart[];
  model_call_id?: string | null;
  usage_snapshot?: Record<string, unknown> | null;
  created_at?: string | null;
}

export interface ToolApprovalSpec {
  approval_id: string;
  session_id: string;
  workspace_id: string;
  message_id?: string | null;
  tool_call_id: string;
  tool_name: string;
  tool_source: "builtin" | "mcp";
  risk_level: "read" | "write" | "execute" | "external";
  arguments_preview: Record<string, unknown>;
  status: ApprovalStatus;
  decided_by?: string | null;
  decided_at?: string | null;
  created_at?: string | null;
}

export interface ContextWindowMeter {
  tokens_used: number;
  tokens_limit: number;
  usage_pct: number;
  threshold_pct: number;
  should_compact: boolean;
  layers?: ContextBreakdownLayer[];
}

export interface ChatSessionDetailResponse {
  session: ChatSessionSpec;
  messages: ChatMessageSpec[];
  pending_approvals: ToolApprovalSpec[];
  meter: ContextWindowMeter;
}

export interface ChatTurnResponse {
  session: ChatSessionSpec;
  messages: ChatMessageSpec[];
  pending_approval?: ToolApprovalSpec | null;
  meter?: ContextWindowMeter | null;
  warnings: string[];
}

export interface ChatCompactResponse {
  session: ChatSessionSpec;
  summary: string;
  compacted_up_to_seq: number;
  tokens_before: number;
  tokens_after: number;
  preserved_run_ids?: string[];
  preserved_verdicts?: string[];
  preserved_diffs?: string[];
  preserved_pins?: string[];
}

export interface ChatApplyProposalResponse {
  applied: boolean;
  result: Record<string, unknown>;
}

export interface ExperimentPresetInfo {
  preset_id: string;
  filename: string;
  experiment_id: string;
  version: string;
  research_question: string;
  arms: number;
  cases: number;
}

export interface RetentionStatus {
  ttls_days: Record<string, number>;
  counts_by_class: Record<string, number>;
  orphan_count: number;
}

export interface RetentionSweepResult {
  expired: number;
  swept: number;
  orphan_count: number;
}

export type RunCost = {
  basis: string;
  state: string;
  total: string;
  currency: string;
};
