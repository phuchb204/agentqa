# Kế hoạch kiểm thử chức năng & UI toàn hệ thống bằng Playwright như người dùng thật

- **Ngày lập**: 2026-12-13
- **Trạng thái**: Kế hoạch sẵn sàng giao AI Agent thực thi trực tiếp bằng Playwright
- **Phạm vi**: Toàn bộ ứng dụng Web v2 (`apps/web`), luồng tích hợp API/DB/SSE/WebSocket/Browser Supervisor và các quy tắc bảo mật/nghiên cứu của AgentQA
- **Tài liệu đối chiếu**:
  - [spec sản phẩm v1](../specs/product-spec.md)
  - [spec Workspace v2](../specs/workspace-v2-spec.md)
  - [trải nghiệm web](../design/web-experience.md)
  - [runbook dựng môi trường](../runbooks/dev-setup.md)

---

## 1. Mục tiêu & Luật chơi bắt buộc cho Agent thực thi

Kế hoạch này được thiết kế để **bắt ra tối đa các lỗi người dùng thật** (luồng gãy, nút chết, cache không tự làm mới, lỗi form/validation, vỡ giao diện theo theme/màn hình, mất trạng thái khi F5, lỗi phân quyền, rò rỉ dữ liệu, lỗi realtime SSE/WS) bằng chiến lược **4 tầng lai**:

1. **Tầng 1 — 9 Hành trình người dùng thật (`J-01`..`J-09`)**: 100% thao tác UI xuyên suốt giữa các màn hình.
2. **Tầng 2 — Bounded DFS Crawler (`DFS-01`..`DFS-05`)**: Duyệt sâu có kiểm soát toàn bộ ngóc ngách UI trên 3 hồ sơ dữ liệu × 3 theme × 2 kích thước màn hình.
3. **Tầng 3 — Bộ 6 cảm biến lỗi chạy ngầm (`O1`..`O6`)**: Gắn xuyên suốt mọi bước của Tầng 1, 2 và 4 để tự bắt lỗi ẩn.
4. **Tầng 4 — Edge-Case, Validation & Chaos (`E-01`..`E-08`)**: Đánh vào thói quen xấu và sự cố ngoài đời thật (double-click, F5, đứt mạng, xung đột sửa đồng thời, fuzzing form).

### 5 nguyên tắc bất di bất dịch cho Playwright Agent

1. **Thao tác 100% như người thật trên trình duyệt**: Dùng click, gõ phím, phím tắt (`Enter`, `Esc`, `Tab`, `Ctrl/Cmd+K`), kéo thả (resize pane), upload file thật, F5 reload, mở 2 tab. **Cấm gọi API trực tiếp để đi tắt thay thao tác UI** trong các bước kiểm thử (chỉ dùng API/DB để dựng môi trường ban đầu, tạo tài khoản đa vai trò và khởi chạy fake server cục bộ).
2. **Offline-first & không lộ bí mật**: Không đọc `.env`, không gọi nhà cung cấp LLM thật. Mọi provider/MCP đều trỏ về fake local server. Dùng chuỗi đánh dấu tổng hợp (`CANARY_SECRET = "agentqa-qa-canary-token-9001"`) để phát hiện rò rỉ trên DOM/storage/network/console.
3. **Chỉ báo lỗi — không tự sửa mã nguồn sản phẩm để "cho qua"**: Khi gặp lỗi, chụp đủ bằng chứng (screenshot, trace, console, network, bước tái hiện), ghi nhận vào báo cáo bug, phục hồi phiên duyệt nếu cần rồi **tiếp tục chạy các kịch bản độc lập khác** để gom đủ toàn bộ lỗi trong một lượt kiểm thử.
4. **Không bỏ qua lỗi UX thật**: Chữ kỹ thuật thô (`undefined`, `NaN`, `[object Object]`, raw HTTP 500 JSON), dead button, cache không tự cập nhật sau khi lưu, modal không đóng bằng `Esc`, hay tràn ngang trên màn hình hẹp đều là bug hợp lệ.
5. **Tôn trọng bất biến kiến trúc AgentQA**:
   - Giao diện và Agent Chat không tự kết luận `passed` thay lớp `Verify`.
   - Mọi can thiệp tay trên Live Browser phải ghi `human_intervention` và đánh dấu `tainted_by_human`.
   - Research Lock trên thực nghiệm `RQ1`–`RQ3` phải khóa cứng mọi lệnh `take_control`/`input`/`navigate` ở cả UI lẫn backend.

---

## 2. Bản đồ bề mặt hệ thống cần phủ 100%

### 2.1. 18 Routes chính (`apps/web/src/app/router.tsx`)

| Nhóm | Route | Màn hình / Thành phần chính | Trạng thái bắt buộc phải thử |
|---|---|---|---|
| Entry | `/` | `IndexRedirect` / `LoginView` | Chưa đăng nhập, đăng nhập sai, đăng nhập đúng |
| Chat | `/w/$workspaceId` | `ChatPage` (Empty state + Composer) | 3 quick prompts, composer rỗng, tạo phiên đầu tiên |
| Chat | `/w/$workspaceId/chat/$sessionId` | `ChatPage` (Session đang hoạt động) | Plan/Build, stream SSE, `@` mention, `/`, approval, diff, compact, F5 |
| Overview | `/w/$workspaceId/overview` | `OverviewPage` | Workspace rỗng (KPI=0), workspace có dữ liệu, 5 lượt chạy gần đây |
| Authoring | `/w/$workspaceId/requirements` | `RequirementsPage` (List + Sources) | Tạo yêu cầu, tạo nguồn, upload tệp trích xuất |
| Authoring | `/w/$workspaceId/requirements/$requirementId` | `RequirementsPage` (Detail + Impact + Propose) | Revisions, impact, AI đề xuất ca & áp dụng vào ca |
| Authoring | `/w/$workspaceId/cases` | `CasesListPage` | Danh sách rỗng/đầy, tạo ca mới |
| Authoring | `/w/$workspaceId/cases/$caseId` | `CaseEditorPage` | Empty draft, Structured ↔ YAML (Monaco), autosave 800ms, promote, 412 conflict, chạy draft/ready |
| Authoring | `/w/$workspaceId/suites` | `SuitesPage` (List + Datasets) | Tạo bộ ca, quản lý dataset JSON |
| Authoring | `/w/$workspaceId/suites/$suiteId` | `SuitesPage` + `SchedulePanel` | Gắn case/dataset/fixture, preview bind, chạy suite, tạo/bật/tắt lịch chạy & occurrences |
| Execution | `/w/$workspaceId/runs` | `RunsListPage` | Rỗng/đầy, mở live & detail |
| Execution | `/w/$workspaceId/runs/$runId` | `RunDetailPage` | Verdict/gate, vấn đề đầu tiên, artifact, healing apply draft, report/issue/diagnostic |
| Execution | `/w/$workspaceId/live/$runId` | `LiveRunPage` + `LiveBrowserViewport` | SSE timeline, pause/resume/cancel, screencast, overlay, Take Control, Element Picker |
| Analysis | `/w/$workspaceId/compare` | `ComparePage` (`?run_a=&run_b=`) | < 2 runs (empty), A = B (cảnh báo), A ≠ B (config diff & metrics), deep-link |
| Research | `/w/$workspaceId/experiments` | `ExperimentsListPage` | Nạp preset RQ1–RQ3, chạy slots |
| Research | `/w/$workspaceId/experiments/$revisionId` | `ExperimentDetailPage` | Kết quả slots, kiểm tra Research Lock |
| Settings | `/w/$workspaceId/settings` | `SettingsPage` (mặc định `providers`) | Redirect/mặc định tab Nhà cung cấp |
| Settings | `/w/$workspaceId/settings/$section` | `SettingsPage` (7 mục con) | `general`, `providers`, `agent`, `mcp`, `references`, `workers`, `retention` + mục không hợp lệ |

### 2.2. Các bề mặt toàn cục (Global Chrome & Overlays)

- **Left Sidebar (`Sidebar.tsx`)**: Cây dự án/workspace (tạo dự án mới + folder, mở/thu gọn, chuyển workspace, danh sách phiên chat gần đây theo từng dự án, xóa dự án qua modal xác nhận), 7 mục điều hướng QA, chân sidebar (`Nhà cung cấp`, `Cài đặt`, `Menu người dùng` → `Đăng xuất`), tay nắm kéo đổi chiều rộng (`v2-resize-handle`, double-click đặt lại), chế độ thu gọn (`52px`) và ngăn kéo mobile (`<= 900px`).
- **Titlebar (`Titlebar.tsx`)**: Nút thu gọn/mở rộng sidebar (`toggle-sidebar`), breadcrumb động (`titlebar-breadcrumb`), nút mở Command Palette (`open-command-palette` / `Ctrl+K` / `Cmd+K`), cụm chuyển giao diện (`Sáng`, `Tối`, `Tương phản cao`), nút bật/tắt Right Inspector (`toggle-inspector`).
- **Right Inspector (`InspectorPanel.tsx`)**: Tay nắm kéo đổi chiều rộng + double-click đặt lại + nút đóng `×`, 3 tab:
  1. `Live Browser`: gồm 2 chế độ chuyển qua lại — **Trình duyệt tích hợp** (`EmbeddedBrowserPane`) và **Live Run Viewport** (`LiveBrowserViewport` compact + dropdown chọn run + liên kết `Mở rộng ↗`).
  2. `Context & Skills`: đồng hồ ngữ cảnh %, đoạn trích Workspace Instructions, badge `@skill:*`, badge tài nguyên đã ghim.
  3. `Evidence / Diff`: thẻ kết luận độc lập từ `Verify` và bản diff.
- **Settings Rail (`SettingsPage.tsx`)**: Liên kết `← Quay lại ứng dụng`, ô tìm kiếm lọc mục cài đặt (`Tìm kiếm`), 7 mục con:
  - `general` (Tùy chọn): đổi tên workspace, chọn theme Tối/Sáng, bật tương phản cao, bật `Giữ thanh Inspector mở giữa các phiên`, nút `Đặt lại mặc định` kích thước thanh bên.
  - `providers` (Nhà cung cấp): lọc role, tìm kiếm, `ConnectProviderDialog` (API key / OAuth / autoProbe), `CustomProviderForm` (BYOK), Workspace Model Bindings (LLM & Decision độc lập), Probe / Rotate / Revoke.
  - `agent` (Agent & Skills): `InstructionsEditor`, `SkillsManager` (CRUD + Import/Export `SKILL.md`), `ProfilesManager` (4 built-in + Custom Profile), `CommandsManager` (hệ thống + Custom Slash Command).
  - `mcp` (MCP & Quyền): `McpServersManager` (Streamable HTTP/SSE + Sync tools + toggle/xóa), `PermissionsMatrix` (5 pattern mặc định + custom glob + `allow`/`ask`/`deny`).
  - `references` (Credentials): tạo, xoay vòng version, thu hồi credential reference.
  - `workers` (Workers & Health): trạng thái sẵn sàng API/worker.
  - `retention` (Retention): chính sách lưu giữ và nút `Quét & dọn dẹp hết hạn`.

### 2.3. Ma trận 4 vai trò cần kiểm tra (`apps/web/src/app/permissions.ts`)

| Vai trò (`Role`) | Nhãn UI | Xem workspace | Chạy ca / điều khiển Live (`canRunCases`) | Sửa & Promote ca (`canEditCases`/`canPromoteCases`) | Quản trị Settings / Provider / MCP (`canManageSettings`) |
|---|---|---|---|---|---|
| `owner` | Chủ sở hữu | Có | Có | Có | Có |
| `editor` | Biên tập | Có | Có | Có | Không |
| `runner` | Người chạy | Có | Có | Không | Không |
| `viewer` | Người xem | Có | Không | Không | Không |

---

## 3. Chuẩn bị môi trường & Dữ liệu kiểm thử (Bootstrap)

### 3.1. Dựng hệ thống chạy thật (Khuyên dùng — Cô lập hoàn toàn)

Agent chạy trên máy cục bộ với đầy đủ thành phần thật (API + PostgreSQL + Browser Supervisor + Web build + Fixture app) và fake server cho LLM/MCP:

1. Khởi động PostgreSQL test profile:
   ```text
   docker compose -f infra/compose.test.yml up -d --wait
   ```
2. Build giao diện web mới nhất (đảm bảo không test bản cũ):
   ```text
   pnpm --dir apps/web build
   ```
3. Khởi tạo **1 database kiểm thử cô lập** (ví dụ `agentqa_qa_audit_<timestamp>`), chạy migration `upgrade`, khởi động Browser Supervisor, Fixture Target App (Taskboard), API server phục vụ same-origin web dist, và RunWorker. Có thể tham khảo chính xác cơ chế dựng dịch vụ trong `tools/ui_harness/runner.py`.
4. Khởi động **2 fake server cục bộ** (127.0.0.1, cổng động, bật cho phép private host riêng cho phiên test cục bộ ở mức test harness **trừ** các bước cố tình test SSRF guard):
   - **Fake LLM Server (OpenAI-compatible)**:
     - `GET /v1/models`: trả danh sách model (`fake-chat-1`, `fake-vision-1`).
     - `POST /v1/chat/completions`: hỗ trợ cả non-stream và SSE stream từng chunk có độ trễ nhỏ (~80ms/chunk) để kiểm thử được streaming UI, nút Cancel và F5 reconnect; phản ứng theo từ khóa trong prompt để kích hoạt đủ các nhánh thật:
       - Gọi read tool (`list_workspace_resources`, `get_run_report`)
       - Gọi write tool (`propose_case_create`, `propose_case_patch`) để tạo `ApprovalCard` và `DiffProposalCard`
       - Gọi execute tool (`start_case_run` / `start_adhoc_qa_run`) để tạo `InlineRunCard` và mở Live Browser
       - Gọi `load_skill` khi có `@skill:<slug>`
       - Trả nội dung nén khi nhận yêu cầu `/compact`
       - Nhánh giả lập lỗi (500 / timeout) khi prompt chứa từ khóa kích hoạt lỗi.
   - **Fake Remote MCP Server (Streamable HTTP / SSE)**:
     - Hỗ trợ handshake & `tools/list` trả ít nhất 2 tool (`echo_audit`, `large_dump` trả > 10 KB để kiểm tra Output Spill).
     - Kiểm tra header Authorization khớp token đã đăng ký.

> **Lưu ý khi test trên instance đang chạy sẵn**: Nếu user cung cấp sẵn URL đang chạy (`http://127.0.0.1:8000` hoặc dev server), Agent **không xóa dữ liệu hiện có**; hãy tạo workspace riêng có tiền tố `QA-Audit-` cho các kịch bản ghi/xóa và báo rõ trong báo cáo các phần không thể test do thiếu quyền/tài khoản phụ hoặc thiếu fake MCP server.

### 3.2. 4 Hồ sơ dữ liệu (Seed Profiles)

| Mã | Tên hồ sơ | Nội dung cần chuẩn bị | Dùng cho |
|---|---|---|---|
| `P-EMPTY` | Workspace trắng | Workspace mới tạo: 0 yêu cầu, 0 nguồn, 0 ca, 0 bộ ca, 0 lượt chạy, 0 phiên chat, 0 provider | `DFS-01`, kiểm thử empty states |
| `P-FULL` | Workspace đầy dữ liệu | 2+ yêu cầu, 2+ nguồn, 15+ ca (có tên tiếng Việt dài > 80 ký tự có dấu), 2 bộ ca, 1 environment ready trỏ về Fixture Taskboard, 3+ lượt chạy (1 pass, 1 fail có assertion lỗi & artifact, 1 run có healing candidate) | `J-01`..`J-08`, `DFS-02`..`DFS-04`, `E-01`..`E-08` |
| `P-ROLES` | Đa vai trò & RLS | 4 tài khoản trên `P-FULL` (`qa_owner`, `qa_editor`, `qa_runner`, `qa_viewer`) + 1 workspace riêng `WS-ISOLATED` chỉ thuộc user `qa_outsider` | `J-09`, `DFS-05` |
| `P-RESEARCH` | Thực nghiệm RQ | 1 experiment revision nạp từ preset RQ1–RQ3 có run gắn nhãn `research_run` | `J-08` |

---

## 4. Bộ 6 cảm biến lỗi chạy ngầm bắt buộc (`O1`..`O6`)

Trước khi mở trang đầu tiên, Playwright Agent **bắt buộc** gắn 6 bộ kiểm tra ngầm này vào mọi `BrowserContext` và `Page`:

| Mã | Tên cảm biến | Cơ chế giám sát trong Playwright | Điều kiện gắn cờ lỗi / cảnh báo |
|---|---|---|---|
| `O1` | Runtime & Console | `page.on("pageerror")`, `page.on("console")` | Bất kỳ uncaught exception, `console.error`, unhandled rejection, React hydration/duplicate key warning nào (trừ lỗi mạng chủ động tạo ra ở `E-05`/`E-06`). |
| `O2` | Network, SSE & WS | `page.on("response")`, `page.on("requestfailed")`, `page.on("websocket")` | Mọi HTTP `>= 400` không nằm trong bước negative-test có chủ đích; mọi HTTP `5xx`; request treo > 10s; WebSocket đóng lỗi lặp liên tục; SSE vòng lặp reconnect bất thường. |
| `O3` | Dead-Click Detector | Trước khi click phần tử tương tác `enabled`, ghi nhận `(url, mutationCount, inflightRequests, activeModalCount)`; đợi `600ms` sau click | Nếu **không có bất kỳ biến đổi nào** (0 DOM mutation đáng kể, 0 network call, không đổi URL, không đổi focus/dialog/toast) → ghi nhận cảnh báo `DEAD_CLICK` kèm selector & screenshot. |
| `O4` | Layout & UI Sanity | Chạy `page.evaluate()` sau mỗi chuyển route, mở modal, đổi theme, đổi viewport | (1) Tràn ngang: `document.documentElement.scrollWidth > window.innerWidth + 1`; (2) Lộ text lỗi code trong `innerText`: `\b(undefined|NaN|Invalid Date)\b` hoặc `[object Object]`; (3) Nút/input hiển thị có kích thước `0×0` hoặc bị phần tử khác đè lên tâm (`elementFromPoint`); (4) Ảnh vỡ (`complete && naturalWidth === 0`). |
| `O5` | Secret / Canary Leak | Quét `document.body.innerText`, `localStorage`, `sessionStorage`, console log, response body | Bất kỳ lần xuất hiện nào của `CANARY_SECRET` hoặc raw API key → **LỖI P0 NGAY LẬP TỨC**. |
| `O6` | Keyboard & Focus | Khi mở modal/dialog/popover/command palette | Nhấn `Esc` phải đóng được; các ô input form phải có accessible name (`getByLabel` hoặc `aria-label` không rỗng); không xuất hiện chữ trùng màu nền ở Dark/Light/High Contrast. |

---

## 5. Tầng 1 — 9 Hành trình người dùng thật (`J-01`..`J-09`)

Mọi kịch bản dưới đây chạy bằng **thao tác UI thật**. Khi hoàn tất mỗi bước, Agent đối chiếu cả **Kỳ vọng chức năng** lẫn **6 cảm biến `O1`..`O6`**.

### `J-01` — Đăng nhập, Quản lý Dự án/Workspace & App Shell
- **Hồ sơ**: `P-FULL` (`qa_owner`)
- **Các bước thao tác UI**:
  1. Mở `/` ở trình duyệt sạch (chưa đăng nhập) → xác minh hiện `LoginView` ("Đăng nhập AgentQA").
  2. Nhập đúng tài khoản + sai mật khẩu → nhấn `Đăng nhập` → kiểm tra hiện `role="alert"` tiếng Việt rõ ràng, nút không bị kẹt trạng thái `Đang đăng nhập…`.
  3. Nhập đúng tài khoản + mật khẩu → nhấn `Đăng nhập` → kiểm tra điều hướng vào `/w/$workspaceId` (Chat).
  4. Trên Left Sidebar: bấm nút thêm dự án mới → nhập tên `"Dự án Kiểm Thử Tạm"` → xác nhận tạo → kiểm tra chuyển sang workspace mới và xuất hiện trong danh sách dự án trên sidebar.
  5. Vào `Cài đặt` → mục `Tùy chọn` (`general`): đổi tên workspace thành `"Dự án Đã Đổi Tên"` → bấm `Lưu tên` → kiểm tra Titlebar breadcrumb và Sidebar cập nhật tên ngay không cần F5.
  6. Thử tất cả nút toàn cục:
     - Thu gọn & mở lại Sidebar (`toggle-sidebar`).
     - Kéo tay nắm đổi độ rộng Sidebar và Right Inspector → bấm `F5` kiểm tra độ rộng được lưu → vào `Settings → Tùy chọn` bấm `Đặt lại mặc định` kiểm tra quay về độ rộng ban đầu.
     - Bật switch `Giữ thanh Inspector mở giữa các phiên` → bấm `F5` xác minh Inspector tự mở sẵn.
     - Chuyển lần lượt 3 chế độ: `Sáng` → `Tối` → bật `Tương phản cao` (cả trên Titlebar lẫn `Settings → Tùy chọn`) → bấm `F5` xác minh giữ nguyên lựa chọn.
     - Nhấn `Ctrl+K` (hoặc `Cmd+K`) mở Command Palette → gõ `"yêu cầu"` → dùng mũi tên chọn + `Enter` điều hướng sang `/requirements`; nhấn `Ctrl+K` rồi `Esc` để đóng.
  7. Quay lại Sidebar → bấm xóa `"Dự án Đã Đổi Tên"` → kiểm tra modal xác nhận xóa → thử `Huỷ` trước (không xóa), sau đó bấm xóa và `Xác nhận` → kiểm tra tự chuyển về workspace còn lại và dự án đã biến mất khỏi sidebar.
  8. Mở `Menu người dùng` → bấm `Đăng xuất` → xác minh quay về `LoginView`, bấm nút Back trình duyệt không vào lại được dữ liệu cũ.
- **Bug Radar**: Đổi tên workspace không đồng bộ Titlebar/Sidebar; xóa workspace đang mở gây 404 hoặc trắng trang; resize pane bị kẹt chuột hoặc tràn màn hình; `Ctrl+K` không đóng bằng `Esc`.

### `J-02` — Vòng đời Multi-Provider BYOK & Model Binding (100% qua UI)
- **Hồ sơ**: `P-FULL` (`qa_owner`) + Fake LLM Server đang chạy
- **Các bước thao tác UI**:
  1. Từ Sidebar vào `Nhà cung cấp` (`/w/$workspaceId/settings/providers`).
  2. Kiểm tra danh mục catalog hiển thị đầy đủ built-in providers; thử bộ lọc role (`Tất cả` / `LLM` / `Decision`) và ô tìm kiếm (`"Gemini"`, `"OpenAI"`, chuỗi không tồn tại `"zzz-khong-co"`).
  3. Mở `ConnectProviderDialog` cho 1 built-in provider (ví dụ `Google Gemini` hoặc `OpenAI`), kiểm tra form nhập nhãn/API key/base URL/default model và đóng bằng `Esc` (không lưu).
  4. Mở `CustomProviderForm` (`Thêm Custom Provider (BYOK)`):
     - Thử để trống các trường bắt buộc → xác minh nút submit bị disable hoặc báo lỗi hợp lệ.
     - Nhập URL nội bộ bị cấm khi SSRF guard bật (hoặc URL sai định dạng `not-a-url`) → xác minh hiển thị thông báo lỗi gọn gàng trên dialog, không crash.
     - Nhập hợp lệ: Tên `"BYOK QA Audit"`, Driver `openai_chat`, chọn cả 2 role `llm` & `decision` (`structured_llm`), Base URL trỏ về Fake LLM Server, API key = `CANARY_SECRET`, Models = `fake-chat-1, fake-vision-1`, Default = `fake-chat-1`, giữ `autoProbe = true` → Submit.
  5. Kiểm tra kết nối `"BYOK QA Audit"` xuất hiện trong danh sách kết nối, trạng thái hợp lệ, chỉ hiển thị `key_hint` (chạy `O5` xác nhận `CANARY_SECRET` = 0 kết quả).
  6. Cập nhật **Workspace Model Binding** chọn `"BYOK QA Audit"` + `fake-chat-1` làm mặc định LLM (và chọn kết nối Decision riêng) → xác nhận toast thành công.
  7. Quay về `Chat` (không bấm F5) → mở `ModelPicker` trên `ChatComposer` → xác minh `"BYOK QA Audit"` và `fake-chat-1` xuất hiện ngay và được chọn đúng.
  8. Quay lại `Settings → Nhà cung cấp`:
     - Bấm `Kiểm tra / Probe` trên `"BYOK QA Audit"` → xác minh hiện độ trễ (`ms`) và danh sách model phát hiện.
     - Bấm `Xoay khóa (Rotate)` nhập key tổng hợp mới `"agentqa-qa-canary-rotated-9002"` → xác minh toast thành công và 0 rò rỉ trên DOM/network.
     - Tạo thêm 1 kết nối BYOK phụ rồi bấm `Thu hồi (Revoke)` → xác minh chuyển trạng thái `Đã thu hồi` và không còn chọn được làm model hoạt động trên Chat.
- **Bug Radar**: Tạo provider xong về Chat mở `ModelPicker` chưa thấy (stale query cache); autoProbe thất bại làm mất luôn form hoặc treo loading; key bị lưu trong state/DOM sau khi đóng dialog.

### `J-03` — Cấu hình Agent, Skills, Profiles, Commands, MCP & Permissions → Kiểm chứng thực tế trên Chat
- **Hồ sơ**: `P-FULL` (`qa_owner`) + Fake LLM Server + Fake Remote MCP Server
- **Các bước thao tác UI**:
  1. Vào `Settings → Agent & Skills` (`/settings/agent`):
     - **Instructions**: Nhập markdown quy tắc QA rõ ràng (ví dụ `"Luôn kiểm tra độc lập bằng Verify và ghi mã AUDIT-INST-01"`) → bấm Lưu → F5 xác minh còn nguyên nội dung.
     - **Skills (`SkillsManager`)**: Tạo Custom Skill (`slug: qa-audit-skill`, tên, mô tả, body markdown) → bấm `Xuất SKILL.md` xác minh xuất đúng YAML frontmatter + body → thử `Nhập SKILL.md` để tạo skill thứ 2 (`qa-import-skill`) → thử tắt/bật trạng thái `enabled` → xóa `qa-import-skill`.
     - **Profiles (`ProfilesManager`)**: Tạo Custom Profile (`slug: qa-reviewer`, chế độ `plan`, chọn default skill `qa-audit-skill`, nhập system prompt) → xác minh hiện trong bảng → thử xóa 1 custom profile phụ (và xác nhận built-in profiles không có nút xóa).
     - **Commands (`CommandsManager`)**: Tạo Custom Slash Command (`slug: audit-flow`, mô tả, template `"Kiểm tra luồng $ARGUMENTS với mức ưu tiên $1"`) → xác minh hiện trong bảng với nhãn `Tùy chỉnh`.
  2. Vào `Settings → MCP & Quyền` (`/settings/mcp`):
     - **MCP (`McpServersManager`)**: Đăng ký Remote MCP Server (`Streamable HTTP`) trỏ về Fake MCP Server kèm auth token tổng hợp → bấm `Đồng bộ` → xác minh hiện số tool phát hiện (`echo_audit`, `large_dump`), không hiển thị lại token → thử tắt/bật server.
     - **Permissions Matrix (`PermissionsMatrix`)**: Xác minh đủ 5 pattern mặc định (`list_*`, `get_*`, `propose_*`, `start_*`, `mcp.*`) → đổi `propose_*` sang `ask`, `start_*` sang `ask`, thêm custom pattern `mcp.audit.large_dump` = `deny` → bấm `Lưu` → F5 xác minh cấu hình giữ nguyên.
  3. Chuyển về `Chat` (không bấm F5) và kiểm chứng ảnh hưởng thật:
     - Mở Right Inspector → tab `Context & Skills` → xác minh đoạn trích `AUDIT-INST-01` hiện đúng.
     - Mở bộ chọn Profile trên Composer → xác minh có profile mới `qa-reviewer`.
     - Gõ `@` trong Composer → xác minh popup autocomplete hiện `@skill:qa-audit-skill` (và không hiện skill đang tắt).
     - Gõ `/` trong Composer → xác minh popup hiện `/audit-flow` → chọn bằng bàn phím và nhập tham số.
- **Bug Radar**: Lưu Instructions/Skills/Commands/Permissions xong nhưng Chat không nhận cho tới khi F5; xóa custom profile đang được chọn ở Chat gây crash; nhập `SKILL.md` thiếu frontmatter không báo lỗi rõ.

### `J-04` — Luồng Chat-First toàn trình (Plan/Build, Streaming, Approval, Diff, Context, Cancel/Reconnect)
- **Hồ sơ**: `P-FULL` (`qa_owner`) + Provider BYOK đang hoạt động ở `J-02`
- **Các bước thao tác UI**:
  1. Vào `/w/$workspaceId` (Chat mới): kiểm tra 3 nút Quick Prompts ở empty state; bấm 1 quick prompt xác minh tự điền hoặc gửi đúng nội dung.
  2. Tạo phiên chat mới (`+ Chat mới`):
     - Chọn Profile `plan` (chỉ đọc) → gửi yêu cầu cố tạo/sửa case hoặc chạy test → kiểm tra backend/UI chặn thao tác ghi/thực thi đúng quy tắc `plan`, không tự mutate dữ liệu.
  3. Chuyển Profile sang `build`:
     - Chọn Model từ `ModelPicker` và đổi Reasoning Variant (ví dụ `High`) → F5 xác minh variant đã chọn được nhớ trong `localStorage`.
     - Dùng phím tắt `@` chọn đính kèm `@skill:qa-audit-skill` và `@case:<1-case>` (kiểm tra chip ngữ cảnh hiển thị & có thể gỡ chip).
     - Bấm biểu tượng đính kèm tệp (`Paperclip`) → upload 1 ảnh PNG nhỏ + 1 tệp log `.txt` → kiểm tra preview đính kèm và gửi tin nhắn.
  4. **Kiểm thử `ApprovalCard` (đủ 3 nhánh)**:
     - Gửi prompt kích hoạt tool nằm ở mức `ask` (ví dụ `propose_case_patch`) → xác minh `ApprovalCard` xuất hiện với preview tham số & mức rủi ro.
     - Lần 1: bấm `Từ chối` → xác minh tool không chạy và tin nhắn phản hồi ghi nhận bị từ chối.
     - Lần 2: gửi lại → bấm `Cho phép 1 lần` → xác minh tool chạy thành công và hiện `ToolStepCard` (xem mở rộng input/output).
     - Lần 3: kích hoạt `start_case_run` → bấm `Luôn cho phép trong phiên` → gửi lần tiếp theo cùng nhóm tool xác minh không bị hỏi duyệt lại trong cùng phiên.
  5. **Kiểm thử `DiffProposalCard` & xác minh sang trang Ca kiểm thử**:
     - Khi assistant trả về `DiffProposalCard` đề xuất sửa/tạo case → kiểm tra hiển thị diff rõ ràng → bấm `Áp dụng` → xác minh hiện trạng thái đã áp dụng.
     - Nhấn `F5` tải lại phiên chat → xác minh `DiffProposalCard` vẫn giữ trạng thái đã áp dụng (không bật lại nút `Áp dụng` gây áp dụng đúp).
     - Chuyển sang trang `Ca kiểm thử` → xác minh ca vừa áp dụng thực sự tồn tại / có thay đổi đúng như diff.
  6. **Kiểm thử `ContextMeter`, Output Spill & `/compact`**:
     - Kiểm tra `ContextMeter` hiển thị % token sử dụng (không âm, không `NaN`, không vượt 100% vỡ layout).
     - Gọi tool MCP trả kết quả > 8 KB → kiểm tra hiển thị bản rút gọn kèm tham chiếu artifact (Output Spill), không làm đơ trình duyệt.
     - Gõ `/compact` (hoặc bấm nút Nén ngữ cảnh) → xác minh xuất hiện `compaction_marker`, các run ID / verdict / pinned context vẫn được giữ lại.
  7. **Kiểm thử `Cancel` giữa chừng & `F5` trong lúc stream**:
     - Gửi prompt sinh stream dài → khi đang nhận chữ (thấy nút Dừng `SquareStopIcon`) → bấm **Dừng** → xác minh stream dừng ngay, composer mở khóa lại để gõ tiếp, không bị kẹt trạng thái `sending=true`.
     - Gửi 1 prompt stream khác → bấm `F5` ngay trong lúc hoặc ngay sau khi stream → xác minh lịch sử tin nhắn hiển thị đầy đủ theo đúng thứ tự `seq`, không mất câu trả lời và không bị lặp đôi tin nhắn.
- **Bug Radar**: Tin nhắn user lạc mất hoặc hiện 2 lần khi optimistic message hợp nhất với SSE; bấm Cancel xong nút Gửi bị disable vĩnh viễn; chuyển giữa 2 phiên chat ở Sidebar bị dính tin nhắn của phiên cũ (`state leak`); diff áp dụng xong bị báo lỗi `If-Match` không rõ nguyên nhân.

### `J-05` — Authoring khép kín: Yêu cầu → Nguồn → AI Propose → Case Editor → Bộ ca & Lịch chạy
- **Hồ sơ**: `P-FULL` (`qa_owner`)
- **Các bước thao tác UI**:
  1. Vào `Yêu cầu` (`/requirements`):
     - Tạo yêu cầu mới qua form (`Mã yêu cầu`, `Tiêu đề`, `Mô tả`) → bấm `Tạo yêu cầu` → xác minh chuyển thẳng sang `/requirements/$requirementId` và hiện trong danh sách.
     - Tạo Nguồn tài liệu (`Source`) mới → chọn file `.md`/`.txt` mẫu upload → xác minh thông báo trích xuất số đoạn (`segments`) và nhãn `privacy_class`.
     - Trên chi tiết yêu cầu: xem Revisions và Impact → nhập mục tiêu/kỳ vọng, chọn nguồn → bấm đề xuất ca bằng AI → chờ job xong → chọn áp dụng proposal sang 1 ca kiểm thử mới → xác minh mở được ca vừa tạo.
  2. Vào `Ca kiểm thử` (`/cases`):
     - Tạo 1 ca rỗng mới → mở `CaseEditorPage` (`/cases/$caseId`) → bấm `Tạo nội dung trống` → xác minh chuyển thành `Draft v1` và autosave hoạt động sau ~800ms.
     - Sửa nội dung trên tab `StructuredView` (thêm/sửa bước, assertion) → chuyển sang tab `YAML` (`YamlEditor`/Monaco) → xác minh thay đổi đồng bộ chính xác sang YAML.
     - Cố tình sửa YAML thành cú pháp hỏng (ví dụ sai thụt lề / thiếu khóa bắt buộc) → xác minh hiển thị lỗi validation trực quan, **không crash Monaco**, nút Promote bị khóa.
     - Sửa YAML lại thành hợp lệ → chuyển về `StructuredView` xác minh đồng bộ ngược thành công → xác minh autosave lưu thành công.
     - Nếu có nguồn `inferred` chưa xác nhận → bấm nút xác nhận nguồn (`confirmSources`).
     - Bấm `Promote` → kiểm tra modal Promote hiển thị thông tin kiểm tra đầu vào → xác nhận Promote → xác minh sinh Promotion receipt & revision `ready`.
     - Chọn Environment (Fixture Taskboard) và Policy (`jev_cascade`) → thử bấm chạy Draft Run / Submit Run → xác minh tạo run thành công và có liên kết mở `LiveRunPage`.
  3. Vào `Bộ ca` (`/suites`):
     - Tạo Dataset mới qua form JSON: thử nhập JSON sai (không phải mảng object) → xác minh báo lỗi `"Rows phải là mảng object"` → sửa thành JSON hợp lệ và lưu.
     - Tạo Suite mới → mở chi tiết Suite → chọn các `case_refs`, gắn `dataset_ref` và `fixture_refs` → bấm Lưu revision mới → bấm `Preview Bind` xác minh hiện kết quả bind.
     - Chọn Environment + Policy → bấm chạy Suite Run → xác minh có link tới lượt chạy.
     - Trên `SchedulePanel`: tạo lịch chạy (timezone `Asia/Ho_Chi_Minh`, giờ `02:00`, overlap `skip`) → xác minh hiện nhãn `Đang bật` và bảng occurrences → bấm tắt lịch (`Đã tắt`) rồi bật lại (`Đang bật`).
- **Bug Radar**: Autosave 800ms đụng nhau khi người dùng vừa gõ vừa bấm Promote; chuyển tab Structured ↔ YAML làm mất con trỏ hoặc xóa dữ liệu vừa nhập; danh sách Environment rỗng nhưng nút Run vẫn bấm được rồi lỗi 422.

### `J-06` — In-App Live Browser Viewport, Embedded Browser, Human Takeover & Element Picker
- **Hồ sơ**: `P-FULL` (`qa_owner`) + Fixture Taskboard đang chạy
- **Các bước thao tác UI**:
  1. Ở trang `Chat`, mở Right Inspector (`toggle-inspector`) → tab `Live Browser` (chế độ mặc định `EmbeddedBrowserPane`):
     - Nhập URL Fixture Taskboard vào thanh địa chỉ → nhấn Enter → xác minh canvas hiển thị khung hình thật (không đen/trống).
     - Click và gõ phím trực tiếp trên canvas để tương tác với trang Taskboard (ví dụ nhập tiêu đề công việc mới và bấm thêm) + cuộn chuột (`wheel`) → xác minh trang phản hồi đúng tọa độ.
     - Thử nút `Fit` ↔ `100%`, mở tab mới / chuyển tab, nút Back/Forward/Reload.
     - Bật `Inspect / Element Picker` → rê chuột trên canvas (kiểm tra highlight hover) → click vào 1 nút trên Taskboard → xác minh `ElementPickerBar` hiện `TargetDescriptor` hợp lệ.
     - Gõ sẵn đoạn chữ `"Hãy kiểm tra nút "` vào `ChatComposer` trước, rồi bấm nút **Chèn vào Chat** trên `ElementPickerBar` → xác minh đoạn mã/descriptor được nối vào `ChatComposer` **mà không xóa mất chữ đã gõ trước đó**.
  2. Khởi chạy 1 lượt chạy thật trên Fixture Taskboard (từ Chat hoặc từ Case) → xác minh Right Inspector tự chuyển hoặc cho phép bấm sang chế độ `LiveBrowserViewport` gắn với run đó:
     - Kiểm tra dropdown chọn run gần đây trong subbar của Inspector.
     - Kiểm tra khung hình screencast đã mask (vùng nhạy cảm không lộ) và `ActionOverlayLayer` (con trỏ + bounding box).
     - Bấm `Mở rộng ↗` chuyển sang `LiveRunPage` (`/w/$workspaceId/live/$runId`).
  3. Trên `LiveRunPage`:
     - Kiểm tra trạng thái kết nối `Đang theo dõi trực tiếp` và Timeline cập nhật theo `run_seq`.
     - Thử các nút điều khiển run: `Tạm dừng` → kiểm tra Requested/Effective controls → `Tiếp tục`.
     - Bấm `Tiếp quản (Take Control)` (`browser-take-control-btn`) → xác minh thanh URL mở khóa, badge `human_intervention` (`human-intervention-badge` / `run-human-intervention-badge`) và `tainted_by_human` xuất hiện.
     - Thực hiện 1 cú click + gõ phím trong lúc tiếp quản → bật `Element Picker` (`browser-element-picker-btn`), chấm 1 phần tử trên `browser-stage` → thử chế độ Fullscreen rồi thoát Fullscreen → bấm `Trả quyền điều khiển (Release Control)` (`browser-release-control-btn`).
- **Bug Radar**: Tọa độ click bị lệch khi viewport ở chế độ `Fit` (scaling/DPR sai); gõ phím trong Live Browser bị kích hoạt nhầm phím tắt ngoài trang; bấm `Take Control` trên run đã kết thúc (`terminal`) nhưng nút không disable hoặc báo lỗi khó hiểu; thoát `LiveRunPage` không đóng WebSocket làm rò rỉ kết nối.

### `J-07` — Kiểm chứng độc lập, Phục hồi (Healing), Báo cáo & So sánh lượt chạy
- **Hồ sơ**: `P-FULL` (`qa_owner`) (có tối thiểu 2 lượt chạy: 1 pass, 1 fail có healing candidate)
- **Các bước thao tác UI**:
  1. Vào `Tổng quan` (`/overview`): kiểm tra 4 thẻ KPI (`Ca kiểm thử`, `Yêu cầu`, `Bộ ca`, `Nguồn tài liệu`) khớp số lượng thực tế; bấm từng thẻ KPI xác minh điều hướng đúng trang đích; kiểm tra bảng `Lượt chạy gần đây` có đủ nút `Trực tiếp` và `Chi tiết`.
  2. Vào `Lượt chạy` (`/runs`): mở `RunDetailPage` (`/runs/$runId`) của lượt chạy bị lỗi có healing:
     - Kiểm tra badge Verdict, status, Gate, annotations (nếu run có can thiệp tay ở `J-06`, phải thấy annotation `tainted_by_human`).
     - Kiểm tra panel **`Vấn đề đầu tiên có căn cứ`**: có đủ `Expected`, `Observed`, `Evidence`, `Reason` và liên kết `Mở artifact của run` mở được nội dung artifact thật (HTTP 200).
     - Kiểm tra mục **`Phục hồi` (`healing-section`)**: đọc target gốc vs candidate kèm proof → bấm nút áp dụng đề xuất locator vào bản chỉnh sửa → xác minh thông báo `"Đã lưu đề xuất vào bản chỉnh sửa (chưa promote)."` → bấm mở sang `CaseEditorPage` xác minh draft đã cập nhật nhưng **revision `ready` cũ chưa tự đổi**.
     - Thử tạo Report (chọn định dạng), tạo Issue Package và tạo Diagnostic → xác minh kết quả hiển thị ngay không lỗi.
  3. Vào `So sánh` (`/compare`):
     - Trên workspace có < 2 runs (`P-EMPTY` hoặc lúc mới có 1 run): xác minh hiện `EmptyView` `"Cần ít nhất hai lượt chạy"`.
     - Trên `P-FULL` (≥ 2 runs): chọn Run A trùng với Run B → xác minh hiện cảnh báo đỏ `"Run A và Run B đang trùng nhau..."` và không gọi API lỗi.
     - Chọn Run A ≠ Run B → xác minh bảng `Khác biệt cấu hình` (nhãn `khớp`/`khác`) và bảng `Metrics` (Verdict, Gate, Usage, Chi phí — nếu thiếu usage/cost phải hiện `"Không có dữ liệu usage"` / `unknown`, **tuyệt đối không hiện `0`**).
     - Mở trực tiếp URL `/w/$workspaceId/compare?run_a=<idA>&run_b=<idB>` trong tab mới → xác minh dropdown tự chọn đúng `idA` và `idB`.
- **Bug Radar**: Áp dụng healing lần 2 bị lỗi `edit_version` conflict không rõ ràng; link mở artifact trả 401/403 do thiếu cookie/CORS; query string `?run_a=&run_b=` bị `useEffect` ghi đè thành 2 run đầu danh sách.

### `J-08` — Thực nghiệm nghiên cứu (RQ1–RQ3), Research Lock & Cài đặt Vận hành
- **Hồ sơ**: `P-FULL` + `P-RESEARCH` (`qa_owner`)
- **Các bước thao tác UI**:
  1. Vào `Thực nghiệm` (`/experiments`):
     - Kiểm tra `experiment-preset-importer` nạp đủ danh sách preset RQ1–RQ3 → chọn 1 preset → bấm `Nạp manifest` → xác minh dòng mới xuất hiện trong bảng.
     - Bấm `Chạy slots` → xác minh hiện tóm tắt `experiment-execute-summary` (completed / blocked / error).
     - Bấm `Mở kết quả` vào `ExperimentDetailPage` (`/experiments/$revisionId`) → kiểm tra bảng slot, số liệu đối chứng, không có `NaN`/`undefined`.
  2. **Kiểm chứng Research Lock (Bắt buộc — lỗi ở đây là P0)**:
     - Mở `LiveRunPage` của một lượt chạy thuộc thực nghiệm RQ1–RQ3 → xác minh Live Browser ở chế độ chỉ đọc (`read_only_reason = "research_run"`), nút `Take Control` bị khóa/ẩn, thanh URL chỉ đọc.
     - Thử kiểm tra lớp bảo vệ backend: nếu gửi message WS `take_control` hoặc `input` vào run nghiên cứu phải bị từ chối cứng và không sinh `human_intervention`.
  3. Vào `Settings` kiểm tra 3 mục vận hành còn lại và thanh tìm kiếm Settings:
     - Gõ `"ret"` vào ô `Tìm kiếm` của Settings rail → xác minh chỉ còn mục `Retention`; xóa trắng ô tìm kiếm → xác minh hiện lại đủ 7 mục.
     - Mục `Credentials` (`references`): tạo 1 credential reference mới → bấm Rotate với giá trị tổng hợp → bấm Revoke → kiểm tra `O5` không lộ giá trị.
     - Mục `Workers & Health` (`workers`): kiểm tra hiển thị trạng thái readiness (`API: ok` và thông tin worker).
     - Mục `Retention` (`retention`): bấm `Quét & dọn dẹp hết hạn` → xác minh hiện kết quả `"Đã hết hạn: ..."`.
- **Bug Radar**: Research run vẫn bấm được `Take Control` hoặc vẫn gõ được URL trên browser chrome; ô tìm kiếm Settings không bỏ dấu tiếng Việt hoặc lọc xong mất luôn mục đang active gây trắng trang.

### `J-09` — Phân quyền RBAC (4 vai trò) & Cô lập dữ liệu đa Workspace (RLS)
- **Hồ sơ**: `P-ROLES` (`qa_viewer`, `qa_runner`, `qa_editor`, `qa_owner`, `qa_outsider`)
- **Các bước thao tác UI**:
  1. Đăng nhập lần lượt 3 vai trò hạn chế bằng các `BrowserContext` riêng (tránh dính cookie/localStorage):
     - **`qa_viewer` (Người xem)**:
       - Kiểm tra Sidebar hiện đúng nhãn vai trò `Người xem`.
       - Đi qua `Requirements`, `Cases`, `CaseEditor`, `Suites`, `SchedulePanel`, `LiveRunPage`, `Settings (general, providers, agent, mcp, references)` → xác minh **mọi nút tạo/sửa/promote/chạy/điều khiển/Take Control/lưu cài đặt đều bị ẩn hoặc disable**; không bấm vào được rồi ăn lỗi 403 thô.
     - **`qa_runner` (Người chạy)**:
       - Xác minh chạy được case/suite và điều khiển được LiveRun (`Tạm dừng`/`Tiếp tục`/`Huỷ`/`Take Control`), **nhưng không sửa/promote được ca và không quản trị được Settings**.
     - **`qa_editor` (Biên tập)**:
       - Xác minh tạo/sửa/promote được yêu cầu, ca, bộ ca và chạy được test, **nhưng không đổi được tên workspace, Provider BYOK, MCP, Permissions Matrix, Credentials**.
  2. **Kiểm tra cô lập RLS (`qa_outsider`)**:
     - Đăng nhập bằng `qa_outsider` (chỉ có quyền ở `WS-ISOLATED`).
     - Dán trực tiếp URL của workspace `P-FULL` (`/w/<P-FULL-id>`, `/w/<P-FULL-id>/cases`, `/w/<P-FULL-id>/settings/providers`, `/w/<P-FULL-id>/runs/<runId>`) → xác minh bị chặn hoàn toàn (403/404/ErrorView sạch), **không rò rỉ bất kỳ tên ca, yêu cầu, phiên chat hay provider nào của `P-FULL`**.
- **Bug Radar**: Nút `Sửa`/`Xóa`/`Lưu` quên kiểm tra `canManage`/`canEdit` khiến viewer bấm được rồi nổ toast lỗi chung chung; đổi tài khoản trong cùng trình duyệt không xóa React Query cache khiến tài khoản sau thoáng thấy dữ liệu tài khoản trước.

---

## 6. Tầng 2 — Kế hoạch Bounded DFS Crawler (Quét sạch mọi ngóc ngách UI)

Sau khi kiểm tra các luồng nghiệp vụ chính, Agent chạy **Bounded DFS Crawler** để tự động len lỏi vào mọi tab, dropdown, modal, popover, route con dễ bị sót.

### 6.1. Định nghĩa Đồ thị & Thuật toán duyệt

- **Chữ ký trạng thái chuẩn hóa (`StateKey`)** — dùng để chống lặp vô hạn:
  ```text
  StateKey = (
    normalizeRoute(location.pathname),   // VD: /w/:wid/cases/:cid
    activeTabsSignature,                 // danh sách [role="tab"][aria-selected="true"]
    openOverlaySignature,                // [role="dialog"] / [role="menu"] đang mở nếu có
    viewportProfile,                     // desktop-1440 | laptop-1280 | mobile-390
    themeProfile                         // dark | light | high-contrast
  )
  ```
- **Giới hạn an toàn**:
  - `maxDepth = 4` (tính từ mỗi root entry của Sidebar/Settings).
  - `maxStatesPerRun = 120`.
  - Timeout mỗi bước click/điều hướng: `5000ms`.
- **Phân loại cạnh (Action Classifier) trước khi DFS click**:
  - **Cạnh an toàn (đi sâu & backtrack)**:
    - Mọi link điều hướng nội bộ cùng origin (`/w/...`).
    - Tab, Sub-tab, Accordion/Expand button, Dropdown trigger, Inspector tabs, Command Palette (`Ctrl+K`), nút mở dialog tạo/xem (mở ra kiểm tra UI + `O4`/`O6` rồi đóng ngay bằng `Esc`).
    - Bộ lọc (filter/search) và phân trang.
  - **Cạnh có tác dụng phụ (BỎ QUA trong pha DFS chính — đã test ở Tầng 1 & Tầng 4)**:
    - Nút chứa từ khóa phá/ghi: `Xóa`, `Thu hồi`, `Revoke`, `Huỷ`, `Đăng xuất`, `Quét & dọn dẹp`, `Chạy slots`, `Áp dụng`, `Promote`, nút `type="submit"` trong form ghi dữ liệu.
- **Thuật toán từng bước tại mỗi Node**:
  1. Kiểm tra `StateKey` đã nằm trong `visited` chưa → nếu rồi thì bỏ qua.
  2. Đánh dấu `visited.add(StateKey)`, chờ `networkidle` (tối đa `2000ms`) hoặc ổn định DOM.
  3. Chạy ngay toàn bộ cảm biến `O1`..`O6` tại trạng thái hiện tại.
  4. Liệt kê toàn bộ phần tử tương tác khả kiến (`a`, `button`, `[role="tab"]`, `[role="menuitem"]`, `[role="switch"]`, `[role="combobox"]`) không nằm trong danh sách destructive.
  5. Nếu `depth < maxDepth`: với từng phần tử chưa thử ở node này, thực hiện click → kiểm tra `O3` (Dead-Click) → nếu sinh ra `StateKey` mới thì đệ quy `dfs(childState, depth + 1)` → sau đó **backtrack** về trạng thái cha (thứ tự ưu tiên: nhấn `Esc` nếu mở overlay → bấm nút Đóng `×` → `page.goBack()` → điều hướng trực tiếp về URL cha nếu cần).

### 6.2. 5 Lượt chạy DFS bắt buộc (`DFS-01`..`DFS-05`)

| Mã lượt | Hồ sơ dữ liệu | Tài khoản | Viewport | Theme / Contrast | Loại lỗi nhắm bắt |
|---|---|---|---|---|---|
| `DFS-01` | `P-EMPTY` | `qa_owner` | `1440×900` | Dark / Normal | Crash khi mảng rỗng, empty-state thiếu/lỗi, nút bấm vào gây 400/500 khi chưa có dữ liệu |
| `DFS-02` | `P-FULL` | `qa_owner` | `1440×900` | Dark / Normal | Dead click, modal lồng nhau, tràn bảng/chữ tiếng Việt dài, lỗi console ngầm |
| `DFS-03` | `P-FULL` | `qa_owner` | `1280×720` | Light + High Contrast | Mất tương phản chữ/nền, viền biến mất, bị che nút trên màn laptop 720p |
| `DFS-04` | `P-FULL` | `qa_owner` | `390×844` | Dark / Normal | Mobile drawer không đóng sau khi chọn link, tràn ngang (`scrollWidth > innerWidth`), bảng không cuộn được |
| `DFS-05` | `P-ROLES` | `qa_viewer` | `1440×900` | Dark / Normal | Nút mutate quên ẩn/disable ở quyền chỉ đọc gây 403 hoặc lỗi UI |

### 6.3. Ngưỡng phủ tối thiểu của DFS (Coverage Gate)

Sau khi kết thúc 5 lượt DFS, file `dfs-graph.json` phải xác nhận đã đi qua **100%**:
- 18/18 mẫu route trong mục 2.1.
- 7/7 mục con của `Settings`.
- 6/6 manager trong `Agent & Skills` và `MCP & Quyền`.
- 3/3 tab của `Right Inspector` (cả 2 chế độ của `Live Browser`).
- `CommandPalette`, `UserMenu`, `ConnectProviderDialog`, `CustomProviderForm`, modal Tạo/Xóa dự án.

---

## 7. Tầng 4 — Kịch bản Edge-Case, Validation & Fault Injection (`E-01`..`E-08`)

Các kịch bản này nhắm thẳng vào những tình huống người dùng thật hay làm hỏng ứng dụng nhất:

| Mã | Nhóm lỗi | Thao tác kiểm thử cụ thể | Kỳ vọng bắt buộc |
|---|---|---|---|
| `E-01` | Form Fuzzing & Validation | Trên các form chính (Login, Tạo dự án, Custom Provider, Yêu cầu, Skill, Profile, Command, MCP, Dataset, Schedule), thử lần lượt: (a) submit trống / chỉ khoảng trắng `"   "`; (b) chuỗi dài 400 ký tự tiếng Việt có dấu + emoji; (c) payload XSS `<img src=x onerror=alert(1)>` và `<script>alert(1)</script>`; (d) URL SSRF `http://127.0.0.1:8000` & `http://169.254.169.254/latest/meta-data` (với SSRF guard bật); (e) YAML/JSON lỗi cú pháp. | Validate sạch, báo lỗi tiếng Việt dễ hiểu; không thực thi XSS (render text thuần); SSRF bị từ chối ở backend; không vỡ layout vì chuỗi dài. |
| `E-02` | Double-Click & Spam Submit | Click đúp liên tiếp (< 50ms) vào nút: `Tạo dự án`, `Tạo yêu cầu`, `Gửi tin nhắn Chat`, `Áp dụng` trên `DiffProposalCard`, `Quét & dọn dẹp hết hạn`, `Nạp manifest`. | Nút tự disable trong lúc pending; **chỉ tạo đúng 1 bản ghi / 1 hành động**, không sinh duplicate hay treo UI. |
| `E-03` | Deep-Link, F5 & Route lỗi | Mở trực tiếp trong tab mới + nhấn F5 tại mọi URL sâu (`/chat/$sid`, `/cases/$cid`, `/runs/$rid`, `/live/$rid`, `/compare?run_a=&run_b=`, `/settings/mcp`, `/experiments/$revId`). Sau đó thử URL sai ID (`/cases/00000000-0000-0000-0000-000000000000`, `/runs/khong-ton-tai`, `/settings/muc-khong-co`). | URL hợp lệ khôi phục đúng nội dung; URL sai hiển thị `ErrorView`/`EmptyView` hoặc fallback lịch sự, không trắng trang, không vòng lặp redirect. |
| `E-04` | Xung đột đồng thời (`412 If-Match`) & Dữ liệu chưa lưu | Mở 2 tab song song vào cùng 1 `CaseEditorPage`: Tab 1 sửa & chờ autosave thành công → Tab 2 sửa & bấm lưu. Ngoài ra, sửa 1 trường chưa kịp lưu rồi bấm link rời trang. | Tab 2 nhận đúng trạng thái Conflict (`412`) và hiển thị thông báo/hướng xử lý rõ ràng, **không âm thầm ghi đè** bản của Tab 1. |
| `E-05` | Mạng chậm & Backend 500/503 | Dùng `page.route()` của Playwright: (a) trễ `2500ms` cho API list/detail/save → quan sát trạng thái loading; (b) ép trả `500`/`503` cho 1 trang (Overview, Cases, Chat, Providers) → bấm nút `Thử lại` sau khi bỏ chặn. | Có `LoadingView`/disable nút rõ ràng khi chậm; hiện `ErrorView`/toast thân thiện khi 500/503; bấm `Thử lại` phục hồi hoàn toàn không cần F5. |
| `E-06` | Đứt kết nối SSE & WebSocket | Khi đang mở `Chat` (đang stream) và `LiveRunPage` (SSE + WS `browser-stream`), dùng Playwright abort/ngắt kết nối stream 1 lần rồi mở lại. | Hiển thị trạng thái `Đang kết nối lại…`, tự nối lại với `after_seq`/`cursor` mà không mất/trùng sự kiện; không treo tab hay bắn lỗi console liên thanh. |
| `E-07` | Đồng bộ Cache chéo trang (React Query) | Kiểm tra 6 cặp nhạy cảm **không bấm F5**: (1) Đổi tên workspace ở `Settings` → Titlebar/Sidebar; (2) Tạo/Revoke Provider → `ModelPicker` ở Chat; (3) Thêm/Tắt Skill & Command → popup `@`/`/` ở Chat; (4) Áp dụng Diff ở Chat → `CaseEditorPage` & `CasesListPage`; (5) Tạo Yêu cầu/Case/Suite → KPI trên `OverviewPage`; (6) Áp dụng Healing ở `RunDetailPage` → `CaseEditorPage`. | 6/6 cặp phải phản ánh dữ liệu mới ngay lập tức khi chuyển trang, không bị hiển thị dữ liệu cũ. |
| `E-08` | Phím tắt, Focus & Accessibility | Thao tác toàn bộ bằng bàn phím (`Tab`, `Shift+Tab`, `Enter`, `Space`, `Esc`) trên Login, Command Palette, `ConnectProviderDialog`, `ChatComposer` (popover `@` và `/`). Kiểm tra nhấn `Ctrl+K` khi focus đang ở trong textarea Chat và trong Monaco Editor. | Focus đi theo thứ tự hợp lý, không kẹt focus, `Esc` đóng được mọi popover/modal theo đúng tầng (đóng popup `@` trước, không thoát nhầm trang). |

---

## 8. Thứ tự thực thi đề xuất (4 Waves)

1. **Wave 1 — Khởi động & Smoke vỏ ứng dụng**: Dựng môi trường + 4 Seed Profiles + gắn `O1`..`O6` → chạy `J-01` và `DFS-01 (P-EMPTY)`. Nếu có lỗi P0 chặn toàn cục (không login được, crash Shell) → báo ngay trước khi chạy tiếp.
2. **Wave 2 — 8 Hành trình nghiệp vụ còn lại**: Chạy tuần tự `J-02` → `J-03` → `J-04` → `J-05` → `J-06` → `J-07` → `J-08` → `J-09` (mỗi Journey tạo `BrowserContext` sạch hoặc reset trạng thái cần thiết để lỗi không dây chuyền).
3. **Wave 3 — Quét sâu Bounded DFS**: Chạy `DFS-02`, `DFS-03`, `DFS-04`, `DFS-05` và xuất báo cáo phủ bề mặt (`dfs-graph.json`).
4. **Wave 4 — Phá & Săn lỗi biên**: Chạy `E-01` → `E-08`.

---

## 9. Quy chuẩn Artifacts & Báo cáo Bug đầu ra

Agent thực thi xuất toàn bộ kết quả vào thư mục tạm không commit: `artifacts/qa-audit/<YYYYMMDD-HHMM>/`:

```text
artifacts/qa-audit/<YYYYMMDD-HHMM>/
├── summary.md                 # Báo cáo tổng quan tiếng Việt (pass/fail, coverage, danh sách bug theo P0-P3)
├── bugs.json                  # Danh sách bug có cấu trúc để phân loại & theo dõi sửa lỗi
├── dfs-graph.json             # Toàn bộ StateKey, cạnh đã duyệt, cảnh báo DEAD_CLICK & Layout
└── evidence/
    └── BUG-001/
        ├── repro-steps.md     # Các bước bấm từng thao tác để người thật tái hiện trong 30 giây
        ├── screenshot.png     # Ảnh chụp màn hình ngay thời điểm lỗi (có highlight phần tử nếu liên quan)
        ├── trace.zip          # Playwright trace (nếu bật tracing)
        ├── console.log        # Console error & pageerror gần nhất
        └── network-errors.json# Request/Response >= 400 hoặc WS close event liên quan
```

### Phân loại mức độ nghiêm trọng (Severity)

| Mức | Định nghĩa | Ví dụ điển hình trên AgentQA |
|---|---|---|
| **P0 — Nghiêm trọng tối đa** | Crash trắng trang, chặn hoàn toàn luồng cốt lõi, vi phạm bảo mật hoặc tính trung thực nghiên cứu | Lộ `CANARY_SECRET`; rò rỉ dữ liệu chéo workspace (RLS); vượt được Research Lock trên RQ1–RQ3; không đăng nhập được; Chat tự gắn verdict thay Verify |
| **P1 — Cao** | Một tính năng chính không hoàn thành được bằng thao tác UI hoặc làm mất/sai dữ liệu | Form không lưu được; nút chính bị dead-click; áp dụng Diff không đổi Case; Take Control không nhận chuột/phím; viewer bấm được nút xóa |
| **P2 — Trung bình** | Chức năng vẫn dùng được bằng cách đi vòng nhưng trải nghiệm xấu hoặc không nhất quán | Stale cache phải F5 mới thấy; lỗi hiện raw JSON/tiếng Anh kỹ thuật; tràn ngang trên mobile `390×844`; F5 mất ngữ cảnh/lặp tin nhắn; `Esc` không đóng modal |
| **P3 — Thấp** | Lỗi thẩm mỹ, chính tả, khoảng cách, thiếu trạng thái rỗng tinh gọn | Chữ bị cắt nhẹ không che nội dung, icon lệch, nhãn tiếng Việt chưa đồng nhất |

### Mẫu ghi nhận mỗi Bug trong `summary.md`

```markdown
### [BUG-001] [P1] Tiêu đề ngắn gọn mô tả triệu chứng người dùng thấy
- **Nguồn phát hiện**: `J-02` bước 7 / Cảm biến `O2`
- **Bối cảnh**: Route `/w/<wid>`, Role `owner`, Viewport `1440×900`, Theme `dark`
- **Tái hiện**:
  1. Vào `/w/<wid>/settings/providers`, tạo Custom Provider `"BYOK QA Audit"`.
  2. Bấm `Chat` trên Sidebar (không bấm F5), mở `ModelPicker`.
- **Thực tế**: Danh sách model không hiển thị `"BYOK QA Audit"`; phải F5 mới xuất hiện.
- **Kỳ vọng**: `ModelPicker` cập nhật tức thì ngay sau khi tạo provider.
- **Bằng chứng**: `evidence/BUG-001/screenshot.png`, `evidence/BUG-001/console.log`, `evidence/BUG-001/network-errors.json`
```

---

## 10. Lệnh giao việc mẫu cho Playwright Agent

Có thể sao chép trực tiếp đoạn chỉ dẫn sau để giao cho agent thực thi:

```text
Đọc kỹ kế hoạch tại `docs/plans/human-like-playwright-qa-plan.md` và thực thi kiểm thử chức năng + UI toàn hệ thống AgentQA bằng Playwright như người dùng thật.

Yêu cầu bắt buộc:
1. Dựng môi trường kiểm thử cô lập theo Mục 3 (API + PostgreSQL test profile + web build mới nhất + Fixture Taskboard + Fake LLM & Fake MCP local server; không đọc `.env`, không gọi API LLM thật).
2. Gắn đầy đủ 6 cảm biến chạy ngầm (`O1`–`O6`) vào mọi page/context.
3. Chạy đủ 4 Waves: 9 Hành trình người dùng thật (`J-01`..`J-09`, 100% thao tác UI không đi tắt bằng API), 5 lượt Bounded DFS (`DFS-01`..`DFS-05`), và 8 kịch bản Edge-Case/Fault (`E-01`..`E-08`).
4. Tuyệt đối KHÔNG sửa mã nguồn sản phẩm để né lỗi. Ghi nhận mọi bug thật kèm đầy đủ bằng chứng vào `artifacts/qa-audit/<timestamp>/` theo đúng chuẩn Mục 9, sau đó tóm tắt danh sách bug theo mức độ P0–P3 và tỷ lệ phủ bề mặt hệ thống.
```
