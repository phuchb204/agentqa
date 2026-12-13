# Changelog

Mọi thay đổi đáng chú ý của dự án được ghi tại đây, viết từ hành vi đã triển khai và kiểm chứng.

## [1.0.0] — Bản hoàn thiện đồ án toàn diện & Bộ thực nghiệm live RQ1–RQ3 (2026-12-13)

### Nâng cấp lõi Agent, Verify & Models (5 lớp)

- **Observation & Hybrid Escalation**: Xây dựng Set-of-Marks (SoM) vision grounding trên `src/agentqa/agent/observation/vision.py` (kèm kẹp tọa độ viewport an toàn), tự động leo thang ảnh trong chế độ `hybrid` dựa trên cảnh quan trực quan/stagnation/low-confidence, và chụp ảnh đã che vùng nhạy cảm (`SENSITIVE_REGION_JS` + `mask_encoded_frame`) qua `LiveBrowserPort` / `ArtifactStore`.
- **Policy & Healing Rankers**: Hoàn thiện `LLMPolicy` (xử lý navigate ban đầu, điền secret tự động và JSON output 2048 token), `JevCascadePolicy` với bước `_planned_navigate` và bộ đếm `cascade_escalations`/`cascade_total_steps`, `GenerativeLLMRanker` và `CascadeRanker` kết hợp `DecisionModelPort` + `GenerativeModelPort`.
- **Verify độc lập**: Bổ sung eager network flush, async checkpoint polling, kiểm tra trực quan viewport trong `VisualEvaluator` và ghi nhận đầy đủ `execution_wall_time_seconds` cùng `phase_durations` (`prepare_s`/`execute_s`/`finalize_s`).
- **Multi-Provider & Conformance**: Hỗ trợ `GoogleDecisionsDriver` (`POST /v1beta/decisions`, `native_systemone`) cho `google_gemini_decision:gemini-decision-1` và `opencode_go:deepseek-v4.1-flash` vision; nâng cấp `tools/model_conformance.py` (hình vuông đánh dấu 40×40 chuẩn cho kiểm tra ảnh) và xác minh live 100% cả hai route (`blocked: []`).

### Nâng cấp Platform, API & Web UI v2

- **Backend & Embedded Worker**: Kích hoạt embedded worker mặc định trong CLI (`--disable-embedded-worker` để tắt), dọn tài nguyên `runtime.aclose()` khi shutdown, phân quyền `Permission.RUN_SUBMIT` + CSRF cho Experiments API cùng endpoint `GET /experiments/presets` & `POST /experiments/import-preset`, bổ sung `GET /settings/retention` & `POST /settings/retention/sweep`, cô lập lỗi theo workspace trong `RunWorker`, sửa pixel masking + re-attach CDP tab switch và sửa `ChatToolRuntime` (`MCP namespaced_name`, `@source:`, `PLAN` tool filter).
- **Web UI v2**: Sửa tạo draft rỗng chuẩn schema `case/1` trên `CaseEditorPage`, thêm luồng tạo + promote yêu cầu (`requirement/1`) trực tiếp trên `RequirementsPage`, thêm trình nạp preset RQ1–RQ3 + biểu đồ SVG trên `ExperimentsPage`, sửa hiển thị mảng `CheckModel[]` tại `WorkersSection` và gắn `RetentionSection` live trên `SettingsPage`; xử lý sạch toàn bộ ESLint warnings (0 errors, 0 warnings).

### Bộ Benchmark 24 ca, 16 Mutation Operators & Thực nghiệm live 677 slot

- **Benchmark Corpus**: Mở rộng lên **24 ca kiểm thử** cân bằng trên 3 ứng dụng (`taskboard`: 9, `shopflow`: 7, `canvasdesk`: 8) kèm 24 static baseline plan và **16 mutation operators** phủ đủ 4 nhóm (lành tính, gây nhầm/trùng tên, lỗi nghiệp vụ, bất đồng bộ/trễ) cùng kiểm tra `tools/check_benchmark_inventory.py`.
- **Thống kê & Recompute v2**: Nâng cấp `analysis.py` lên `analysis_version="2"` với paired cluster bootstrap (10.000 replicates), Holm correction, thống kê chi phí USD theo bảng giá pin và kiểm tra recompute offline không sai lệch.
- **Thực nghiệm live thống nhất một cặp mô hình (`opencode_go:deepseek-v4.1-flash` + `google_gemini_decision:gemini-decision-1`)**:
  - **Calibration (`artifacts/calibration/final-{heuristic,llm,cascade}.json`)**: Cả 3 ranker đạt `3/3` phục hồi đúng, `3/3` từ chối an toàn trên ca mơ hồ, `0` phục hồi sai trên 6 family độc lập (`cluster_bound_upper = 0.393 > 0.01`, giữ nhãn trung thực `provisional`).
  - **RQ1 (`artifacts/research/rq1-final`, 180 slot = 12 ca × 5 lặp × 3 nhánh)**: Hybrid đạt Oracle `26/60 (43,3%)`, vượt Vision-First `21/60 (35,0%)` (+8,3 điểm %, 95% CI `[-3,3%; +20,0%]`, đạt `non_inferior=true` ở ngưỡng 5pp), giảm **6,86×** số lượt gọi ảnh (`43` so với `295`), nhanh hơn **15,0%** (`36,06s` so với `42,43s`) và chi phí thấp hơn (`$0,4184` so với `$0,4426`), `0` false pass.
  - **RQ2 (`artifacts/research/rq2-final`, 272 slot = 17 biến thể × 4 lặp × 4 nhánh trên 4 nhóm đột biến)**: `decision_cascade` đạt Oracle cao nhất `36/68 (52,9%)` (vượt `strict_replay` `12/68 = 17,6%` tới `+35,3` điểm %, 95% CI `[+11,8%; +58,8%]`, `p = 0,0331`; đạt `80%` trên đột biến lành tính và `50%` trên trễ bất đồng bộ), `0/272` false pass trên cả 6 lỗi nghiệp vụ.
  - **RQ3 (`artifacts/research/rq3-final`, 225 slot = 9 ca × 5 lặp × 5 nhánh)**: `healing_replay` đạt cao nhất cả Oracle `40/45 (88,9%)` lẫn Product `30/45 (66,7%)` với thời gian trung bình `3,38s` (nhanh hơn `llm_agent` 9,5×) và chỉ 10 lượt gọi decision; `cascade_agent` vượt `llm_agent` về Oracle (`77,8%` so với `71,1%`) trong khi chỉ leo thang `17,83%` bước sang LLM, giảm **43,7%** chi phí (`$0,1894` so với `$0,3366`) và **41,2%** thời gian (`18,78s` so với `31,93s`).
  - Cả 3 bundle `rq1-final`, `rq2-final`, `rq3-final` đạt `recompute_matches: true, recompute_diffs: []` và `redaction_scan.py` ghi nhận 0 rò rỉ bí mật.

### Nghiệm thu & Cổng phát hành

- Mở rộng `tools/acceptance/catalog.py` và `tools/check_plan_coverage.py` kiểm phủ tự động toàn bộ `FR-01..FR-51`, `NFR-01..NFR-12`, `AC-01..AC-24`, `V2-AC-01..V2-AC-21` và `P01..P46`.
- Tự động phát hiện stale `apps/web/dist` trong `tools/run_ui_e2e.py`, mở rộng `scenario_v2_full.py` (tạo yêu cầu, draft rỗng, preset RQ1–RQ3, Workers/Retention) và cập nhật `tools/release/validation.py` kiểm `7/7` kịch bản UI E2E cùng receipt live mới nhất.

## [0.2.1] — Rà soát toàn diện Wave 10 & Nâng cấp giao diện chuẩn OpenCode Desktop

### Sửa lỗi Backend, Bảo mật & Độ tin cậy

- **Chat RBAC & Plan mode**: Bắt buộc `Permission.RUN_SUBMIT` / `Permission.RUN_CONTROL` trên mọi endpoint ghi của Chat (chặn `VIEWER`); `PATCH /chat/sessions/{id}` tự đồng bộ `mode` theo `profile_slug`; thêm `follow=true` cho SSE pub/sub trực tiếp; giới hạn bộ nhớ `ChatEventBus`; khôi phục trạng thái `ERROR` khi vòng lặp agent lỗi; tự hydrate `@case`/`@req`/`@suite`/`@run` bằng công cụ workspace; hỗ trợ `logical_key` trên `get_requirement`/`get_case`/`get_suite`.
- **Permissions, Commands, Skills & MCP**: Sửa đánh giá rule glob (`list_*`, `get_*`, `propose_*`, `start_*`, `mcp.*`) trong `PermissionEvaluator`; hỗ trợ biến `$ARGUMENTS`/`$1`/`$2` song song `{{args}}`; trả HTTP 400 khi frontmatter `SKILL.md` không hợp lệ; kiểm tra DNS egress trên mọi `_rpc_call` của MCP.
- **Browser Stream & Windows Server**: Chế độ fail-closed + rollback `take_control` khi ghi provenance `human_intervention` thất bại; giải phóng takeover khi WebSocket ngắt đột ngột; cấu hình `SelectorEventLoop` trên Windows cho `agentqa.platform.api.server` để tương thích `psycopg` async; bổ sung proxy `/health` trong Vite dev/preview.

### Sửa lỗi Frontend & Nâng cấp giao diện OpenCode Desktop

- **Đồng bộ contract & sửa crash Chat**: Sửa lỗi crash `ChatTimeline` do đọc `message.attachments` không tồn tại; đồng bộ schema `ContextWindowMeter`, `ContextPin` (`ref_id`, `kind="req"`), `SlashCommandSpec` (`is_system`); hydrate model mặc định từ `getModelBindings`; giữ nguyên nội dung khung chat khi gửi thất bại; gắn `useChatStream` nhận sự kiện SSE trực tiếp; bổ sung trình hiển thị Markdown an toàn (`MarkdownContent`).
- **Hệ thống token, Modal & Contrast**: Khai báo đầy đủ `.modal__overlay`/`.modal__content`, sửa nút `.btn-primary` mất chữ trên nền tối, khử toàn bộ biến CSS rỗng, thêm `white-space: nowrap` cho `.badge` và `.table-wrap` chống tràn bảng trên `ComparePage`.
- **Thiết kế OpenCode Desktop**: Bố cục inset floating panel cho Shell; giao diện New Session tối giản kèm Composer nổi với `@`/`/` popover lọc trực tiếp và điều hướng bàn phím; hộp thoại chọn model kiểu OpenCode; Settings 2 cột kèm tìm kiếm; danh sách Providers gọn kiểu Tích hợp; Monaco `YamlEditor` đồng bộ theme Dark/Light và sửa race mất nội dung; bố cục `LiveRunPage` ưu tiên khung `Live Browser Viewport` 2/3 chiều rộng kèm thanh địa chỉ dạng pill và throttle `mouse_move` bằng `requestAnimationFrame`; sửa `WorkersSection`, khóa nút xuất báo cáo khi run chưa kết thúc, và tối ưu Titlebar trên màn hình di động.

## [0.2.0] — Gói 10: AgentQA Workspace v2 & Live Browser Viewport (Wave 10A–10D, P33–P46)

### Wave 10A (`P33`–`P35`) — Multi-Provider BYOK

- Hợp đồng & `ProviderRegistry` hỗ trợ 6 adapter (`openai_compatible`, `anthropic`, `google_gemini`, `opencode_go`, `opencode_zen`, `ollama`) với khả năng test kết nối, phát hiện model và ánh xạ vai trò (`chat`, `authoring`, `execution_llm`, `execution_jev`, `healing`, `compaction`).
- Lưu API key qua `SecretService` mã hóa envelope; API trả metadata/masked key, không rò plaintext qua API, trace hoặc logs.

### Wave 10B (`P36`–`P38`) — Agent Runtime, Chat, Skills, Instructions, Permissions & MCP

- Agent Runtime hỗ trợ hai chế độ `plan` (chỉ đọc, chặn ghi trực tiếp) và `build` (đề xuất thay đổi qua Diff Proposal có kiểm duyệt), công cụ chuẩn hóa, context compaction `/compact` có tóm tắt giữ ngữ cảnh và stream SSE theo `chat_sessions`/`chat_messages`/`chat_tool_calls`.
- Quản trị `workspace_skills` (`@skill`), `workspace_instructions` (ưu tiên phân tầng), `workspace_permissions` (`allow`/`ask`/`deny` với luồng xác nhận tương tác) và `workspace_mcp_servers` (stdio/HTTP với egress guard và discover tools).

### Wave 10C (`P39`–`P43`) — Chat-First Web UI v2 & Settings v2

- Bố cục 3 cột (Sidebar + Main Chat/Editor + Right Inspector), command palette `Ctrl/Cmd+K`, chuyển đổi theme Light/Dark.
- Chat Workspace tích hợp chọn chế độ `Plan`/`Build`, gợi ý `@skill`/`@case`/`@req`, thanh tool timeline, Diff Proposal inline + approval card, `/compact`.
- Bộ trang Settings v2 quản lý Providers & Models, Skills, Instructions, Permissions và MCP Servers.

### Wave 10D (`P44`–`P46`) — In-App Live Browser Viewport & Nghiệm thu tổng thể v2

- **P44 (Backend & Browser Supervisor)**:
  - Bật CDP `Page.startScreencast` (JPEG/WebP 10–15 FPS, backpressure `Page.screencastFrameAck`, giữ nguyên pixel masking vùng nhạy cảm) kèm metadata `url`, `title`, `tabs`, `active_tab_id`.
  - Đồng bộ `action_overlay` (`step_seq`, `action_kind`, `label`, `cursor`, `target_box`, `status`: `targeting`/`acting`/`healing`/`passed`/`failed`) từ Coordinator/Supervisor qua `LiveBrowserPort`.
  - Nâng cấp WebSocket `/api/v1/workspaces/{wid}/runs/{rid}/browser-stream` thành kênh 2 chiều hỗ trợ `pause`/`resume`/`step`/`take_control`/`release_control`, chuyển tiếp chuột/phím/URL (kiểm tra `Permission.RUN_CONTROL`) và **Element Picker** trả `TargetDescriptor`.
  - Ghi nhận `RunEvent(type="human_intervention")` và đánh dấu `tainted_by_human=true` trên `RunResult`/`runs.reasons` khi có can thiệp tay; từ chối cứng mọi lệnh điều khiển/nhập liệu trên Research runs (`RQ1`–`RQ3`).
- **P45 (Frontend Live Browser)**:
  - Xây dựng `apps/web/src/features/browser/` (`LiveBrowserViewport.tsx`, `BrowserChrome.tsx`, `ActionOverlayLayer.tsx`, `ElementPickerBar.tsx`, `useBrowserStream.ts` + Vitest tests) dùng chung cho Right Inspector (tab `Live Browser`) và `LiveRunPage`.
  - Hiển thị frame mượt + SVG Action Overlay (con trỏ động, click ripple, highlight bounding box, nhãn bước), Browser Chrome (`Back`/`Forward`/`Reload`, URL bar, tabs, Fit/Fullscreen), thanh điều khiển `Pause | Step | Take Control | Resume` ánh xạ tọa độ theo scale/DPR, và Element Picker chèn `TargetDescriptor` trực tiếp vào Chat Composer.
- **P46 (E2E, Bảo mật & Tài liệu)**:
  - Thêm kịch bản UI E2E toàn trình `tools/ui_harness/scenario_v2_full.py` (`v2_full`) phủ Provider/BYOK → Skills/Instructions/Permissions → Chat `plan` vs `build` → `@skill` + Diff Proposal → Live Run + Live Browser Overlay + `Take Control` (`human_intervention` badge) + `Element Picker` → `/compact`.
  - Mở rộng `tests/security/test_canary_scan.py` cho mọi sink mới của v2 (chat, skills, MCP, providers, browser input/picker).
  - Cập nhật `AGENTS.md`, `docs/README.md`, `CHANGELOG.md`.

## [0.1.0] — Gói 09: nghiệm thu và bàn giao (2026-10-11)

Trạng thái: **release candidate, không phải full release**. Production healing profile còn provisional
(`bound_upper=0.776` trên ceiling `0.01`); vision-first giữ blocked do image capability; xem `artifacts/release/validation.json`.

### P31 — Acceptance, fault, OS, privacy và hiệu năng

- Acceptance catalog 24 AC + 12 NFR: `tools/run_acceptance.py --models fake` — 36/36 scenario pass với evidence thật, fail-closed khi thiếu/chưa chạy.
- Fault matrix: `tools/run_fault_matrix.py --models fake` — 24 cases/12 nhóm (submit, lease, admission, dispatch, verify, DB, blob, finalization, stale worker, cancel race, duplicate message/schedule); thêm `tests/faults/test_partial_artifact.py` và `test_cleanup_failure.py`.
- Security: secret canary (0 matches trên 490+ sinks), upload bypass (traversal/absolute/symlink), pixel masking, operator mounts/DB roles.
- OS smoke Windows (core/CLI/browser/egress) và Linux container; CI có jobs `python` (ubuntu + PostgreSQL service) và `python-windows`.
- UI E2E 6/6 scenario, 49 checks; `tests/ui` + vitest xanh; sửa race readiness/revoke/create trong admin settings.
- Workloads W1–W6 đạt objectives đã pin: p95 event delivery 0.28s (≤ 1s), p95 paged read 0.21s (≤ 500ms), zero duplicate/unsafe admission, zero cross-workspace, backup restore links ok.

### Sửa component có evidence từ workload/fault

- `JobQueue.claim`: run/execution locks dùng `skip_locked` — hết deadlock khi nhiều worker claim cùng run.
- `EventService.append`: bỏ SELECT FOR UPDATE thừa (6→4 round-trips/event), giữ nguyên semantics khoá qua UPDATE...RETURNING.
- `BackupService` link verification phân biệt `available`/`deleted`/`unavailable` — artifact `unavailable` hợp lệ không còn bị coi là broken link.
- `.gitignore`: `artifacts/` → `/artifacts/` — ruff/pytest gates không còn bỏ qua `src/agentqa/platform/artifacts/` (change C1, đã duyệt).

### P32 — Release, demo và tài liệu tái lập

- Release validation: `tools/check_release.py --check` — structural pass (FR 51/51, AC 24, NFR 12, G0–G8), SBOM 62 pypi + 393 npm, manifest/version metadata trong `artifacts/release/`.
- Demo harness: `tools/run_demo.py --models fake` — chuỗi source → authoring → promote → agent run → replay → heal → bug detection → report → compare; ghi rõ `mode=fake`, `live_calls=0`.
- Runbooks: `quickstart`, `demo`, `research-reproduction`, `release-validation` — commands đã chạy với receipts.
- RQ manifests validate + offline recompute khớp cả 3 bundle; kết quả âm tính/thiếu dữ liệu được giữ nguyên.

### Chưa đạt / provisional

- Calibration healing profile provisional (bound vượt ceiling, n=2 nhóm); không dùng làm verified auto-healing profile.
- RQ1 vision-first blocked (image capability); không đổi sang text-only.
- Demo run và restore exercise phụ thuộc PostgreSQL test profile (port 55432) — xem mục Blocked trong báo cáo thực thi.
