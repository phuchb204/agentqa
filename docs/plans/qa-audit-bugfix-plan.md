# Kế hoạch xử lý 9 lỗi sản phẩm phát hiện qua kiểm thử Playwright toàn hệ thống

- **Ngày lập**: 2026-12-13
- **Trạng thái**: Đã nghiệm thu FIX-01..FIX-09; 14/14 lệnh kiểm tra bắt buộc PASS
- **Nguồn phát hiện**: Lượt kiểm thử 4 Waves (`J-01`..`J-09`, `DFS-01`..`DFS-05`, `E-01`..`E-08`) theo [kế hoạch kiểm thử Playwright như người dùng thật](./human-like-playwright-qa-plan.md) với tỷ lệ phủ **18/18 route (100%)**, **7/7 mục Settings**, **10/10 overlay & Inspector**, **0 lỗi P0**.
- **Thư mục bằng chứng tham chiếu**: `artifacts/qa-audit/20261213-1926/` (`summary.md`, `bugs.json`, `dfs-graph.json`, `evidence/BUG-001`..`BUG-017`).

---

## 1. Phạm vi & Bảng tổng hợp 9 lỗi sản phẩm cần sửa

Trong 17 bản ghi tự động từ cảm biến `O1`–`O6`, sau khi đối chiếu ảnh chụp màn hình và stack trace có **9 lỗi sản phẩm thật** (gom các cặp triệu chứng `O1`/`O2` cùng nguyên nhân gốc).

| Mã Fix | Mức độ | ID bằng chứng | Lớp / Khu vực | Tóm tắt triệu chứng | Tệp đích chính |
|---|---|---|---|---|---|
| `FIX-01` | **P1** | `BUG-006`, `BUG-007`, `BUG-008` | Backend (`Platform/Chat`) | HTTP 500 `AttributeError: 'RevisionView' object has no attribute 'id'` khi gọi/duyệt `start_case_run` hoặc `start_suite_run` trong Chat | `src/agentqa/platform/chat/tools.py` |
| `FIX-02` | **P1** | `BUG-017` | Backend (`Platform/API`) | HTTP 500 thay vì 404 khi gọi `GET .../cases/{id}/revisions` (và 2 endpoint `list_*_revisions` tương tự) với UUID không tồn tại | `src/agentqa/platform/api/revisions.py` |
| `FIX-03` | **P2** | `BUG-010` | Backend + Web (`LiveRunPage`, `LiveBrowserViewport`, `streams.py`) | Lượt chạy đã kết thúc (`succeeded`/terminal) vẫn bật nút `Take Control`/`Pause`/`Step`/`Tạm dừng`/`Tiếp tục`/`Huỷ`, hiện `"Đang kết nối lại..."` và placeholder chờ CDP screencast | `apps/web/src/features/live/stream-factory.ts`, `stream.ts`, `LiveRunPage.tsx`, `apps/web/src/features/browser/useBrowserStream.ts`, `LiveBrowserViewport.tsx`, `BrowserChrome.tsx`, `src/agentqa/platform/api/streams.py` |
| `FIX-04` | **P2** | `BUG-014`, `BUG-015` | Web (`Settings`, `Providers`) | Vai trò `viewer`/không phải `owner` mở Settings bắn `GET /credential-references` và `GET /settings/retention` → HTTP 403 trên console/network | `apps/web/src/features/providers/ProvidersPage.tsx`, `apps/web/src/features/settings/SettingsPage.tsx` |
| `FIX-05` | **P2** | `BUG-016` | Web (`Settings/Retention` & form submit) | Click đúp `< 50ms` nút `Quét & dọn dẹp hết hạn` gửi trùng 2 request `POST .../retention/sweep` | `apps/web/src/features/settings/SettingsPage.tsx` (và rà soát các nút submit quan trọng khác) |
| `FIX-06` | **P2** | `BUG-011`, `BUG-012` | Backend + Web (`CaseEditorPage`) | Mở ca ở trạng thái `ready` (chưa có draft) gọi `GET .../cases/{id}/draft` → HTTP 404 & `console.error` đỏ mỗi lần truy cập | `src/agentqa/platform/api/revisions.py`, `apps/web/src/api/client.ts` |
| `FIX-07` | **P2** | `BUG-001`, `BUG-002` | Backend + Web (`Auth` / `SessionGate`) | Mở `/` chưa đăng nhập (khi `auto_login=false`) tự gọi `POST /api/v1/auth/local-session` → HTTP 403 & `console.error` đỏ | `src/agentqa/platform/api/auth.py`, `apps/web/src/api/client.ts`, `apps/web/src/App.tsx` |
| `FIX-08` | **P2** | `BUG-004` | Web (`EmbeddedBrowserPane`) | Đóng Right Inspector khi WebSocket `/browser/stream` đang handshake sinh lỗi `WebSocket is closed before the connection is established` | `apps/web/src/features/browser/useEmbeddedBrowser.ts` (và rà soát `useBrowserStream.ts`) |
| `FIX-09` | **P3** | `BUG-013` | Web (`SettingsPage`) | Ô tìm kiếm thanh Settings rail không hỗ trợ tìm kiếm tiếng Việt không dấu (`"tuy chon"` không khớp `"Tùy chọn"`) | `apps/web/src/features/settings/SettingsPage.tsx` (và đồng bộ tìm kiếm provider nếu cần) |

> **Lưu ý loại trừ (không phải lỗi sản phẩm)**: `BUG-003` (kịch bản bấm Profile trước khi skeleton tải xong), `BUG-005` (heuristic `already_ran_tool` của Fake LLM), và `BUG-009` (kịch bản kiểm tra nút `Tạo nội dung trống` trước khi `CaseEditorPage` nạp xong) là sai lệch timing/fake của script kiểm thử. Không cần sửa mã sản phẩm cho 3 mục này.

---

## 2. Nguyên tắc bắt buộc khi triển khai

Tuân thủ chặt chẽ [AGENTS.md](../../AGENTS.md):

1. **Không comment trong mã nguồn**: dùng tên hàm, biến và cấu trúc rõ nghĩa.
2. **Giữ nguyên kiến trúc 5 lớp** (`Contracts`, `Models`, `Agent`, `Verify`, `Platform`), không vi phạm biên `lint-imports`.
3. **Giữ nguyên bất biến bảo mật & nghiên cứu**:
   - Không hạ quyền bảo vệ backend trên `/credential-references`, `/settings/retention`, `/auth/local-session` (gọi API trực tiếp không đủ quyền vẫn phải bị chặn `403`).
   - Giữ nguyên Research Lock cho `RQ1–RQ3`, provenance `human_intervention` / `tainted_by_human`, và độc lập của `Verify`.
4. **Không sửa test cũ để né lỗi**: chỉ bổ sung test mới hoặc mở rộng assertion hợp lệ; nếu thay đổi chữ ký OpenAPI/endpoint backend thì bắt buộc chạy lại `uv run --locked python tools/export_schemas.py` và `pnpm --dir apps/web generate:client`.
5. **Tách nhánh rõ ràng** nếu commit (`fix/qa-audit-bugs` + Conventional Commits), không push thẳng `main`.

---

## 3. Thiết kế chi tiết từng hạng mục (`FIX-01`..`FIX-09`)

### `FIX-01` [P1] Sửa HTTP 500 `RevisionView.id` trong `ChatToolRuntime._resolve_revision_id`

- **Vị trí lỗi**: `src/agentqa/platform/chat/tools.py` dòng 656 (`return chosen.id`).
- **Nguyên nhân gốc**: `RevisionService.list_revisions` trả danh sách `RevisionView` có thuộc tính `revision_id: UUID`, không có thuộc tính `id`. Khi LLM gọi `start_case_run` hoặc `start_suite_run` mà chỉ truyền `case_id` / `suite_id` (không truyền `case_revision_id` / `suite_revision_id`), hàm `_resolve_revision_id` truy cập `chosen.id` gây `AttributeError` → HTTP 500.
- **Cách sửa**:
  1. Đổi `return chosen.id` thành `return chosen.revision_id`.
  2. Rà soát toàn bộ tệp `src/agentqa/platform/chat/tools.py` đối với mọi kết quả từ `self._revisions.list_revisions(...)` hoặc `RevisionView` (ví dụ trong `get_case`, `get_suite`, `get_requirement`, `start_case_run`, `start_suite_run`, `propose_*`) để chắc chắn không còn chỗ nào dùng `.id` trên `RevisionView`.
- **Kiểm chứng bắt buộc**:
  - Thêm unit/integration test trong `tests/platform/test_chat_runtime.py` (hoặc tệp test chat phù hợp): gọi tool `start_case_run` chỉ với `case_id` (bỏ qua `case_revision_id`) cả hai nhánh duyệt qua `decide_approval` (`approved_once` / `approved_session`) lẫn tự động thực thi ở lượt kế tiếp → khẳng định không nổ 500 và trả `run_id` hợp lệ.
  - Test tương tự cho `start_suite_run` chỉ truyền `suite_id`.

### `FIX-02` [P1] Chuyển `IdentityError` thành 404/403 trong các endpoint `list_*_revisions`

- **Vị trí lỗi**: `src/agentqa/platform/api/revisions.py`:
  - `list_case_revisions` (dòng 320–325)
  - `list_environment_revisions` (dòng 373–380) — lỗi anh em cùng mẫu
  - `list_entity_revisions` (dòng 406–415) — lỗi anh em cùng mẫu
- **Nguyên nhân gốc**: `RevisionService.list_revisions` ném `IdentityError(ErrorCode.NOT_FOUND, "Không tìm thấy entity trong scope")` khi `entity_id` không tồn tại hoặc ngoài scope workspace, nhưng 3 handler GET trên không bọc `try ... except IdentityError as error: raise to_api_error(error) from error` như các handler `POST` cùng tệp.
- **Cách sửa**:
  1. Bọc lệnh gọi `_service(request).list_revisions(...)` trong cả 3 handler bằng `try / except IdentityError as error: raise to_api_error(error) from error`.
  2. Rà soát thêm `get_case_draft`, `validate_case_draft`, `list_cases`, `list_applications`, `list_entities` trong cùng tệp và các router API anh em (`requirements.py`, `suites.py`, `runs.py`, `experiments.py`) xem còn endpoint nào để lọt `IdentityError` thành 500 không.
- **Kiểm chứng bắt buộc**:
  - Thêm test trong `tests/platform/test_revisions.py`: gọi `GET /cases/00000000-0000-0000-0000-000000000000/revisions`, `GET /applications/00000000-0000-0000-0000-000000000000/environment-revisions`, `GET /requirements/00000000-0000-0000-0000-000000000000/revisions`, `GET /suites/00000000-0000-0000-0000-000000000000/revisions` → tất cả trả **HTTP 404** chuẩn `ErrorResponse` thay vì 500.

### `FIX-03` [P2] Đóng sạch trạng thái & vô hiệu hóa điều khiển trên `LiveRunPage` và `LiveBrowserViewport` khi lượt chạy đã kết thúc (terminal)

- **Vị trí lỗi**:
  - `apps/web/src/features/live/stream-factory.ts` (dòng 32–35)
  - `apps/web/src/features/live/stream.ts` (dòng 50–51, 97–98)
  - `apps/web/src/features/live/LiveRunPage.tsx` (dòng 32–36, 49–64, 114–151)
  - `apps/web/src/features/browser/useBrowserStream.ts` (xử lý event `closed` & `read_only_reason`)
  - `apps/web/src/features/browser/LiveBrowserViewport.tsx` & `BrowserChrome.tsx`
  - `src/agentqa/platform/api/streams.py` (dòng 153–162 & handler command `take_control`/`pause`/`resume`/`step`/`input`/`navigate`)
- **Nguyên nhân gốc**:
  1. Trong `stream-factory.ts`, khi nhận SSE event `closed`, trình duyệt không gọi `source.close()`. `EventSource` lập tức nhận EOF từ server, phát `onerror` → `dispatch({ type: "stream_error" })`, ghi đè trạng thái từ đã đóng thành `reconnecting: true` (`"Đang kết nối lại…"`).
  2. `LiveRunPage.tsx` giữ `refetchInterval: 3000` vô hạn và render 3 nút `Tạm dừng`, `Tiếp tục`, `Huỷ` luôn enabled kể cả khi `terminal === true`, đồng thời truyền `canControl` (không trừ `terminal`) xuống `LiveBrowserViewport`.
  3. Backend WS `browser_stream` (`streams.py`) chỉ gán `read_only_reason` cho `research_run` hoặc `insufficient_role`, chưa gán `read_only_reason = "run_terminal"` (và chưa chặn các lệnh điều khiển) khi `state["status"] in TERMINAL_STATUSES`.
  4. Trong `LiveBrowserViewport.tsx`, khi chưa có frame nào và stream đã nhận `closed`, vùng canvas vẫn hiện dòng `"Đang chờ luồng CDP Screencast từ Browser Supervisor..."` thay vì thông báo lượt chạy đã kết thúc.
- **Cách sửa**:
  1. **SSE (`stream-factory.ts` + `stream.ts`)**:
     - Khi nhận event `closed`, gọi `source.close()` ngay sau `handlers.onClosed(payload.status)`.
     - Trong `liveReducer`, khi `action.type === "stream_error"` mà `state.closedStatus !== null` hoặc `state.snapshot` đã ở trạng thái terminal thì giữ `reconnecting: false`, `connected: false`.
  2. **`LiveRunPage.tsx`**:
     - Dùng `refetchInterval: (query) => (isTerminalStatus(query.state.data?.status) ? false : 3000)`.
     - Khi `terminal` (hoặc `state.closedStatus !== null`):
       - Hiển thị trạng thái kết nối rõ ràng: `"Lượt chạy đã kết thúc"` (không hiện `"Đang kết nối lại…"`).
       - Disable 3 nút `Tạm dừng`, `Tiếp tục`, `Huỷ` (hoặc không cho gửi control mới).
       - Truyền `canControl={canControl && !terminal}` và `terminal={terminal}` xuống `<LiveBrowserViewport>`.
  3. **Backend WS (`streams.py`)**:
     - Nếu `state["status"] in TERMINAL_STATUSES` và chưa có `read_only_reason`, gán `read_only_reason = "run_terminal"` (vẫn ưu tiên `"research_run"` trước để không đổi hành vi Research Lock).
     - Chặn mọi message `take_control` / `pause` / `resume` / `step` / `input` / `navigate` khi run đã terminal với phản hồi từ chối gọn gàng.
  4. **Viewport (`useBrowserStream.ts`, `LiveBrowserViewport.tsx`, `BrowserChrome.tsx`)**:
     - Khi nhận message `closed` từ WS, cập nhật thêm `streamClosed = true` và `controlState.read_only_reason = controlState.read_only_reason ?? "run_terminal"` (vẫn giữ nguyên chuỗi trạng thái `"Browser stream đã đóng (...)"` trong `[role="status"]` để tương thích 100% với `tools/ui_harness/scenario_live.py`!).
     - Disable các nút `Pause`, `Step`, `Take Control`, `Element Picker` khi `terminal || streamClosed || !interactiveAllowed`.
     - Khi `frame === null && (terminal || streamClosed)`, hiển thị thông điệp rõ ràng trên stage: `"Lượt chạy đã kết thúc — luồng trình duyệt trực tiếp đã đóng."` kèm gợi ý xem chi tiết/artifact.
- **Kiểm chứng bắt buộc**:
  - Cập nhật/thêm unit test trong `apps/web/src/features/live/stream.test.ts`, `LiveRunPage.test.tsx`, `LiveBrowserViewport.test.tsx`.
  - Thêm test backend WS cho terminal run trong `tests/platform/` (gửi `take_control` vào run đã `succeeded` bị từ chối và `read_only_reason == "run_terminal"`).
  - Xác nhận `uv run --locked python tools/run_ui_e2e.py --scenario live` và `--scenario v2_full` vẫn PASS 100%.

### `FIX-04` [P2] Chặn gọi API quản trị gây HTTP 403 trên UI cho vai trò `viewer` / non-owner

- **Vị trí lỗi**:
  - `apps/web/src/features/providers/ProvidersPage.tsx` dòng 109–112 (`legacyRefsQuery`)
  - `apps/web/src/features/settings/SettingsPage.tsx` dòng 199 (`RetentionSection`), dòng 449–506 (`ReferencesSection`), dòng 722–735 (`RetentionSection`)
- **Nguyên nhân gốc**:
  - Backend khóa `GET /credential-references` và `GET /settings/retention` bằng `Permission.SETTINGS_MANAGE` (đúng thiết kế bảo mật — giữ nguyên).
  - Tuy nhiên frontend vẫn gọi cả 2 query này vô điều kiện ngay cả khi `canManage === false`, tạo lỗi 403 hàng loạt trên console/network và lỗi tải đỏ trên tab Retention.
- **Cách sửa**:
  1. **`ProvidersPage.tsx`**: thêm `enabled: canManage` vào `legacyRefsQuery`.
  2. **`SettingsPage.tsx` → `ReferencesSection`**:
     - Thêm `enabled: canManage` vào `referencesQuery`.
     - Render khối `<p className="oc-settings-row__desc" data-testid="settings-permission-note">Vai trò hiện tại không có quyền xem cấu hình credential; liên hệ chủ sở hữu workspace.</p>` trực tiếp khi `!canManage` (không chờ `referencesQuery.isError`). Điều này vừa loại bỏ hoàn toàn HTTP 403 từ UI, vừa thỏa mãn 100% `tools/ui_harness/scenario_admin.py` (dòng 121 và 133–142)!
  3. **`SettingsPage.tsx` → `RetentionSection`**:
     - Truyền prop `canManage` từ `SettingsPage` (`<RetentionSection workspaceId={workspaceId} canManage={canManage} />`).
     - Thêm `enabled: canManage` vào `statusQuery`.
     - Khi `!canManage`: hiển thị thông báo quyền hạn lịch sự (ví dụ `data-testid="retention-permission-note"`: `"Vai trò hiện tại không có quyền xem hoặc chạy dọn dẹp chính sách lưu giữ; liên hệ chủ sở hữu workspace."`), không hiển thị nút `Quét & dọn dẹp hết hạn` và không gọi `GET /settings/retention`.
  4. Rà soát nhanh các tab Settings khác (`general`, `agent`, `mcp`, `workers`) để bảo đảm không có query nào khác trả 403 cho `viewer`/`editor`/`runner`.
- **Kiểm chứng bắt buộc**:
  - Thêm test Vitest trong `ProvidersPage.test.tsx` và test mới cho `SettingsPage` với `canManage={false}`: xác nhận `listCredentialReferences` và `getRetentionStatus` **không bị gọi** (`toHaveBeenCalledTimes(0)`), nhưng thông báo quyền hạn hiển thị đúng.
  - Chạy `uv run --locked python tools/run_ui_e2e.py --scenario admin` xác nhận cả UI viewer lẫn backend 403 guard đều PASS.

### `FIX-05` [P2] Chống gửi đúp (double-click `< 50ms`) trên nút `Quét & dọn dẹp hết hạn` và các thao tác ghi trọng yếu

- **Vị trí lỗi**: `apps/web/src/features/settings/SettingsPage.tsx` dòng 729–777 (`RetentionSection`).
- **Nguyên nhân gốc**: `disabled={sweepMutation.isPending}` cập nhật bất đồng bộ theo chu kỳ render React; khi người dùng click đúp trong `< 50ms` (hoặc phản hồi cục bộ hoàn tất quá nhanh), handler `onClick` kịp gọi `sweepMutation.mutate()` 2 lần.
- **Cách sửa**:
  1. Trong `RetentionSection`, dùng `const sweepInFlightRef = useRef(false)` kiểm tra đồng bộ trước khi gọi `sweepMutation.mutate()` (đặt `true` ngay lập tức, reset `false` trong `onSettled` sau một nhịp tối thiểu hoặc ngay khi settle nếu đang in-flight).
  2. Rà soát tương tự các nút thao tác đơn trong `CasesListPage` (`createCase`), `RequirementsPage` (`Tạo yêu cầu`), `ExperimentsListPage` (`Nạp manifest`), `DiffProposalCard` (`Áp dụng`) để bảo đảm có khóa đồng bộ chống double-click bằng ref khi đang pending.
- **Kiểm chứng bắt buộc**:
  - Thêm unit test Vitest kích hoạt 2 click đồng bộ liên tiếp trên nút `Quét & dọn dẹp hết hạn` → xác nhận `api.sweepRetention` chỉ được gọi **đúng 1 lần**.

### `FIX-06` [P2] Loại bỏ lỗi HTTP 404 trên console khi mở Ca kiểm thử `ready` chưa có draft

- **Vị trí lỗi**:
  - `src/agentqa/platform/api/revisions.py` dòng 225–244 (`get_case_draft`)
  - `apps/web/src/api/client.ts` dòng 592–600 (`getDraft`)
- **Nguyên nhân gốc**: `CaseEditorPage` luôn gọi `GET /api/v1/workspaces/{workspace_id}/cases/{case_id}/draft` khi mở bất kỳ ca nào. Với ca chỉ có revision `ready` (chưa tạo draft), server trả `404 Not Found`. Dù client xử lý `404 -> null`, trình duyệt vẫn luôn in lỗi đỏ `Failed to load resource: 404` vào console & network.
- **Cách sửa (tương thích ngược 100%)**:
  1. Trên `get_case_draft` (`src/agentqa/platform/api/revisions.py`): thêm query parameter tùy chọn `optional: bool = Query(default=False)`.
     - Nếu `draft is None`:
       - Khi `optional is True`: trả `Response(status_code=204)` (không body, không lỗi 4xx/5xx trên DevTools).
       - Khi `optional is False`: giữ nguyên `raise ApiError(404, ErrorCode.NOT_FOUND, "Chưa có draft")` để tương thích tuyệt đối với các API caller/test cũ.
     - Bổ sung kiểm tra `except IdentityError as error: raise to_api_error(error) from error` nếu `get_draft` có thể ném lỗi scope.
  2. Chạy `uv run --locked python tools/export_schemas.py` và `pnpm --dir apps/web generate:client` để cập nhật OpenAPI + typed client.
  3. Trong `apps/web/src/api/client.ts` → `getDraft`: truyền `query: { optional: true }` và xử lý `if (result.response.status === 204 || result.response.status === 404) return null;`.
- **Kiểm chứng bắt buộc**:
  - Thêm test backend trong `tests/platform/test_revisions.py`:
    - `GET .../draft` (mặc định) khi chưa có draft → `404`.
    - `GET .../draft?optional=true` khi chưa có draft → `204`.
    - `GET .../draft?optional=true` khi đã có draft → `200` kèm `ETag`.
  - Mở `CaseEditorPage` của ca `ready` bằng Playwright → 0 lỗi 404 trên console/network.

### `FIX-07` [P2] Loại bỏ lỗi HTTP 403 `POST /api/v1/auth/local-session` khi tải trang đăng nhập `/`

- **Vị trí lỗi**:
  - `src/agentqa/platform/api/auth.py` dòng 134–189
  - `apps/web/src/App.tsx` dòng 87–116 (`SessionGate`)
  - `apps/web/src/api/client.ts` (`session`, `localSession`)
- **Nguyên nhân gốc**: Khi người dùng chưa đăng nhập mở `/`, `SessionGate` gọi `GET /api/v1/auth/session` (nhận 401), sau đó gọi mù `POST /api/v1/auth/local-session` ngay cả khi server chạy với `auto_login=False` → server trả `403 Forbidden`, gây lỗi đỏ trên console mỗi lần mở trang Login.
- **Cách sửa (bảo toàn 100% bảo mật)**:
  1. Thêm endpoint read-only công khai nhẹ nhàng `GET /api/v1/auth/mode` (hoặc `GET /api/v1/auth/capabilities`) trong `src/agentqa/platform/api/auth.py` trả về HTTP 200:
     ```json
     {"local_auto_login": false}
     ```
     (chỉ trả `true` khi `runtime.profile.kind == "local" and runtime.profile.auto_login and is_loopback_host(client_host)` — tuyệt đối không lộ thông tin user hay secret).
  2. Giữ nguyên `POST /api/v1/auth/local-session` trả `403` nếu có client cố tình gọi trực tiếp khi `auto_login=False`.
  3. Chạy `uv run --locked python tools/export_schemas.py` và `pnpm --dir apps/web generate:client`.
  4. Trong `apps/web/src/App.tsx` (`SessionGate`): chỉ gọi `api.localSession()` khi `!isExplicitlyLoggedOut()` **và** `authMode.local_auto_login === true` (mặc định `false` nếu endpoint không trả `true`).
  5. *(Tùy chọn nâng cao)*: Kiểm tra xem `GET /api/v1/auth/session` có cần giữ 401 cho các test/caller hiện tại không — giữ nguyên 401 để không phá bất kỳ test bảo mật nào.
- **Kiểm chứng bắt buộc**:
  - Thêm test backend trong `tests/platform/test_auth.py` (hoặc tệp test auth hiện có):
    - Với `RuntimeProfile.local(auto_login=False)`: `GET /api/v1/auth/mode` trả `200 {"local_auto_login": false}`; gọi thẳng `POST /api/v1/auth/local-session` vẫn trả `403`.
    - Với `RuntimeProfile.local(auto_login=True)` từ loopback: `GET /api/v1/auth/mode` trả `200 {"local_auto_login": true}`.
  - Thêm test Vitest trong `apps/web/src/App.test.tsx`: khi `local_auto_login: false`, `SessionGate` không gọi `localSession()`.

### `FIX-08` [P2] Đóng WebSocket an toàn khi unmount lúc đang `CONNECTING` trong `useEmbeddedBrowser` & `useBrowserStream`

- **Vị trí lỗi**:
  - `apps/web/src/features/browser/useEmbeddedBrowser.ts` dòng 150–163
  - Rà soát tương tự `apps/web/src/features/browser/useBrowserStream.ts` (hàm cleanup trong `useEffect`)
- **Nguyên nhân gốc**: Khi người dùng đóng Right Inspector nhanh lúc WebSocket mới tạo (`readyState === 0` / `WebSocket.CONNECTING`), hàm cleanup gọi ngay `current.close()`, khiến Chromium phát lỗi console và sự kiện `ws_error`: `"WebSocket is closed before the connection is established."`.
- **Cách sửa**:
  1. Tạo helper đóng socket an toàn dùng chung (ví dụ `closeSocketSafely(socket: BrowserSocketLike | null)` trong `useBrowserStream.ts` hoặc module browser dùng chung):
     - Gỡ `socket.onmessage = null`, `socket.onerror = null`, `socket.onclose = null`.
     - Nếu `socket.readyState === 0` (`CONNECTING`): gán `socket.onopen = () => { socket.onopen = null; socket.close(); }` thay vì gọi `.close()` ngay lúc đang handshake.
     - Nếu `socket.readyState === 1` (`OPEN`): gọi `socket.close()`.
     - (Lưu ý: với fake socket trong unit test Vitest, đảm bảo nếu `readyState === 1` vẫn gọi `close()` đồng bộ như cũ, còn `readyState === 0` thì đóng ngay khi `onopen` kích hoạt.)
  2. Áp dụng `closeSocketSafely` trong cleanup của cả `useEmbeddedBrowser.ts` và `useBrowserStream.ts`.
  3. Bổ sung vòng đời backend `WorkspaceBrowserEngine` sau bằng chứng tái kiểm: các socket mở đồng thời phải dùng chung task khởi tạo browser/session, hủy một request không hủy startup dùng chung; shutdown chờ startup hoàn tất, hủy và thu hồi task screencast rồi đóng đúng browser/context/Playwright đã tạo. Khi khởi tạo session thất bại phải đóng context trước khi thử lại.
  4. Tiêu chí quan sát bổ sung cho FIX-08: nhiều request capture đồng thời chỉ khởi tạo một browser và một context cho cùng workspace; hủy request đầu vẫn cho request sau thành công; shutdown không để task/transport Playwright treo. Khóa hồi quy bằng fake browser trong `tests/platform/test_browser_engine_lifecycle.py` và tái kiểm thao tác đóng Inspector nhanh với log teardown sạch.

- **Kiểm chứng bắt buộc**:
  - Thêm unit test Vitest mô phỏng unmount khi fake socket đang ở `readyState = 0`: khẳng định không gọi `close()` ngay lập tức lúc `CONNECTING`, và tự gọi `close()` ngay khi `onopen` kích hoạt; khi `readyState = 1`, gọi `close()` ngay khi unmount.

### `FIX-09` [P3] Hỗ trợ tìm kiếm tiếng Việt không dấu trên Settings rail (và rà soát bộ lọc Providers)

- **Vị trí lỗi**: `apps/web/src/features/settings/SettingsPage.tsx` dòng 110–113.
- **Nguyên nhân gốc**: `filter.trim().toLowerCase()` so sánh trực tiếp chuỗi có dấu nên `"tuy chon"` không khớp `"Tùy chọn"`, `"nha cung cap"` không khớp `"Nhà cung cấp"`, `"quyen"` không khớp `"Quyền"`.
- **Cách sửa**:
  1. Tạo hàm chuẩn hóa tiếng Việt không dấu `normalizeVietnameseSearch(text: string): string` (dùng `.normalize("NFD").replace(/[\u0300-\u036f]/g, "").replace(/[đĐ]/g, "d").toLowerCase().trim()`).
  2. Áp dụng trong `SettingsPage.tsx` để lọc `SECTIONS` (đối chiếu cả `label`, `subtitle` và `key`).
  3. Kiểm tra thêm trường hợp: nếu người dùng đang ở một mục con mà từ khóa tìm kiếm lọc hết danh sách (0 kết quả), hiển thị thông báo nhỏ `"Không tìm thấy mục cài đặt phù hợp."` trên rail và không làm trắng phần nội dung bên phải.
  4. Áp dụng cùng hàm chuẩn hóa cho ô tìm kiếm trong `ProvidersPage.tsx` để trải nghiệm tìm kiếm nhất quán toàn khu vực Settings.
- **Kiểm chứng bắt buộc**:
  - Thêm unit test Vitest cho `SettingsPage`: nhập `"tuy chon"` khớp mục `Tùy chọn`, nhập `"nha cung cap"` khớp `Nhà cung cấp`, nhập `"zzz-khong-co"` hiện trạng thái rỗng gọn gàng trên rail mà không crash.

---

## 4. Thứ tự thực hiện đề xuất (4 Chặng)

1. **Chặng 1 — Sửa 2 lỗi Backend P1 (`FIX-01`, `FIX-02`)**:
   - Sửa `tools.py:656` + rà soát toàn tệp `RevisionView`; sửa `revisions.py` `list_*_revisions` + viết unit/integration test `pytest`.
2. **Chặng 2 — Sửa các lỗi Backend + Contract P2 (`FIX-06`, `FIX-07`, phần WS của `FIX-03`)**:
   - Thêm `optional` query param ở `get_case_draft`, thêm `GET /api/v1/auth/mode`, bổ sung `read_only_reason = "run_terminal"` trên `streams.py`.
   - Chạy sinh lại schema & web client:
     ```text
     uv run --locked python tools/export_schemas.py
     pnpm --dir apps/web generate:client
     ```
3. **Chặng 3 — Sửa các lỗi Frontend P2 & P3 (`FIX-03`, `FIX-04`, `FIX-05`, `FIX-08`, `FIX-09`)**:
   - Sửa `stream-factory.ts`, `stream.ts`, `LiveRunPage.tsx`, `useBrowserStream.ts`, `LiveBrowserViewport.tsx`, `BrowserChrome.tsx`, `useEmbeddedBrowser.ts`, `ProvidersPage.tsx`, `SettingsPage.tsx`, `App.tsx`, `client.ts`.
   - Bổ sung unit test Vitest tương ứng cho từng fix.
4. **Chặng 4 — Kiểm chứng toàn diện (Gate bắt buộc + Tái kiểm Playwright)**:
   - Chạy đủ 14 lệnh kiểm tra bắt buộc theo `AGENTS.md` (không bỏ sót lệnh nào).
   - Build lại `apps/web` và chạy tái kiểm Playwright trực tiếp bằng thao tác UI thật trên các kịch bản từng phát sinh 9 lỗi trên (`J-01`, `J-04`, `J-06`, `J-08`, `J-09`, `DFS-02`, `DFS-05`, `E-02`, `E-03`) với đủ 6 cảm biến `O1`–`O6` để xác nhận **0 lỗi tái xuất hiện**.

---

## 5. Checklist nghiệm thu cuối cùng (Definition of Done)

Phiên thực thi chỉ được xem là hoàn tất khi **100%** các mục sau đạt `PASS`:

- [x] Tất cả 9 lỗi `FIX-01`..`FIX-09` đã sửa đúng nguyên nhân gốc, không để lại comment trong code.
- [x] Có test tự động mới (pytest + Vitest) khóa hồi quy cho từng lỗi trong 9 lỗi.
- [x] Pass đủ toàn bộ lệnh kiểm tra bắt buộc từ repo root:
  ```text
  uv run --locked ruff check .
  uv run --locked ruff format --check .
  uv run --locked lint-imports
  uv run --locked pytest -q
  uv run --locked python tools/export_schemas.py --check
  uv run --locked python tools/check_plan_coverage.py
  uv run --locked python tools/run_acceptance.py --models fake
  uv run --locked python tools/run_ui_e2e.py
  pnpm --dir apps/web generate:client:check
  pnpm --dir apps/web lint
  pnpm --dir apps/web format:check
  pnpm --dir apps/web typecheck
  pnpm --dir apps/web test
  pnpm --dir apps/web build
  ```
- [x] Tái kiểm bằng Playwright trên môi trường cô lập xác nhận toàn bộ 9 lỗi (0 HTTP 500 trên Chat approval/messages & invalid case revisions, 0 HTTP 403 trên Settings cho `viewer` và trang Login `/`, 0 HTTP 404 khi mở `ready` case, 0 `ws_error` khi đóng Inspector nhanh, nút `Take Control`/Live controls bị khóa và không hiện `"Đang kết nối lại..."` trên terminal run, click đúp Retention Sweep chỉ bắn 1 POST, tìm `"tuy chon"` khớp `"Tùy chọn"`).
- [x] Không tạo/sửa file thừa trong repo (không commit `artifacts/qa-audit/`, không commit `.env` hay file tạm).

---

## Bằng chứng triển khai và kiểm chứng

| Hạng mục | Test hồi quy tự động |
|---|---|
| FIX-01 | `tests/api/test_chat.py`: case/suite qua approved_once, approved_session, lượt tự động kế tiếp; đọc case/suite/requirement |
| FIX-02 | `tests/platform/test_revisions.py`: bốn endpoint với UUID không tồn tại trả ErrorResponse 404 |
| FIX-03 | `tests/api/test_browser_stream.py`: năm trạng thái terminal, run chuyển terminal sau kết nối; Vitest stream, stream-factory, LiveRunPage và LiveBrowserViewport |
| FIX-04 | Vitest ProvidersPage và SettingsPage: viewer/editor/runner không gọi API quản trị; admin E2E giữ backend 403 |
| FIX-05 | Vitest SettingsPage: hai click đồng bộ, phản hồi nhanh vẫn chỉ một POST; áp dụng khóa dùng chung cho bốn thao tác ghi đã rà soát |
| FIX-06 | Pytest draft mặc định 404, optional 204, có draft 200 + ETag; Vitest API client xác minh query và null |
| FIX-07 | Pytest auth mode theo auto_login/loopback, gọi local-session trực tiếp vẫn 403; Vitest SessionGate cả capability true/false |
| FIX-08 | Vitest socket-lifecycle cho hai hooks; `tests/platform/test_browser_engine_lifecycle.py`: 5 test startup đồng thời, hủy request, lỗi khởi tạo và shutdown thu hồi tài nguyên |
| FIX-09 | Vitest SettingsPage: tìm không dấu, `quyen`, trạng thái rỗng giữ nội dung; Providers dùng chung chuẩn hóa |

Schema và typed client đã sinh lại bằng hai lệnh write trong Chặng 2. Live khi nhận SSE `closed` lấy thêm một snapshot cuối trước khi dừng polling để hiển thị control effective đã áp dụng. `.gitattributes` cố định CRLF cho 10 baseline có SHA-256 gốc theo CRLF, giữ nguyên digest và nội dung nghiên cứu.

Bằng chứng cục bộ: `artifacts/qa-audit/20261213-bugfix/` (log gate, script tái kiểm, ảnh và trace). Thư mục này bị Git bỏ qua; không chứa `.env` hay API key thật. Nghiệm thu hoàn tất ngày 2026-12-14: pytest 1072 passed (2 skip symlink theo điều kiện Windows có sẵn), Vitest 87 passed, acceptance 36/36, UI E2E 7/7 với 62 kiểm tra; tái kiểm Playwright đủ 9 FIX, O1–O6 không có finding và log teardown sạch. Kết quả từng lệnh nằm trong `summary.md` và `validation.json` tại thư mục bằng chứng này. Test PostgreSQL dùng `AGENTQA_TEST_PGPORT=15432` do cổng mặc định thuộc vùng Windows dành riêng.

---

## 6. Prompt mẫu để giao cho phiên khác chạy `/goal`

Sao chép nguyên văn đoạn sau (thêm `/goal` ở đầu khi gửi trong phiên mới):

```text
/goal Đọc kỹ kế hoạch sửa lỗi tại `docs/plans/qa-audit-bugfix-plan.md`, nội quy `AGENTS.md` và bằng chứng kiểm thử liên quan trong `artifacts/qa-audit/20261213-1926/` (nếu còn trên máy).

Mục tiêu bắt buộc:
1. Triển khai sửa triệt để toàn bộ 9 lỗi sản phẩm thật (`FIX-01` đến `FIX-09`) theo đúng 4 chặng trong `docs/plans/qa-audit-bugfix-plan.md`, ưu tiên xử lý trước 2 lỗi P1 (`tools.py:656` và `revisions.py` `list_*_revisions`) rồi đến các lỗi P2 và P3.
2. Tuyệt đối tuân thủ `AGENTS.md`: không viết comment trong mã nguồn, không vi phạm biên 5 lớp (`lint-imports`), không làm suy yếu kiểm tra quyền backend (`403` khi gọi API trực tiếp không đủ quyền) hay Research Lock (`RQ1–RQ3`), không sửa test cũ để né lỗi.
3. Nếu có thay đổi OpenAPI/endpoint backend (`FIX-06`, `FIX-07`), bắt buộc chạy lại `uv run --locked python tools/export_schemas.py` và `pnpm --dir apps/web generate:client` rồi xác minh ở chế độ `--check`.
4. Viết test tự động khóa hồi quy (pytest + Vitest) cho cả 9 hạng mục `FIX-01`..`FIX-09`.
5. Chạy và đảm bảo PASS 100% toàn bộ 14 lệnh kiểm tra bắt buộc trong `AGENTS.md` (bao gồm `pytest`, `run_acceptance.py --models fake`, `run_ui_e2e.py`, và toàn bộ suite `apps/web`).
6. Sau khi build `apps/web`, chạy một lượt kiểm chứng Playwright trên môi trường cô lập (không đọc `.env`, không gọi API LLM thật) bao phủ lại tất cả các luồng từng phát sinh 9 lỗi kèm cảm biến `O1`–`O6` để xác nhận 0 lỗi tái xuất hiện.
7. Không dừng giữa chừng cho tới khi tất cả checklist trong Mục 5 của `docs/plans/qa-audit-bugfix-plan.md` đều đạt PASS. Kết thúc bằng tóm tắt ngắn gọn các tệp đã sửa, kết quả từng lệnh kiểm tra và kết quả tái kiểm Playwright.
```
