# AgentQA v2 — Spec sản phẩm & thiết kế kỹ thuật (Multi-Provider, Agent Runtime & Chat, In-App Live Browser, OpenCode-style UI)

- Ngày: 2026-12-12
- Phiên bản: 2.2-final-draft
- Trạng thái: Đã chốt toàn diện (Multi-Provider/BYOK, Agent Runtime 7 trụ cột, In-App Live Browser Viewport, UI v2 kiểu OpenCode Desktop), sẵn sàng triển khai
- Phạm vi: Mở rộng trên nền AgentQA 0.1.0 (Gói 01–09), không phá vỡ FR-01..51, NFR-01..12, AC-01..24 và khung nghiên cứu RQ1–RQ3
- ADR liên quan: [ADR 0004](../adr/0004-multi-provider-byok-chat-and-ui-v2.md)

---

## 1. Mục tiêu & Nguyên tắc bất biến

1. **Kiến trúc mở rộng theo dữ liệu, không vá chắp**: Mọi provider mới (built-in hoặc BYOK), skill, agent profile, custom command hay MCP server đều được khai báo theo schema chuẩn, đi qua cùng lớp bảo mật và ledger.
2. **Giữ trọn 5 lớp & ranh giới kiểm chứng độc lập**: `Contracts` ← `Models` ← `Agent` | `Verify` ← `Platform`. Không phá vỡ luật `import-linter`, không chạy Playwright trong tiến trình API, và không cho phép Chat/Agent tự kết luận Pass thay lớp `Verify`.
3. **Trung thực dữ liệu & tách biệt nghiên cứu**: Mọi lượt gọi model (Chat, Compaction, Tool, Authoring, Decision `structured_llm`) đều ghi `ModelCallRecord` với usage/price/provenance thật (thiếu giữ `unknown`, không ghi `0`). Research manifests (RQ1–RQ3) pin chặt `provider_id + model + decision_mode` và khoá cứng Human Takeover.
4. **Offline-first trong test tự động**: 100% unit/integration/UI E2E test dùng fake transport & fake MCP server; network guard chặn mọi egress ra ngoài trong test.

---

## 2. Hệ thống Multi-Provider, Decision Models & BYOK

### 2.1. Mô hình dữ liệu cốt lõi (`agentqa.contracts.providers`)

| Thực thể | Vai trò | Lưu trữ |
|---|---|---|
| `WireProtocol` | Giao thức truyền tải: `openai_chat`, `google_gemini`, `anthropic_messages`, `systemone` | Code enum (`contracts`) |
| `ProviderDefinition` | Khai báo catalog (id, display_name, roles `["llm"] \| ["decision"] \| ["llm", "decision"]`, default_driver, default_base_url, auth_scheme, curated_models, supports_model_discovery, is_custom) | Registry tĩnh (`models/catalog.py`) + custom records |
| `ProviderConnection` | Kết nối thực tế của Workspace (id, workspace_id, provider_id, label, driver, roles, base_url, credential_ref, custom_headers_meta, enabled_models, default_model, status, last_checked_at, capabilities_receipt) | PostgreSQL (`provider_connections`, có RLS) |
| `WorkspaceModelBinding` | Cấu hình mặc định của Workspace: `llm_connection_id`, `llm_model_id`, `decision_connection_id`, `decision_model_id` | PostgreSQL (`workspace_model_bindings`, có RLS) |

### 2.2. Danh mục Provider hỗ trợ (v2.0)

#### Nhóm A — LLM Providers (`GenerativeModelPort`)

| Provider ID | Tên hiển thị | Wire Driver | Base URL mặc định | Auth Header | Ghi chú |
|---|---|---|---|---|---|
| `opencode_go` | OpenCode Go | `openai_chat` | `https://opencode.ai/inference/go/openai/v1` | `Authorization: Bearer` + `x-opencode-session` | Giữ tương thích route cũ |
| `google_gemini` | Google Gemini | `google_gemini` | `https://generativelanguage.googleapis.com/v1beta` | `x-goog-api-key` | Hỗ trợ multimodal (text + image) & JSON schema native |
| `openai` | OpenAI | `openai_chat` | `https://api.openai.com/v1` | `Authorization: Bearer` | Hỗ trợ vision, JSON mode, discovery `/models` |
| `deepseek` | DeepSeek | `openai_chat` | `https://api.deepseek.com/v1` | `Authorization: Bearer` | Hỗ trợ `deepseek-chat`, `deepseek-reasoner` |
| `openrouter` | OpenRouter | `openai_chat` | `https://openrouter.ai/api/v1` | `Authorization: Bearer` (+ `HTTP-Referer`, `X-Title`) | Truy cập đa model + discovery `/models` |
| `commandcode` | Command Code | `openai_chat` | `https://api.commandcode.ai/provider/v1` | `Authorization: Bearer` | Giữ tương thích ADR-0003 |
| `custom` (BYOK) | Custom Provider (BYOK) | `openai_chat` hoặc `anthropic_messages` | Người dùng nhập | `Bearer` / `x-api-key` / Custom Header | Cho phép tạo nhiều connection BYOK độc lập |

#### Nhóm B — Decision Model Providers (`DecisionModelPort`)

| Provider ID | Tên hiển thị | Wire Driver | `decision_mode` | Base URL mặc định | Ghi chú |
|---|---|---|---|---|---|
| `opencode_zen` | OpenCode Zen (Jev) | `systemone` | `native_systemone` | `https://opencode.ai/zen/v1` | Mặc định `jev-1.13-free` (bổ sung `jev-1.14`, `gemini-decision-1`, `gpt-6-luna-decision`) |
| `opencode_go_decision` | OpenCode Go (Decision) | `systemone` | `native_systemone` | `https://opencode.ai/inference/go/systemone/v1` | Demo dùng `gemini-decision-2`. Tương thích `jev-1.14`, `gemini-decision-1`, `gpt-6-luna-decision` (không cần `x-opencode-session`) |
| `commandcode_decision` | Command Code (System One) | `systemone` | `native_systemone` | `https://api.commandcode.ai/provider/v1` | Mặc định `typesafe/jev` |
| `jev_direct` | Jev (Direct / Self-hosted) | `systemone` | `native_systemone` | Người dùng nhập | Endpoint Jev độc lập theo chuẩn `/systemone` |
| `google_gemini_decision` | Gemini Decision | `google_gemini` | `structured_llm` | `https://generativelanguage.googleapis.com/v1beta` | Dùng `StructuredDecisionAdapter`; có thể dùng chung key với `google_gemini` |
| `openrouter_decision` | OpenRouter Decision | `openai_chat` | `structured_llm` | `https://openrouter.ai/api/v1` | Dùng `StructuredDecisionAdapter` trên model bất kỳ qua OpenRouter |
| `custom` (BYOK) | Custom Decision (BYOK) | `systemone` hoặc `openai_chat` | `native_systemone` hoặc `structured_llm` | Người dùng nhập | Chọn chế độ wire khi tạo BYOK |

### 2.3. Hợp đồng `StructuredDecisionAdapter`
- Biên dịch `ChoiceQuestion`, `NoulQuestion`, `ScoreQuestion` sang JSON Schema nghiêm ngặt (`selected` thuộc `criteria`, `probabilities` chuẩn hoá tổng `1.0 ± 1e-6`, `scores` trong `[0, 1]`).
- Output sai JSON, thiếu khóa hoặc chọn ngoài `criteria` → fail-closed `ModelTransportError(ErrorCode.PROVIDER_INVALID_OUTPUT)` (retry có giới hạn, không bịa xác suất).
- Gắn `decision_mode: Literal["native_systemone", "structured_llm"]` trên mọi `DecisionResult` và `ModelCallRecord`.

### 2.4. Bảo mật Credential & Kết nối từ UI
- API key nhập qua dialog *Kết nối Provider* được mã hoá bằng **AES-GCM envelope** hiện có; API chỉ trả `key_hint` (`••••4a9f`), không có endpoint đọc raw key.
- `POST .../connections/{cid}/probe` kiểm tra kết nối, lưu `capabilities_receipt` (vision, structured_output, tool_calling, context_window, latency_ms) và tải danh sách model nếu provider hỗ trợ `/models`.
- `base_url` của BYOK phải vượt qua SSRF/egress guard của workspace.
- Fallback biến môi trường (`.env`) tự động kích hoạt ở local/CLI khi DB chưa có connection.

---

## 3. Nền tảng Agent Runtime & Chat toàn diện (`agentqa.platform.chat`)

### 3.1. Mô hình dữ liệu (`0016_agent_runtime_and_chat.py`, toàn bộ có RLS theo `workspace_id`)

| Bảng DB | Mục đích & trường chính |
|---|---|
| `workspace_agent_settings` | `workspace_id`, `instructions_markdown`, `default_profile_id`, `permission_rules` (JSONB allow/ask/deny), `compaction_threshold_pct` (mặc định `80`) |
| `workspace_skills` | `id`, `workspace_id`, `slug`, `name`, `description`, `allowed_tools` (JSONB), `body_markdown`, `enabled`, `source` (`builtin` \| `custom`), `version` |
| `workspace_agent_profiles` | `id`, `workspace_id`, `slug`, `name`, `description`, `base_mode` (`plan` \| `build`), `system_prompt`, `allowed_tools`, `default_skills`, `permission_overrides`, `preferred_llm_connection_id`, `preferred_llm_model_id`, `is_builtin` |
| `workspace_mcp_servers` | `id`, `workspace_id`, `name`, `transport` (`streamable_http` \| `sse`), `url`, `credential_ref`, `custom_headers_meta`, `enabled`, `discovered_tools` (JSONB), `status`, `last_synced_at` |
| `workspace_commands` | `id`, `workspace_id`, `slug`, `description`, `template_markdown`, `arg_schema` (JSONB), `default_profile_slug`, `enabled` |
| `chat_sessions` | `id`, `workspace_id`, `created_by`, `title`, `profile_id`, `mode` (`plan` \| `build`), `permission_overrides` (JSONB), `llm_connection_id`, `llm_model_id`, `decision_connection_id`, `decision_model_id`, `pinned_context` (JSONB), `active_skills` (JSONB), `compacted_summary` (TEXT), `compacted_up_to_seq` (INT), `context_tokens_used` (INT), `context_tokens_limit` (INT), `status`, `created_at`, `updated_at` |
| `chat_messages` | `id`, `session_id`, `seq` (monotonic), `role` (`user` \| `assistant` \| `system`), `parts` (JSONB: `text`, `reasoning`, `context_chip`, `attachment`, `skill_loaded`, `tool_call`, `tool_result`, `diff_proposal`, `run_card`, `verdict_card`, `compaction_marker`, `error`), `model_call_id` (FK ledger), `usage_snapshot`, `created_at` |
| `chat_tool_approvals` | `id`, `session_id`, `message_id`, `tool_call_id`, `tool_name`, `tool_source` (`builtin` \| `mcp`), `arguments_preview`, `risk_level` (`read` \| `write` \| `execute` \| `external`), `status` (`pending` \| `approved_once` \| `approved_session` \| `rejected` \| `expired`), `decided_by`, `decided_at` |

### 3.2. Trụ cột 1 — Tools & Output Spill (`platform/chat/tools.py`)
1. **Read & Analyze (`read`)**: `list_workspace_resources`, `get_requirement`, `get_case`, `get_suite`, `get_run_report`, `compare_runs`, `get_healing_candidates`, `read_artifact_excerpt`, `load_skill`.
2. **Interactive Authoring (`write`)**: `propose_case_create`, `propose_case_patch` (kiểm tra `edit_version` / `If-Match`), `propose_suite_update`, `propose_promote_case` (kiểm tra đủ source anchors).
3. **Live Browser & Run Execution (`execute`)**: `start_case_run`, `start_suite_run`, `start_adhoc_qa_run` (biên dịch ephemeral draft case → `RunCoordinator` → `Verify`), `cancel_active_run`.
4. **Tool Output Spill**: Output > `8 KB` tự động lưu vào `ArtifactStore`, chỉ đưa bản rút gọn + `artifact_ref` vào prompt.

### 3.3. Trụ cột 2 — Skills / QA Playbooks (`platform/chat/skills.py`)
- **5 Built-in QA Skills**: `smoke-audit`, `bug-triage`, `healing-review`, `case-authoring`, `regression-compare`.
- **Workspace Custom Skills**: CRUD & import/export file `SKILL.md` (YAML frontmatter `name`, `description`, `allowed_tools` + Markdown body).
- **Progressive Loading**: System prompt chỉ chứa `{slug, description}`; nội dung chi tiết chỉ nạp khi agent gọi `load_skill` hoặc user dùng `@skill:<slug>` / `/skill:<slug>`.

### 3.4. Trụ cột 3 — Context Engine, Attachments & Auto-Compaction
- 4 lớp lắp ráp ngữ cảnh: (1) System/Profile + Workspace Instructions, (2) Skill Index + Loaded Skills, (3) Pinned & `@` Mentions (`@case`, `@req`, `@suite`, `@run`, `@source`, `@skill`) + Attachments (ảnh chụp màn hình có kiểm tra vision capability, file log/HAR/PDF qua pipeline extraction), (4) Conversation History.
- **Context Window Meter**: Tính `context_tokens_used / context_tokens_limit` chi tiết theo từng lớp.
- **Auto-Compaction & `/compact`**: Nén tự động tại ngưỡng `compaction_threshold_pct` (80%), bảo toàn bắt buộc run IDs, verdicts, diffs và pinned context, ghi nhận chi phí vào `CallLedgerPort`.

### 3.5. Trụ cột 4 — Agent Profiles
- **4 Built-in Profiles**: `build` (QA Engineer), `plan` (QA Planner — chỉ đọc), `triage` (Bug Investigator), `author` (Test Author) + **Custom Profiles** của workspace.

### 3.6. Trụ cột 5 — Permissions Matrix
- Luật 3 trạng thái `allow` / `ask` / `deny` theo thứ tự ưu tiên: `profile.base_mode == "plan"` (chặn cứng write/execute/external-write) → `session.permission_overrides` → `profile.permission_overrides` → `workspace.permission_rules` → mặc định an toàn (`read=allow`, `write=ask`, `execute=ask`, `mcp.*=ask`).
- Approval Card hỗ trợ 3 hành động: `Cho phép 1 lần` | `Luôn cho phép trong phiên` | `Từ chối`.

### 3.7. Trụ cột 6 — MCP Client & Trụ cột 7 — Custom Slash Commands
- **MCP Client**: Remote MCP (`streamable_http` / `sse`), bắt buộc đi qua SSRF/egress guard + AES-GCM auth + Permissions Matrix + Output Spill; namespace `mcp.<server>.<tool>`.
- **Custom Slash Commands**: Lệnh hệ thống (`/plan`, `/build`, `/triage`, `/author`, `/compact`, `/run`, `/case`, `/compare`, `/heal`, `/skill`, `/clear`) + macro `/slug` của workspace có placeholder tham số (`{{url}}`, `{{run_id}}`, `{{args}}`).

### 3.8. Streaming SSE & Cancel Barrier
- `GET /api/v1/workspaces/{wid}/chat/sessions/{sid}/stream?after_seq=...` hỗ trợ reconnect bằng `seq`; `/cancel` hủy an toàn cả stream LLM và (tùy chọn) run đang chạy.

---

## 4. Giao diện v2 theo phong cách OpenCode Desktop (`apps/web`)

### 4.1. Design System Tokens (`apps/web/src/tokens/tokens.css`)
- **Dark (mặc định)**: `bg-deep: #080808`, `bg-base: #161616`, `bg-layer-01: #1d1d1d`, `bg-layer-02: #242424`, `bg-layer-03: #2e2e2e`, `text-base: #fafafa`, `text-muted: #aeaeae`, `border-subtle: rgba(255,255,255,0.08)`, `border-base: rgba(255,255,255,0.12)`, `accent: #3b82f6`.
- **Light** & **High Contrast (`[data-contrast="high"]`)**: Hỗ trợ đầy đủ cả 2 chế độ tương phản cao.
- **Typography**: `Inter` (`14px`) + `JetBrains Mono` / `Cascadia Code` (`12.5px`–`13px`), hairline borders `1px`, radius `6px/8px/10px`.

### 4.2. App Shell kiểu OpenCode Desktop
- **Collapsible Left Sidebar (`240px`/`52px`/mobile drawer)**: Workspace switcher → `+ Chat mới` → Phiên chat gần đây → nhóm điều hướng QA (*Tổng quan, Yêu cầu, Ca kiểm thử, Bộ ca, Lượt chạy, So sánh, Thực nghiệm*) → chân sidebar (*Providers*, *Cài đặt*, *Tài khoản*).
- **Titlebar (`44px`)**: toggle sidebar, breadcrumb động, **Command Palette (`Cmd/Ctrl+K`)**, toggle **Right Inspector Panel**.
- **Màn hình mặc định**: `/w/$workspaceId` mở thẳng **Chat** (empty state 3 quick actions); `/w/$workspaceId/overview` giữ trang Tổng quan.
- **Right Inspector Panel (3 tab)**: `Live Browser`, `Context & Skills`, `Evidence / Diff`.
- **Settings (6 mục con)**: `Providers`, `Agent & Skills`, `MCP & Quyền`, `Credentials`, `Workers & Health`, `Retention`.

---

### 4.3. Tiêu đề, trạng thái và số liệu QA

Tiêu đề của màn soạn ca, lượt chạy trực tiếp, chi tiết lượt chạy và kết quả thực nghiệm nằm ở dòng riêng. Thẻ trạng thái và dữ liệu nhận diện nằm ở dòng dưới, tự xuống hàng ở vùng hẹp. Thao tác chính có thể nằm cạnh tiêu đề hoặc chuyển xuống khi thiếu chỗ. Thẻ lượt chạy trong hội thoại cũng hiển thị tiêu đề trước thẻ trạng thái.

Biểu đồ thực nghiệm trình bày riêng khoảng dưới–trên của oracle và tỷ lệ đạt theo sản phẩm. Từng nhóm hiển thị cả hai giá trị dạng chữ, có ký hiệu `—` khi thiếu số liệu và thể hiện phần không chấm được theo số lượng hiện có.

## 5. Trình duyệt trực quan trong App (In-App Live Browser Viewport)

### 5.1. CDP Screencast Engine (`supervisor/runtime.py`, `platform/frames.py`, `api/streams.py`)
- Nâng cấp Browser Supervisor dùng **CDP `Page.startScreencast`** (format JPEG/WebP, chất lượng mặc định `75`, giới hạn tối đa `15 FPS` kèm backpressure ack `Page.screencastFrameAck`).
- Mỗi frame trước khi gửi qua WebSocket đều đi qua bộ **pixel masking** cho các phần tử nhạy cảm (password/secret/tainted regions) theo chính sách bảo mật hiện có.
- Gói tin WebSocket `/api/v1/workspaces/{wid}/runs/{rid}/browser-stream` mở rộng giao thức 2 chiều:
  - **Server → Client**:
    - `frame`: `{seq, format, data_b64, viewport, dpr, url, title, tabs[], active_tab_id}`
    - `action_overlay`: `{step_seq, action_kind, label, cursor: {x, y}, target_box: {x, y, w, h}, status: "targeting" | "acting" | "healing" | "passed" | "failed"}`
    - `control_state`: `{paused, takeover_active, takeover_by, read_only_reason}`
    - `picked_element`: `{descriptor: TargetDescriptor, preview_text, box}`
  - **Client → Server** (yêu cầu quyền `WORKSPACE_RUN` và không phải Research run):
    - `control`: `{op: "pause" | "resume" | "step" | "take_control" | "release_control"}`
    - `input`: `{kind: "mouse_move" | "mouse_down" | "mouse_up" | "wheel" | "key_down" | "key_up" | "type_text", ...}` (tọa độ chuẩn hoá theo viewport/DPR)
    - `navigate`: `{op: "goto" | "back" | "forward" | "reload" | "switch_tab", url?, tab_id?}`
    - `picker`: `{enabled: bool, x?, y?}`

### 5.2. Visual Action Overlay & Browser Chrome trên UI (`LiveBrowserViewport.tsx`)
- **Browser Chrome gọn gàng**: Nút `Back / Forward / Reload`, thanh **URL bar** (chỉ đọc khi Agent chạy, gõ được khi Human Takeover), thanh chuyển **Tab**, nút **Fit / 100%**, nút **Fullscreen / Pop-out** và thanh điều khiển **`Pause | Step | Take Control | Element Picker`**.
- **Lớp SVG Overlay theo thời gian thực**:
  - Con trỏ Agent di chuyển mượt bằng CSS transition đến tọa độ `(x, y)` + hiệu ứng click ripple.
  - Bounding box highlight quanh phần tử đích theo mã màu trạng thái (`blue` thao tác, `amber` healing, `green` assert pass, `red` assert fail) kèm nhãn ngắn gọn.
  - Khi bấm vào một bước đã hoàn thành trên **Chat Timeline** hoặc **Run Detail**, viewport hiển thị snapshot + overlay đúng tại bước đó (kèm nút quay lại Live).

### 5.3. Human Takeover, Element Picker & Ràng buộc Nghiên cứu
- **Human Takeover**:
  - Khi user bấm **Tiếp quản (`Take Control`)**, Agent tạm dừng vòng lặp (tôn trọng cancel/pause barrier), mở khóa input forwarding và thanh URL để user thao tác tay (đăng nhập, vượt CAPTCHA/2FA, kiểm tra DOM).
  - Mọi phiên can thiệp tay ghi `RunEvent(kind="human_intervention", actor=user_id, started_at, ended_at, action_count)` và đánh dấu `tainted_by_human = true` trên `RunResult`/báo cáo để giữ tính trung thực tuyệt đối.
  - **Khoá cứng Research Mode**: Các run thuộc Experiment/Calibration (RQ1–RQ3) trả `read_only_reason = "research_run"` và từ chối mọi lệnh `take_control`/`input`/`navigate` ngay ở backend.
- **Element Picker**:
  - Bật chế độ Picker cho phép rê chuột highlight phần tử trên trang trong app và click để trích `TargetDescriptor` (role, name, semantic locator, fallback selector) → bấm 1 nút để chèn thẳng vào **Chat Composer** hoặc **Case Editor**.
- **Tích hợp liền mạch**:
  - Dùng chung một component `LiveBrowserViewport` cho cả **Right Inspector Panel (tab `Live Browser`)** bên cạnh Chat, trang **`LiveRunPage`**, và **Interactive Browser Session** (mở nhanh trình duyệt trống từ Chat để vừa duyệt vừa test).

---

## 6. Tiêu chí nghiệm thu (V2 Acceptance Criteria)

Mọi tiêu chí kiểm chứng tự động bằng fake transport / fake MCP server / test DB (zero live API call trong CI):

| ID | Hạng mục | Tiêu chí đo/quan sát được |
|---|---|---|
| V2-AC-01 | Provider Registry | Đủ 6 LLM built-in (OpenCode Go, Gemini, OpenAI, DeepSeek, OpenRouter, Command Code), 5 Decision built-in (OpenCode Zen, Command Code, Jev Direct, Gemini Decision, OpenRouter Decision) và Custom BYOK |
| V2-AC-02 | Wire Drivers | 4 wire driver (`openai_chat`, `google_gemini`, `anthropic_messages`, `systemone`) có unit test đầy đủ về request, auth, usage parsing, error classification và retry |
| V2-AC-03 | Structured Decision | `StructuredDecisionAdapter` xử lý đúng `choice`/`noul`/`score`, chuẩn hoá xác suất, fail-closed khi sai schema/ngoài criteria, gắn `decision_mode="structured_llm"` |
| V2-AC-04 | Decoupled Routing | Chọn độc lập `(LLM connection, model)` × `(Decision connection, model)` và chạy kết hợp chéo thành công, ghi đúng provenance từng call |
| V2-AC-05 | BYOK & Security | Tạo/probe/rotate/revoke Custom Provider; key mã hoá AES-GCM; API chỉ trả `key_hint`; SSRF guard chặn IP nội bộ trái phép; 0 canary leak |
| V2-AC-06 | Research Isolation | Research manifests (RQ1–RQ3) & calibration từ chối chạy khi `decision_mode` hoặc `provider_id/model` không khớp (fail-closed) |
| V2-AC-07 | Backward Compatibility | Toàn bộ test Gói 01–09, `import-linter`, `export_schemas.py --check`, `check_plan_coverage.py` và 4 route cũ xanh 100% |
| V2-AC-08 | Chat & Runtime RLS | Toàn bộ bảng `workspace_*` và `chat_*` trong `0016` cô lập tuyệt đối bằng PostgreSQL RLS theo `workspace_id` |
| V2-AC-09 | Chat Streaming & Reconnect | SSE stream trả đủ event lifecycle; reconnect với `after_seq` không trùng/mất |
| V2-AC-10 | Profiles & Permissions | Chế độ `plan` chặn cứng write/execute/external-write ở backend; Permissions Matrix thực thi đúng `allow`/`ask`/`deny` và `approved_session` |
| V2-AC-11 | Chat Authoring | `propose_case_create`/`propose_case_patch` validate bằng Case Compiler, sinh diff preview, chỉ lưu khi Áp dụng và tôn trọng `If-Match` |
| V2-AC-12 | Chat Live Execution & Verify | `start_adhoc_qa_run`/`start_case_run` đi qua `RunCoordinator`, gắn `run_card`, mở Live Browser ở Right Inspector và trả Verdict độc lập từ `Verify` |
| V2-AC-13 | Skills Progressive Loading | Built-in + Custom Skills (`SKILL.md`) CRUD đầy đủ; system prompt chỉ chứa index ngắn, nội dung chi tiết chỉ nạp khi gọi `load_skill` hoặc `@skill` |
| V2-AC-14 | Context Engine & Compaction | Hydrate Workspace Instructions + `@` mentions + Attachments; Tool output > 8 KB tự spill sang `ArtifactStore`; Auto-compaction & `/compact` bảo toàn run IDs/verdicts/pinned context và ghi ledger |
| V2-AC-15 | MCP Client & Commands | Remote MCP (HTTP/SSE) đi qua SSRF guard + AES-GCM auth + Permissions Matrix; Custom Slash Commands expand tham số đúng |
| V2-AC-16 | UI v2 Shell & Tokens | Collapsible left sidebar, 44px titlebar, `Cmd/Ctrl+K`, Right Inspector (3 tab); Dark/Light/High Contrast & keyboard navigation đạt chuẩn |
| V2-AC-17 | UI Provider & Agent Config | Trang Settings đầy đủ `Providers`, `Agent & Skills`, `MCP & Quyền`; ModelPicker + Context Meter + Profile Picker trên composer đồng bộ tức thì |
| V2-AC-18 | Live Browser Screencast & Overlay | CDP Screencast phát frame masked + URL/tabs + `action_overlay` (con trỏ + bounding box) đồng bộ trên Right Inspector và `LiveRunPage` |
| V2-AC-19 | Human Takeover & Provenance | `Pause`/`Take Control`/`Resume` chuyển tiếp input chuột/phím/URL đúng tọa độ viewport; ghi `human_intervention` (`tainted_by_human=true`); từ chối cứng trên Research runs và role chỉ đọc |
| V2-AC-20 | Element Picker | Chấm phần tử trực tiếp trên `LiveBrowserViewport` trích được `TargetDescriptor` hợp lệ và chèn vào Chat Composer hoặc Case Editor |
| V2-AC-21 | UI Regression & E2E | Toàn bộ Vitest + 6 scenario UI E2E cũ + scenario mới (Provider/BYOK + Skills/Context/Permissions + Chat Live Run + Live Browser Takeover) xanh 100% |

## Phụ lục Session 1 — cấu hình và phạm vi xác minh

Workspace v2 giữ Research lock cho RQ1–RQ3 và ghi rõ đây là hạ tầng lịch sử. Bản Chat và demo mới dùng tên **LLM Agent** và **Decision–LLM Cascade**, giữ `jev_cascade` để đọc dữ liệu cũ. Binding mặc định của Session 1 là `opencode_go:deepseek-v4.1-flash` cho LLM và `opencode_go_decision:gemini-decision-2` cho Decision. Binding được ghi ở session/run/model ledger, không suy ra từ tên hiển thị.

SSE, reconnect, cancel, tool, approval, Verify, healing và Live Browser đều phải giữ model provenance và evidence. Với API thật, lưu ngân sách, usage/token, số gọi, latency, cache, phí hoặc trạng thái thiếu, mã session, threshold, claim và lệnh tái hiện. Từ chối khi model không pin đúng. G0–G2 chưa bao gồm đánh giá độc lập.

### Quản lý từng lượt Chat

Client gắn UUID trong `X-Chat-Message-Id` cho tin mới. API vẫn nhận yêu cầu từ client cũ thiếu header này. Composer xóa nội dung ngay khi gửi và giữ bản nháp theo workspace, phiên và bộ nhớ của trang. Nếu POST lỗi, client đối chiếu UUID với lịch sử. Chỉ khôi phục toàn bộ tin cũ khi xác định tin chưa lưu và người dùng chưa soạn nháp khác. Khi chưa thể xác nhận trạng thái, giao diện báo người dùng tải lại phiên. Hai tin giống nội dung nhưng khác UUID vẫn là hai tin riêng.

Trong một tiến trình API, mỗi phiên xử lý một lượt gửi hoặc duyệt tại một thời điểm. Một yêu cầu chờ duyệt ngăn tin mới cho đến khi người dùng duyệt, từ chối hoặc hủy. Khi hủy Chat, hệ thống hủy yêu cầu model đang chờ và từ chối các phê duyệt còn treo. Người dùng điều khiển lượt chạy đã khởi tạo bằng mã lượt chạy cụ thể. Hủy Chat không đảo ngược tác dụng của công cụ đã thực thi.

Chat không giới hạn số vòng gọi công cụ. Lời nhắc khuyến khích mô hình dùng kết quả đã có. Nếu mô hình vẫn gọi lại cùng công cụ, kể cả với cùng tham số trong một phản hồi hoặc qua nhiều vòng, hệ thống xử lý từng lệnh theo quyền và tham số của lệnh đó. Ví dụ, hai lần tra cứu hợp lệ phải trả về hai kết quả và mô hình vẫn có thể trả lời tiếp. Quyền duyệt một lần chỉ áp dụng cho lệnh đã duyệt.

Lượt Chat kết thúc khi mô hình trả lời xong, người dùng hủy hoặc xảy ra lỗi khiến hệ thống không thể tiếp tục. Khi cần phê duyệt, Chat tạm dừng để chờ quyết định. Hệ thống có thể nén lịch sử giữa các vòng để giữ phiên trong giới hạn ngữ cảnh.

Mỗi lần sinh hoặc nén có thời hạn 120 giây. Client chờ POST gửi, duyệt hoặc nén tối đa 150 giây. Đây là giới hạn vận hành, chưa phải kết quả đo hiệu năng. Khi xử lý nhiều công cụ, tổng thời gian của lượt có thể dài hơn thời hạn của client. Client phải đọc lại trạng thái đã lưu trước khi gửi lại.

SSE hỗ trợ `Last-Event-ID`. Sự kiện `snapshot` mang `latest_seq` và `completed_seq`. Giao diện lấy lịch sử đã ghi qua API và chỉ hiển thị trực tiếp phần sau mốc kết thúc. Nếu đứt kết nối, nhảy số hoặc máy chủ đặt lại bộ đếm, client đồng bộ lại. Bộ đệm SSE và tác vụ có thể hủy thuộc tiến trình API. Khi triển khai nhiều tiến trình cần điều phối phiên và trạng thái dùng chung.
