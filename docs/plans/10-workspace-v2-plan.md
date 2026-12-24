# Gói 10 — Triển khai v2: Multi-Provider + BYOK, OpenCode-style UI, Agent Runtime & In-App Live Browser

- Ngày: 2026-12-12
- Trạng thái: Kế hoạch triển khai bản hoàn chỉnh (P33–P46), sẵn sàng bắt đầu P33
- Nguồn: [ADR 0004](../adr/0004-multi-provider-byok-chat-and-ui-v2.md), [Workspace v2 Spec](../specs/workspace-v2-spec.md)
- Nhánh triển khai đề xuất: 4 PR tuần tự (`feat/v2-multi-provider`, `feat/v2-opencode-ui`, `feat/v2-agent-chat`, `feat/v2-live-browser`) — mỗi PR xanh 100% toàn bộ gates trước khi merge.

---

## Tổng quan phân chia đợt (4 Wave — 14 Task P33–P46)

```text
Wave 10A (Backend Multi-Provider & BYOK)
  P33 Contracts & Wire Drivers ──▶ P34 Structured Decision & Catalog ──▶ P35 DB/API Connections & Resolver
                                                                                    │
Wave 10B (UI v2 theo OpenCode Desktop)                                              ▼
  P36 Design Tokens & App Shell ──▶ P37 Provider Connect & Model Picker ──▶ P38 Đồng bộ màn hình QA hiện có
                                                                                    │
Wave 10C (Nền tảng Agent Runtime & Chat toàn diện)                                  ▼
  P39 Agent Runtime DB, Skills, Profiles & Permissions
   └──▶ P40 Context Engine, Compaction, MCP & Custom Commands
         └──▶ P41 Chat Orchestrator, Tools/Spill & SSE API
               └──▶ P42 Chat UI + Right Inspector ──▶ P43 Settings UI (Agent/Skills/MCP/Quyền)
                                                                                    │
Wave 10D (In-App Live Browser Viewport & Nghiệm thu tổng thể)                       ▼
  P44 Supervisor CDP Screencast, Action Overlay & Human Takeover WS
   └──▶ P45 LiveBrowserViewport UI (Overlay, Take Control, Element Picker)
         └──▶ P46 Full E2E, Canary Scan & Cập nhật Tài liệu
```

---

## Wave 10A — Multi-Provider Registry, Decision Adapters & BYOK

### P33 — Contracts Provider/Driver & 4 Wire Drivers chuẩn
- **Depends on:** Gói 09 (baseline hiện tại).
- **Files:**
  - `src/agentqa/contracts/providers.py` (mới), `src/agentqa/contracts/models.py` (thêm `decision_mode`, `provider_id`, `connection_id` optional tương thích ngược).
  - `src/agentqa/models/drivers/` (`openai_chat.py`, `google_gemini.py`, `anthropic_messages.py`, `systemone.py`).
  - `src/agentqa/models/catalog.py` (6 LLM built-in gồm OpenCode Go, Gemini, OpenAI, DeepSeek, OpenRouter, Command Code + 5 Decision built-in + BYOK).
  - `tests/models/test_drivers.py`, `tests/models/test_catalog.py`.
- **Công việc:**
  1. Định nghĩa `WireProtocol`, `ProviderRole`, `DecisionMode`, `ProviderDefinition`, `ProviderConnectionSpec`, `WorkspaceModelBinding`.
  2. Chuẩn hoá 4 wire driver trên HTTPX async dùng chung `RetryController`, `AttemptLedger`, `user_agent()`, `classify_http_status()` và redaction.
  3. Refactor `opencode_go.py`, `opencode_zen.py`, `commandcode.py` bọc trên wire driver mới để giữ tương thích 100%.
  4. Bổ sung `FakeProviderTransport` mô phỏng cả 4 driver cho test offline.
- **Verify:** `uv run --locked lint-imports`, `uv run --locked pytest tests/contracts tests/models -q`, `uv run --locked python tools/export_schemas.py --check`.

### P34 — `StructuredDecisionAdapter` & Provenance Guard cho Research
- **Depends on:** P33.
- **Files:**
  - `src/agentqa/models/structured_decision.py` (mới), `src/agentqa/models/factory.py`.
  - `src/agentqa/platform/calibration/models.py`, `src/agentqa/platform/experiments/manifests.py`.
  - `tests/models/test_structured_decision.py`, `tests/experiments/test_decision_mode_guard.py`.
- **Công việc:**
  1. Implement `StructuredDecisionAdapter` (`DecisionModelPort`): compile `choice`/`noul`/`score` sang JSON Schema chặt, chuẩn hoá xác suất, fail-closed khi sai schema hoặc lựa chọn ngoài `criteria`.
  2. Gắn `decision_mode = "structured_llm"` cho Gemini Decision, OpenRouter Decision, BYOK `openai_chat`; `native_systemone` cho OpenCode Zen, Command Code System One, Jev Direct, BYOK `systemone`.
  3. Enforce kiểm tra khớp `decision_mode` + `provider_id/model` trong calibration và RQ manifests (fail-closed).
- **Verify:** `uv run --locked pytest tests/models tests/agent tests/experiments tests/statistics -q`.

### P35 — DB Migration, Credential Integration, API & `ProviderResolver`
- **Depends on:** P34.
- **Files:**
  - `infra/migrations/versions/0015_provider_connections.py` (mới).
  - `src/agentqa/platform/storage/{tables,repositories}.py`.
  - `src/agentqa/platform/providers/` (`service.py`, `resolver.py`, `probe.py`).
  - `src/agentqa/platform/api/providers.py` (mới), `src/agentqa/platform/api/application.py`.
  - `src/agentqa/platform/runs/composition.py`, `src/agentqa/platform/authoring/service.py`.
  - `tests/platform/test_providers.py`, `tests/api/test_providers.py`, `tests/security/test_provider_byok_security.py`.
- **Công việc:**
  1. Tạo `provider_connections` và `workspace_model_bindings` có RLS theo `workspace_id`.
  2. Tích hợp AES-GCM envelope credential store (chỉ trả `key_hint`, rotation vô hiệu grant cũ), SSRF/egress guard cho BYOK `base_url`, và env-var fallback cho local/CLI.
  3. API đầy đủ (`/providers/catalog`, `/providers/connections`, `/connections/{cid}/probe`, `/providers/bindings`).
  4. Regen schemas + OpenAPI + TypeScript typed client.
- **Verify:** Toàn bộ Python gates + `tests/security` xanh 100%.

---

## Wave 10B — Redesign Giao diện theo phong cách OpenCode Desktop

### P36 — Design System v2 Tokens, App Shell & Command Palette
- **Depends on:** P35.
- **Files:**
  - `apps/web/src/tokens/tokens.css`, `apps/web/src/styles.css`.
  - `apps/web/src/app/shell/{Shell,Sidebar,Titlebar,CommandPalette,InspectorPanel}.tsx`, `Shell.test.tsx`.
  - `apps/web/src/app/router.tsx`.
- **Công việc:**
  1. Chuyển bảng màu & typography sang OpenCode v2 neutral palette (Dark mặc định, Light, High Contrast), hairline borders `1px`, Inter + Mono.
  2. Xây dựng Collapsible Left Sidebar (`240px`/`52px`/mobile drawer), Titlebar `44px`, Command Palette (`Cmd/Ctrl+K`), và Right Inspector Panel có 3 tab (`Live Browser`, `Context & Skills`, `Evidence / Diff`).
- **Verify:** `pnpm --dir apps/web lint && typecheck && test && build`.

### P37 — Trang Kết nối Provider & Model Picker kiểu OpenCode
- **Depends on:** P36.
- **Files:**
  - `apps/web/src/features/providers/` (`ProvidersPage.tsx`, `ConnectProviderDialog.tsx`, `CustomProviderForm.tsx`, `ModelPicker.tsx`, `ProvidersPage.test.tsx`).
  - `apps/web/src/features/settings/SettingsPage.tsx`, `apps/web/src/test-utils/fake-client.ts`.
- **Công việc:**
  1. Trang `Settings → Providers`: thanh Active LLM/Decision Binding, lọc `Tất cả | LLM | Decision`, 2 nhóm *Đã kết nối / Khả dụng*, nút `+ Custom Provider (BYOK)`.
  2. Modal Kết nối 1 bước (API key, Base URL, vai trò, Probe + model discovery) và Form BYOK (`openai_chat` / `anthropic_messages` / `systemone`).
  3. Component `ModelPicker` tái sử dụng (tìm kiếm nhanh, gắn nhãn `native`/`structured`).
- **Verify:** `pnpm --dir apps/web test`.

### P38 — Đồng bộ ngôn ngữ thiết kế cho toàn bộ màn hình QA hiện có
- **Depends on:** P37.
- **Files:** `apps/web/src/features/{workspace,requirements,cases,suites,live,runs,compare,experiments}/*.tsx`, `apps/web/src/components/*.tsx`, `tests/ui/*.py`, `tools/ui_harness/*.py`.
- **Công việc:** Đồng bộ layout, density, badge, states trên tất cả trang QA hiện có về tokens v2; giữ/cập nhật có kiểm soát `data-testid` và a11y.
- **Verify:** Vitest + `tools/run_ui_e2e.py` (6/6 scenario cũ xanh).

---

Kiểm tra các trang QA và thẻ hội thoại có trạng thái đặt cùng dòng tiêu đề. Dùng cấu trúc tổng quan chung cho các trang chi tiết, sau đó thay danh sách khoảng oracle lặp dưới biểu đồ bằng giá trị cạnh từng nhóm. Kiểm tra trên trình duyệt ở kích thước desktop và vùng nội dung hẹp, bao gồm theo dõi trực tiếp, hoàn tất, tiếp quản và khóa nghiên cứu.

## Wave 10C — Nền tảng Agent Runtime & Chat toàn diện (7 trụ cột)

### P39 — Agent Runtime Contracts, DB Migration, Skills, Profiles & Permissions
- **Depends on:** P35.
- **Files:**
  - `src/agentqa/contracts/{chat,agent_runtime}.py` (mới).
  - `infra/migrations/versions/0016_agent_runtime_and_chat.py` (mới).
  - `src/agentqa/platform/chat/` (`repository.py`, `skills.py`, `profiles.py`, `permissions.py`).
  - `tests/platform/test_skills_profiles_permissions.py`, `tests/database/test_chat_rls.py`.
- **Công việc:**
  1. Migration tạo toàn bộ bảng `workspace_agent_settings`, `workspace_skills`, `workspace_agent_profiles`, `workspace_mcp_servers`, `workspace_commands`, `chat_sessions`, `chat_messages`, `chat_tool_approvals` kèm RLS theo `workspace_id`.
  2. Cài đặt 5 Built-in QA Skills + parser/validator `SKILL.md` frontmatter cho Custom Skills.
  3. Cài đặt 4 Built-in Agent Profiles (`build`, `plan`, `triage`, `author`) + Custom Profiles.
  4. Cài đặt `PermissionEvaluator` (`allow` / `ask` / `deny`).
- **Verify:** `uv run --locked pytest tests/platform/test_skills_profiles_permissions.py tests/database/test_chat_rls.py -q`.

### P40 — Context Engine, Auto-Compaction, MCP Client & Custom Slash Commands
- **Depends on:** P39.
- **Files:**
  - `src/agentqa/platform/chat/` (`context.py`, `compaction.py`, `mcp.py`, `commands.py`, `output_spill.py`).
  - `tests/platform/test_context_compaction.py`, `tests/platform/test_mcp_and_commands.py`, `tests/security/test_mcp_ssrf.py`.
- **Công việc:**
  1. `ContextAssembler` (4 lớp + Context Window Meter breakdown) & `CompactionService` (`/compact` + auto-compact tại 80%).
  2. `ToolOutputSpiller` (spill > `8 KB` sang `ArtifactStore`).
  3. `McpClientService` (remote HTTP/SSE + SSRF guard + AES-GCM auth + tool discovery) & `CommandExpander`.
- **Verify:** `uv run --locked pytest tests/platform/test_context_compaction.py tests/platform/test_mcp_and_commands.py tests/security/test_mcp_ssrf.py -q`.

### P41 — Chat Tool Runtime, Orchestrator & REST/SSE API
- **Depends on:** P40.
- **Files:**
  - `src/agentqa/platform/chat/` (`tools.py`, `service.py`).
  - `src/agentqa/platform/api/{chat,agent_runtime}.py` (mới), `src/agentqa/platform/api/application.py`.
  - `tests/api/test_chat.py`, `tests/api/test_agent_runtime.py`, `tests/integration/test_chat_to_run.py`.
- **Công việc:**
  1. Implement 3 nhóm built-in QA tools + điều phối MCP tools qua `PermissionEvaluator` và `ToolOutputSpiller`.
  2. `ChatOrchestrator` (multi-turn, SSE streaming có `seq` & reconnect, approval pause/resume, cancel barrier, `start_adhoc_qa_run` qua `RunCoordinator` + `Verify`, ledger).
  3. Expose toàn bộ REST/SSE APIs + regen schemas/client.
  4. Bỏ cơ chế lọc lệnh theo tên và tham số trong bộ điều phối Chat, giữ lời nhắc tận dụng kết quả đã có. Kiểm tra qua API với mô hình giả theo V2-AC-09 và V2-AC-10. Mỗi lần tra cứu hợp lệ phải có kết quả riêng, kể cả khi gọi lặp trong cùng phản hồi hoặc qua nhiều vòng. Sau khi duyệt một lần, lệnh tiếp theo cần quyền tương tự phải được duyệt riêng.
- **Verify:** `uv run --locked pytest tests/api/test_chat.py tests/api/test_agent_runtime.py tests/integration/test_chat_to_run.py -q`, `uv run --locked python tools/export_schemas.py --check`.

### P42 — Giao diện Chat toàn diện & Right Inspector (3 tab)
- **Depends on:** P38, P41.
- **Files:**
  - `apps/web/src/features/chat/` (`ChatPage.tsx`, `ChatTimeline.tsx`, `ChatComposer.tsx`, `MentionPopover.tsx`, `SlashCommandMenu.tsx`, `AttachmentBar.tsx`, `ContextMeter.tsx`, `ToolStepCard.tsx`, `ApprovalCard.tsx`, `InlineRunCard.tsx`, `DiffProposalCard.tsx`, `useChatStream.ts`, `ChatPage.test.tsx`).
  - `apps/web/src/app/shell/{Sidebar,InspectorPanel}.tsx`.
- **Công việc:** Màn hình Chat mặc định, Sidebar phiên chat thật, Composer đầy đủ (`Profile | Model | @ | / | 📎 | Context Meter % | Send/Stop`), Rich Cards, nối 3 tab Right Inspector.
- **Verify:** `pnpm --dir apps/web lint && typecheck && test && build`.

### P43 — Giao diện Quản lý Agent, Skills, MCP & Permissions Matrix
- **Depends on:** P42.
- **Files:**
  - `apps/web/src/features/agent-config/` (`AgentSettingsPage.tsx`, `InstructionsEditor.tsx`, `SkillsManager.tsx`, `ProfilesManager.tsx`, `CommandsManager.tsx`, `McpServersManager.tsx`, `PermissionsMatrix.tsx`, `AgentSettingsPage.test.tsx`).
  - `apps/web/src/features/settings/SettingsPage.tsx`.
- **Công việc:** Tab `Agent & Skills` (Instructions, Skills CRUD/import `SKILL.md`, Profiles, Commands) và Tab `MCP & Quyền` (MCP Servers + Permissions Matrix `allow/ask/deny`).
- **Verify:** `pnpm --dir apps/web test && build`.

---

## Wave 10D — In-App Live Browser Viewport & Nghiệm thu tổng thể

### P44 — Supervisor CDP Screencast, Action Overlay & Human Takeover WS
- **Depends on:** P41.
- **Files:**
  - `src/agentqa/platform/supervisor/{runtime,commands,server}.py`
  - `src/agentqa/platform/frames.py`, `src/agentqa/platform/api/streams.py`, `src/agentqa/platform/runs/coordinator.py`.
  - `tests/browser/test_screencast_and_takeover.py`, `tests/api/test_browser_stream.py`.
- **Công việc:**
  1. Bật **CDP `Page.startScreencast`** (JPEG/WebP 10–15 FPS có backpressure ack + pixel masking vùng nhạy cảm) trong Browser Supervisor, gửi kèm `url`, `title`, `tabs`, `active_tab_id`.
  2. Phát sự kiện `action_overlay` (cursor `(x, y)`, bounding box mục tiêu, nhãn hành động, trạng thái `targeting/acting/healing/passed/failed`) đồng bộ từ Agent/Coordinator.
  3. Mở giao thức WebSocket 2 chiều cho `pause`/`resume`/`step`/`take_control`/`release_control`, chuyển tiếp input chuột/phím/URL (có kiểm tra RBAC `WORKSPACE_RUN`), và **Element Picker** trả `TargetDescriptor`.
  4. Ghi `RunEvent(kind="human_intervention")` (`tainted_by_human=true`) khi có can thiệp tay; từ chối cứng mọi lệnh điều khiển trên Research runs (RQ1–RQ3).
- **Verify:** `uv run --locked pytest tests/browser/test_screencast_and_takeover.py tests/api/test_browser_stream.py -q`.

### P45 — Frontend `LiveBrowserViewport` (Overlay, Take Control & Element Picker)
- **Depends on:** P42, P44.
- **Files:**
  - `apps/web/src/features/browser/` (`LiveBrowserViewport.tsx`, `BrowserChrome.tsx`, `ActionOverlayLayer.tsx`, `ElementPickerBar.tsx`, `useBrowserStream.ts`, `LiveBrowserViewport.test.tsx`).
  - `apps/web/src/app/shell/InspectorPanel.tsx`, `apps/web/src/features/live/LiveRunPage.tsx`.
- **Công việc:**
  1. Xây dựng component `LiveBrowserViewport` tái sử dụng cho cả Right Inspector (tab `Live Browser` cạnh Chat) và `LiveRunPage`.
  2. Render canvas/img mượt theo frame WebSocket + **SVG Action Overlay** (con trỏ động, click ripple, highlight bounding box + nhãn bước) + thanh Browser Chrome tối giản (`Back/Forward/Reload`, URL bar, tabs, Fit/Fullscreen).
  3. Tích hợp thanh điều khiển **`Pause | Step | Take Control | Resume`** (ánh xạ tọa độ chuột/bàn phím chính xác theo scale/DPR) và **Element Picker** (chấm phần tử → nút chèn thẳng vào Chat Composer hoặc Case Editor).
- **Verify:** `pnpm --dir apps/web lint && format:check && typecheck && test && build`.

### P46 — Kiểm thử tổng thể, E2E Scenarios mới & Cập nhật tài liệu
- **Depends on:** P43, P45.
- **Files:**
  - `tools/ui_harness/scenario_v2_full.py` (mới), `tools/ui_harness/runner.py`.
  - `tests/security/test_canary_scan.py` (quét thêm chat, skills, MCP, provider, browser-input sinks).
  - `AGENTS.md`, `docs/README.md`, `CHANGELOG.md`.
- **Công việc:**
  1. Bổ sung UI E2E scenario toàn trình: kết nối Provider + BYOK → cấu hình Skill/Instructions/Permission → mở Chat → thử `plan` bị chặn write → chuyển `build` → gọi `@skill` + tạo case qua diff proposal → chạy live run từ chat → xem **Live Browser Viewport + Action Overlay** ở Right Inspector → thử `Take Control` (kiểm tra `human_intervention` badge) + `Element Picker` → kiểm tra `/compact`.
  2. Chạy full gate toàn repo và cập nhật `AGENTS.md`, `docs/README.md`, `CHANGELOG.md`.
- **Verify:**
  ```text
  uv run --locked ruff check .
  uv run --locked ruff format --check .
  uv run --locked lint-imports
  uv run --locked pytest -q
  uv run --locked python tools/export_schemas.py --check
  uv run --locked python tools/check_plan_coverage.py
  pnpm --dir apps/web generate:client:check
  pnpm --dir apps/web lint
  pnpm --dir apps/web format:check
  pnpm --dir apps/web typecheck
  pnpm --dir apps/web test
  pnpm --dir apps/web build
  ```
- **Done:** Đạt 21/21 tiêu chí `V2-AC-01`..`V2-AC-21`, zero regressions trên toàn bộ Gói 01–09.
