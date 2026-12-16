# Kịch bản thiết kế phiên bản 3 của AgentQA

Mỗi số bước trùng với số thông điệp trong biểu đồ tuần tự tương ứng. Kịch bản ghi các trường hợp không vẽ hết trên hình ở phần ngoại lệ. Tên lớp biên và điều khiển có thể là vai trò thiết kế cho các handler hoặc hàm theo biểu đồ lớp; các bước ghi rõ khi đã giản lược đường triển khai.

Đối chiếu giáo trình: [Bảng 1.6 và biểu đồ tuần tự](../BG_HP_TTTN_2_CNPM_2020_final/01_CHUONG_1_QUY_TRINH_VA_VONG_DOI_PHAT_TRIEN_PHAN_MEM.md) · [Mục 4.3.2, kịch bản thiết kế phiên bản 3](../BG_HP_TTTN_2_CNPM_2020_final/04_CHUONG_4_THIET_KE.md).

## UC-01 — Soạn ca và quản lý bản sửa đổi (Hình 3.6)

**Tác nhân**: Người kiểm thử
**Tiền điều kiện**: Đã đăng nhập, có quyền sửa hoặc chốt ca trong workspace. Trang soạn ca đang mở bản nháp và biết `edit_version` hiện tại.
**Hậu điều kiện**: Bản nháp được lưu và giao diện hiển thị phiên bản đã chốt nếu đủ điều kiện. Khi lỗi, giao diện hiển thị lỗi và trạng thái phiên bản vẫn theo máy chủ.

| Bước | Thông điệp trên biểu đồ | Diễn giải |
|---|---|---|
| 1 | `Người kiểm thử` → `CaseEditorPage` · `Chọn lưu bản nháp` | Người kiểm thử nhập nội dung và chọn lưu. |
| 2 | `CaseEditorPage` → `CaseRevisionApi` · `patch_case_draft(case_id, payload)` | Trang gửi nội dung nháp và phiên bản qua `If-Match`. |
| 3 | `CaseRevisionApi` → `RevisionService` · `save_draft(case_id, content, edit_version)` | API gọi dịch vụ trong phạm vi workspace và quyền đã xác thực. |
| 4 | `RevisionService` → `CaseRevisionApi` · `DraftState` | Dịch vụ lưu bản nháp vào giao dịch và trả nội dung cùng phiên bản mới. |
| 5 | `CaseRevisionApi` → `CaseEditorPage` · `DraftResponse` | API đóng gói trạng thái bản nháp. |
| 6 | `CaseEditorPage` → `CaseEditorPage` · `validateCaseContent(content)` | Khi nội dung bản nháp thay đổi, trang kiểm tra cấu trúc cục bộ và cập nhật danh sách lỗi. |
| 7 | `CaseEditorPage` → `Người kiểm thử` · `Hiển thị bản nháp và lỗi cấu trúc` | Giao diện hiển thị trạng thái đã lưu và các lỗi tìm được, nếu có. |
| 8 | `Người kiểm thử` → `CaseEditorPage` · `Xác nhận chốt phiên bản` | Người có quyền xác nhận chốt bản nháp. |
| 9 | `CaseEditorPage` → `CaseRevisionApi` · `promote_case_draft(case_id)` | Trang gửi yêu cầu chốt kèm `If-Match`. |
| 10 | `CaseRevisionApi` → `RevisionService` · `promote_draft(case_id, edit_version)` | Dịch vụ kiểm tra phiên bản và xác thực nội dung phía máy chủ trước khi chốt. |
| 11 | `RevisionService` → `CaseRevisionApi` · `PromotionReceipt` | Trả biên nhận gồm định danh và thông tin của bản sửa đổi đã chốt. |
| 12 | `CaseRevisionApi` → `CaseEditorPage` · `PromotionResponse` | API chuyển biên nhận thành phản hồi HTTP. |
| 13 | `CaseEditorPage` → `Người kiểm thử` · `Hiển thị bản đã chốt` | Trang hiển thị kết quả và làm mới danh sách bản sửa đổi. |

**Ngoại lệ và phạm vi**

- Ở bước 3, nếu phiên bản lệch, API trả `412`. Trang đọc lại bản nháp và báo xung đột hoặc báo bản máy chủ đã thay đổi. Dừng luồng lưu thành công.
- Ở bước 10, nếu phiên bản lệch hoặc nội dung không hợp lệ, trang hiển thị lỗi và chưa chốt. API validate riêng có thể dùng trong kịch bản kiểm tra qua API; thao tác kiểm tra của trang ở bước 6 là cục bộ.

Mã đối chiếu: [CaseEditorPage.tsx L75](../../apps/web/src/features/cases/CaseEditorPage.tsx#L75) · [revisions.py L268](../../src/agentqa/platform/api/revisions.py#L268) · [service.py L273](../../src/agentqa/platform/revisions/service.py#L273)

## UC-02 — Chạy ca và đọc kết luận (Hình 3.8)

**Tác nhân**: Người kiểm thử
**Tiền điều kiện**: Ca và môi trường đủ điều kiện gửi chạy. Trong chế độ nhúng, vòng đời API gọi `EmbeddedLocalWorker.start()`, khởi động vòng `_loop()` gọi `poll_once()` độc lập với yêu cầu HTTP. Chế độ tiến trình riêng dùng `WorkerDaemon.run_forever()`.
**Hậu điều kiện**: Job hợp lệ có kết quả đã ghi và lease được giải phóng theo trạng thái. Người kiểm thử đọc được kết luận khi lượt chạy đã kết thúc.

| Bước | Thông điệp trên biểu đồ | Diễn giải |
|---|---|---|
| 1 | `Người kiểm thử` → `RunLaunchView` · `Chọn chạy ca` | Người kiểm thử chọn ca và môi trường rồi gửi chạy. |
| 2 | `RunLaunchView` → `RunApi` · `submit_run(workspace_id, body)` | Giao diện gọi API gửi lượt. |
| 3 | `RunApi` → `RunService` · `submit(SubmitRequest)` | Dịch vụ tạo snapshot, lưu lượt và ghi job vào PostgreSQL nếu đủ điều kiện. |
| 4 | `RunService` → `RunApi` · `SubmitOutcome` | Trả mã lượt, trạng thái tiếp nhận và lý do chặn nếu có. |
| 5 | `RunApi` → `RunLaunchView` · `HTTP 202 và SubmitRunResponse` | API trả kết quả tiếp nhận. Phản hồi chưa chứa kết luận kiểm thử. |
| 6 | `RunLaunchView` → `Người kiểm thử` · `Hiển thị mã lượt` | Giao diện hiển thị mã và trạng thái ban đầu. |
| 7 | `EmbeddedLocalWorker` → `RunWorker` · `run_once()` | Một lượt `poll_once()` phát hiện việc chờ và gọi worker. Phần này chạy độc lập với việc trình duyệt nhận phản hồi HTTP. |
| 8 | `RunWorker` → `JobQueue` · `claim(worker_id)` | Worker yêu cầu lấy job và lease từ hàng đợi lưu trong PostgreSQL. |
| 9 | `JobQueue` → `RunWorker` · `ClaimResult` | Trả job đã nhận và lease hợp lệ. |
| 10 | `RunWorker` → `RunWorker` · `_load(execution_id)` | Worker đọc snapshot và cấu hình đã lưu để nạp `ExecutionSpec`. |
| 11 | `RunWorker` → `RunCoordinator` · `execute(spec)` | Gửi ca sang bộ điều phối; trong triển khai nhúng lời gọi đi qua `RemoteCoordinator` và Supervisor. |
| 12 | `RunCoordinator` → `VerifyGate` · `evaluate_gate(profile, verdict, context)` | Bộ điều phối đánh giá tiêu chí chấp nhận theo hồ sơ, kết luận và ngữ cảnh. |
| 13 | `VerifyGate` → `RunCoordinator` · `GateDecision` | Trả quyết định gate cho bộ điều phối. |
| 14 | `RunCoordinator` → `RunWorker` · `ExecutionOutcome` | Trả trạng thái, verdict và kết quả thực thi. |
| 15 | `RunWorker` → `RunWorker` · `_finalize(spec, outcome)` | Worker ghi kết quả vào kho lưu trữ. |
| 16 | `RunWorker` → `JobQueue` · `release(lease_id, job_state)` | Giải phóng lease theo trạng thái của job. |
| 17 | `JobQueue` → `RunWorker` · `Hoàn tất giải phóng lease` | Hàng đợi hoàn tất cập nhật lease. |
| 18 | `RunWorker` → `EmbeddedLocalWorker` · `WorkerSummary` | Trả tóm tắt lượt xử lý cho vòng thăm dò. |
| 19 | `Người kiểm thử` → `RunLaunchView` · `Chọn xem kết luận` | Người kiểm thử mở kết quả của lượt đã kết thúc. |
| 20 | `RunLaunchView` → `RunApi` · `get_run_result(workspace_id, run_id)` | Trang gửi yêu cầu đọc kết quả theo mã lượt. |
| 21 | `RunApi` → `RunReadModel` · `run_result(workspace_id, principal_id, run_id)` | API đọc trạng thái, verdict và gate từ dữ liệu đã lưu. |
| 22 | `RunReadModel` → `RunApi` · `Kết quả đã lưu` | Trả kết quả tương ứng với lượt và quyền của người xem. |
| 23 | `RunApi` → `RunLaunchView` · `RunResultResponse` | API trả kết quả đã chốt. |
| 24 | `RunLaunchView` → `Người kiểm thử` · `Hiển thị verdict và gate` | Trang hiển thị kết luận và chi tiết. |

**Điều kiện trên hình**

- Bước 7–18 · Vòng worker phát hiện việc chờ.

**Ngoại lệ và phạm vi**

- Bước 1–6 là gửi yêu cầu, bước 7–18 là xử lý nền và bước 19–24 là lượt đọc độc lập. Vị trí hiển thị không hàm ý worker phải chờ trình duyệt nhận HTTP 202.
- Nếu `claim()` trả `None`, `run_once()` trả `None`, không nạp ca. Nếu job hoặc dữ liệu nạp lỗi, worker ghi lỗi hoặc đưa job vào trạng thái cách ly theo nhánh xử lý. Nếu người dùng xem trước khi lượt kết thúc, API trả `409` tại bước 23.
- Lifeline `EmbeddedLocalWorker` là bên khởi động xử lý nền. `RunCoordinator` trong hình là vai trò nhận lời gọi `execute` qua Supervisor, như biểu đồ lớp UC-02.

Mã đối chiếu: [application.py L154](../../src/agentqa/platform/api/application.py#L154) · [embedded_worker.py L138](../../src/agentqa/platform/runs/embedded_worker.py#L138) · [worker_daemon.py L315](../../src/agentqa/platform/runs/worker_daemon.py#L315) · [worker.py L64](../../src/agentqa/platform/runs/worker.py#L64) · [runs.py L310](../../src/agentqa/platform/api/runs.py#L310)

## UC-03 — Theo dõi trình duyệt và xem bằng chứng (Hình 3.10)

**Tác nhân**: Người kiểm thử
**Tiền điều kiện**: Đã xác thực và có quyền đọc lượt trong workspace. Tiếp quản yêu cầu quyền điều khiển và lượt chưa kết thúc. Luồng chính minh họa chế độ nhúng.
**Hậu điều kiện**: Trang hiển thị sự kiện, khung hình và vật chứng. Tiếp quản hợp lệ có dấu can thiệp; lượt nghiên cứu vẫn ở chế độ chỉ đọc.

| Bước | Thông điệp trên biểu đồ | Diễn giải |
|---|---|---|
| 1 | `Người kiểm thử` → `LiveRunPage` · `Mở trang theo dõi` | Người kiểm thử mở trang của một lượt có quyền đọc. |
| 2 | `LiveRunPage` → `RunObservationApi` · `stream_events(run_id, cursor)` | Trang mở SSE từ vị trí đã đọc. |
| 3 | `RunObservationApi` → `LiveRunPage` · `StreamingResponse (SSE)` | API mở luồng SSE để cung cấp trạng thái và sự kiện. |
| 4 | `RunObservationApi` → `EventService` · `query_durable(run_id, cursor)` | Bộ phát SSE truy vấn các sự kiện sau cursor. |
| 5 | `EventService` → `RunObservationApi` · `list[dict]` | Dịch vụ trả các bản ghi; API dùng `run_seq` để cập nhật cursor. |
| 6 | `RunObservationApi` → `LiveRunPage` · `run_event` | API gửi bản ghi lên luồng SSE để trang cập nhật sự kiện. |
| 7 | `LiveRunPage` → `LiveBrowserViewport` · `render(props)` | Trang dựng khung trình duyệt cho lượt đang theo dõi. |
| 8 | `LiveBrowserViewport` → `BrowserStreamApi` · `browser_stream(socket, ws, run_id)` | Viewport yêu cầu mở WebSocket. |
| 9 | `BrowserStreamApi` → `LiveBrowserViewport` · `Khung hình và trạng thái` | Máy chủ gửi khung hình hoặc trạng thái qua kênh đã mở. |
| 10 | `Người kiểm thử` → `LiveRunPage` · `Chọn xem vật chứng` | Người kiểm thử chọn bản ghi vật chứng có thể đọc. |
| 11 | `LiveRunPage` → `RunObservationApi` · `get_artifact_content(artifact_id)` | Trang yêu cầu nội dung vật chứng. |
| 12 | `RunObservationApi` → `ArtifactService` · `open_bytes(workspace_id, principal_id, artifact_id)` | Dịch vụ kiểm tra quyền và trạng thái rồi đọc nội dung. |
| 13 | `ArtifactService` → `RunObservationApi` · `bytes` | Dịch vụ trả dữ liệu vật chứng đã kiểm tra. |
| 14 | `RunObservationApi` → `LiveRunPage` · `Response` | API gửi nội dung cho trang để hiển thị. |
| 15 | `Người kiểm thử` → `LiveBrowserViewport` · `Chọn tiếp quản` | Người có quyền yêu cầu tiếp quản trình duyệt. |
| 16 | `LiveBrowserViewport` → `BrowserStreamApi` · `control(take_control)` | Viewport gửi yêu cầu điều khiển qua WebSocket. |
| 17 | `BrowserStreamApi` → `DynamicSupervisorFrameClient` · `send_control(session_key, op, actor)` | Với lượt điều khiển được, API chuyển lệnh qua client động. |
| 18 | `DynamicSupervisorFrameClient` → `SupervisorFrameClient` · `send_control(session_key, op, actor)` | Client động chọn endpoint của phiên và gọi client kết nối. |
| 19 | `SupervisorFrameClient` → `SupervisorServer` · `browser_control` | Client gửi yêu cầu điều khiển qua giao thức Supervisor. |
| 20 | `SupervisorServer` → `SupervisorRuntime` · `apply_browser_control(run_key, op, actor)` | Supervisor áp dụng chuyển trạng thái trong runtime. |
| 21 | `SupervisorRuntime` → `SupervisorServer` · `control_state và intervention` | Runtime trả trạng thái và dữ liệu can thiệp, nếu có. |
| 22 | `SupervisorServer` → `SupervisorFrameClient` · `Kết quả điều khiển` | Supervisor trả phản hồi về client. |
| 23 | `SupervisorFrameClient` → `DynamicSupervisorFrameClient` · `Kết quả điều khiển` | Client gửi kết quả về lớp chọn endpoint. |
| 24 | `DynamicSupervisorFrameClient` → `BrowserStreamApi` · `Kết quả điều khiển` | API nhận trạng thái và thông tin can thiệp. |
| 25 | `BrowserStreamApi` → `EventService` · `append(human_intervention)` | API ghi nhận can thiệp. Đường xử lý này đồng thời cập nhật dấu taint của lượt. |
| 26 | `EventService` → `BrowserStreamApi` · `AppendedEvent` | Dịch vụ trả thông tin sự kiện đã ghi. |
| 27 | `BrowserStreamApi` → `LiveBrowserViewport` · `control_state (tainted_by_human)` | API gửi trạng thái sau tiếp quản, gồm dấu can thiệp. |
| 28 | `BrowserStreamApi` → `LiveBrowserViewport` · `control_rejected (read_only_reason)` | Với lượt chỉ đọc, API từ chối và trả lý do về viewport. |

**Điều kiện trên hình**

- Bước 4–6 · Còn kết nối SSE.
- Bước 17–28 · Cho phép tiếp quản / Lượt chỉ đọc hoặc không được phép (nhánh thứ hai từ bước 28).

**Ngoại lệ và phạm vi**

- Nếu lượt nghiên cứu hoặc thiếu quyền, nhánh bước 28 không gọi Supervisor và không ghi can thiệp.
- Nếu ghi sự kiện thất bại sau khi tiếp quản, API hoàn lại quyền điều khiển và gửi `control_rejected`. Với cấu hình endpoint riêng, bước 17 gọi `SupervisorFrameClient` trực tiếp.
- Khung hình WebSocket và bản ghi SSE là hai luồng riêng. Thao tác xem vật chứng là yêu cầu HTTP độc lập.

Mã đối chiếu: [events.py L64](../../src/agentqa/platform/api/events.py#L64) · [artifacts.py L76](../../src/agentqa/platform/api/artifacts.py#L76) · [streams.py L248](../../src/agentqa/platform/api/streams.py#L248) · [server.py L175](../../src/agentqa/platform/supervisor/server.py#L175)

## UC-04 — Cấu hình kết nối và mô hình (Hình 3.12)

**Tác nhân**: Kỹ sư kiểm thử
**Tiền điều kiện**: Người dùng đăng nhập với quyền quản lý cấu hình của workspace. Kịch bản chuẩn dùng kết nối xác thực bằng API key.
**Hậu điều kiện**: Kết nối được lưu và các vai trò mô hình tham chiếu đúng kết nối đã chọn. Kết quả trả về giao diện chỉ chứa thông tin công khai.

| Bước | Thông điệp trên biểu đồ | Diễn giải |
|---|---|---|
| 1 | `Kỹ sư kiểm thử` → `ProvidersPage` · `Nhập và lưu kết nối` | Kỹ sư điền thông tin kết nối trong hộp thoại của trang Nhà cung cấp. |
| 2 | `ProvidersPage` → `ProviderApi` · `create_provider_connection(workspace_id, body)` | Giao diện gửi dữ liệu kết nối tới API. |
| 3 | `ProviderApi` → `ProviderService` · `create_connection(scope, input)` | API chuyển yêu cầu và phạm vi workspace đã xác thực. |
| 4 | `ProviderService` → `CredentialService` · `create_envelope(session, workspace_id, ref, plaintext, actor)` | Dịch vụ mã hóa thông tin xác thực để lưu khi tạo kết nối API key. |
| 5 | `CredentialService` → `ProviderService` · `CredentialVersion` | Trả phiên bản tham chiếu thông tin xác thực. |
| 6 | `ProviderService` → `ProviderApi` · `ProviderConnectionSpec` | Trả cấu hình kết nối công khai từ bản ghi đã lưu. |
| 7 | `ProviderApi` → `ProvidersPage` · `ProviderConnectionSpec` | API trả thông tin kết nối cho giao diện. |
| 8 | `ProvidersPage` → `Kỹ sư kiểm thử` · `Hiển thị kết nối` | Giao diện hiển thị kết nối đã tạo. |
| 9 | `Kỹ sư kiểm thử` → `ProvidersPage` · `Lưu lựa chọn mô hình` | Kỹ sư chọn kết nối và mô hình cho vai trò LLM hoặc decision. |
| 10 | `ProvidersPage` → `ProviderApi` · `update_workspace_model_bindings(workspace_id, body)` | Giao diện gửi các trường lựa chọn theo từng vai trò. |
| 11 | `ProviderApi` → `ProviderService` · `set_bindings(scope, input)` | Dịch vụ kiểm tra kết nối và mô hình rồi lưu liên kết trong workspace. |
| 12 | `ProviderService` → `ProviderApi` · `WorkspaceModelBinding` | Trả cấu hình gồm các tham chiếu của hai vai trò. |
| 13 | `ProviderApi` → `ProvidersPage` · `WorkspaceModelBinding` | API trả cấu hình đã lưu. |
| 14 | `ProvidersPage` → `Kỹ sư kiểm thử` · `Hiển thị cấu hình mô hình` | Giao diện cập nhật giá trị của từng vai trò. |

**Điều kiện trên hình**

- Bước 4–5 · Có API key cần lưu.

**Ngoại lệ và phạm vi**

- Nếu thông tin kết nối không hợp lệ hoặc không có quyền, API trả lỗi và không xác nhận tạo kết nối. Nếu chọn mô hình không thuộc kết nối, bước 11 không cập nhật binding.
- `ProvidersPage` đại diện trang và hộp thoại tạo kết nối của trang. Không đưa giá trị bí mật vào kịch bản hoặc hình. Phạm vi hình là kết nối và mô hình; phần cấu hình kỹ năng và công cụ không đi qua các thao tác trên.

Mã đối chiếu: [ConnectProviderDialog.tsx L104](../../apps/web/src/features/providers/ConnectProviderDialog.tsx#L104) · [service.py L161](../../src/agentqa/platform/providers/service.py#L161) · [service.py L487](../../src/agentqa/platform/providers/service.py#L487)

## UC-05 — Tạo biến thể và đánh giá phục hồi (Hình 3.14)

**Tác nhân**: Nhà nghiên cứu
**Tiền điều kiện**: Có bản kê hợp lệ, dữ liệu thử nghiệm và harness. Chọn slot có biến thể cùng chính sách cho phép phục hồi.
**Hậu điều kiện**: Slot có kết quả thực thi và điểm oracle độc lập. Nếu không thể chuẩn bị biến thể, slot ghi lý do bị chặn.

| Bước | Thông điệp trên biểu đồ | Diễn giải |
|---|---|---|
| 1 | `Nhà nghiên cứu` → `ExperimentCli` · `Chạy thực nghiệm có biến thể` | Nhà nghiên cứu chạy lệnh CLI thực nghiệm theo bản kê đã chốt. |
| 2 | `ExperimentCli` → `LiveExperiment` · `run_live_experiment(manifest, harness, oracle_module)` | CLI gọi luồng chạy thực nghiệm và truyền harness. |
| 3 | `LiveExperiment` → `ExperimentService` · `execute(workspace_id, principal_id, revision_id, slot_runner)` | Luồng thực nghiệm gọi dịch vụ với runner chạy thật. |
| 4 | `ExperimentService` → `LiveSlotRunner` · `run_slot(slot, arm_payload)` | Dịch vụ giao slot cho runner. |
| 5 | `LiveSlotRunner` → `VariantOperations` · `generate_variant(inputs)` | Runner tạo biến thể từ cấu hình của slot. |
| 6 | `VariantOperations` → `LiveSlotRunner` · `VariantOutcome` | Trả trạng thái biến thể và bản kê biến đổi. |
| 7 | `LiveSlotRunner` → `LiveResearchHarness` · `run_case(case_revision_id, environment_revision_id, policy, ...)` | Runner áp biến thể hợp lệ rồi yêu cầu harness thực thi ca. |
| 8 | `LiveResearchHarness` → `ReplayExecution` · `run_replay(slot, policy)` | Vai trò replay minh họa đường thực thi từ harness qua worker và bộ điều phối tới `ReplayRunner`. |
| 9 | `ReplayExecution` → `Healer` · `recover(descriptor, scene, context)` | Khi có bước cần phục hồi theo chính sách, replay gọi healer. |
| 10 | `Healer` → `ReplayExecution` · `HealDecision` | Healer trả quyết định kèm `HealingRecord`; replay dùng quyết định để tiếp tục hoặc từ chối phục hồi. |
| 11 | `ReplayExecution` → `LiveResearchHarness` · `Bằng chứng lượt replay` | Đường thực thi trả kết quả đã ghi cho harness. |
| 12 | `LiveResearchHarness` → `LiveSlotRunner` · `LiveCaseRun` | Harness trả mã lượt và dữ liệu thực thi. |
| 13 | `LiveSlotRunner` → `LiveResearchHarness` · `score_run(run_id, oracle)` | Runner chuyển mã lượt và oracle cho harness sau khi thực thi. |
| 14 | `LiveResearchHarness` → `EvaluationService` · `evaluate_run(workspace_id, principal_id, run_id, oracle)` | Harness gọi dịch vụ đánh giá độc lập. |
| 15 | `EvaluationService` → `LiveResearchHarness` · `Kết quả đánh giá` | Trả kết quả oracle và số liệu đánh giá. |
| 16 | `LiveResearchHarness` → `LiveSlotRunner` · `Kết quả oracle` | Harness trả lại dữ liệu đánh giá cho runner. |
| 17 | `LiveSlotRunner` → `ExperimentService` · `Kết quả slot` | Dịch vụ nhận dữ liệu slot để lưu và tổng hợp. |
| 18 | `ExperimentService` → `LiveExperiment` · `Tổng hợp attempt` | Luồng thực nghiệm nhận summary, truy vấn kết quả rồi tạo gói. |
| 19 | `LiveExperiment` → `ExperimentCli` · `Kết quả chạy và đường dẫn gói` | Trả kết quả cho CLI. |
| 20 | `ExperimentCli` → `Nhà nghiên cứu` · `Hiển thị kết quả thực nghiệm` | CLI in thông tin thực nghiệm và dữ liệu đối chiếu. |

**Điều kiện trên hình**

- Bước 9–10 · Bước cần phục hồi theo chính sách.

**Ngoại lệ và phạm vi**

- Nếu biến thể không hợp lệ ở bước 6, runner trả `blocked` và lý do ở bước 17, bỏ qua chạy và chấm. Nếu không cần phục hồi, bỏ qua bước 9–10. Nếu oracle không thể chấm, kết quả ghi trạng thái không chấm được theo luồng đang có.
- `ReplayExecution.run_replay` là thao tác của vai trò thiết kế trong Hình 3.13. Hiện thực đi qua worker, coordinator và `ReplayRunner.run()`.

Mã đối chiếu: [__init__.py L486](../../src/agentqa/platform/cli/__init__.py#L486) · [live.py L242](../../src/agentqa/platform/experiments/live.py#L242) · [live.py L329](../../src/agentqa/platform/experiments/live.py#L329) · [live.py L610](../../src/agentqa/platform/calibration/live.py#L610) · [healer.py L130](../../src/agentqa/agent/healing/healer.py#L130)

## UC-06 — Chạy ma trận theo bản kê (Hình 3.16)

**Tác nhân**: Nhà nghiên cứu
**Tiền điều kiện**: Bản kê và revision tồn tại và hợp lệ. Người dùng có quyền gửi yêu cầu Web hoặc có môi trường chạy CLI với `--live`.
**Hậu điều kiện**: Dịch vụ lưu kết quả của từng slot và trả tổng hợp của attempt. Nhánh Web hiện báo slot bị chặn; nhánh CLI chạy slot qua harness khi đủ điều kiện.

| Bước | Thông điệp trên biểu đồ | Diễn giải |
|---|---|---|
| 1 | `Nhà nghiên cứu` → `ExperimentsPage` · `Chọn chạy ma trận trên Web` | Nhà nghiên cứu chọn revision trên trang thực nghiệm. |
| 2 | `ExperimentsPage` → `ExperimentApi` · `execute_revision(workspace_id, revision_id)` | Trang gửi yêu cầu chạy revision. |
| 3 | `ExperimentApi` → `ExperimentService` · `execute(..., WorkspaceSlotRunner)` | API tạo runner Web và chuyển cho dịch vụ. |
| 4 | `ExperimentService` → `ManifestCompiler` · `build_slots(manifest)` | Dịch vụ đọc manifest của revision rồi biên dịch danh sách slot. |
| 5 | `ManifestCompiler` → `ExperimentService` · `list[Slot]` | Bộ biên dịch trả danh sách slot cần xử lý. |
| 6 | `ExperimentService` → `WorkspaceSlotRunner` · `run_slot(slot, arm_payload)` | Dịch vụ giao mỗi slot cho runner Web. |
| 7 | `WorkspaceSlotRunner` → `ExperimentService` · `blocked và lý do` | Runner Web trả trạng thái bị chặn, dịch vụ lưu kết quả theo attempt. |
| 8 | `ExperimentService` → `ExperimentApi` · `Tổng hợp attempt` | Dịch vụ tổng hợp số slot và trạng thái bị chặn hoặc lỗi. |
| 9 | `ExperimentApi` → `ExperimentsPage` · `ExecuteResponse` | API trả bộ đếm trạng thái cho trang. |
| 10 | `ExperimentsPage` → `Nhà nghiên cứu` · `Hiển thị trạng thái ma trận` | Trang cập nhật tổng hợp, gồm số slot bị chặn. |
| 11 | `Nhà nghiên cứu` → `ExperimentCli` · `Chạy CLI experiment execute --live` | Nhà nghiên cứu gọi CLI với bản kê thực nghiệm. |
| 12 | `ExperimentCli` → `LiveExperiment` · `run_live_experiment(manifest, harness, oracle_module)` | CLI khởi tạo harness và chạy theo bản kê. |
| 13 | `LiveExperiment` → `ExperimentService` · `execute(..., LiveSlotRunner)` | Luồng CLI tạo runner chạy thật, lưu revision và yêu cầu dịch vụ thực thi. |
| 14 | `ExperimentService` → `ManifestCompiler` · `build_slots(manifest)` | Dịch vụ biên dịch danh sách slot từ cùng cấu trúc manifest. |
| 15 | `ManifestCompiler` → `ExperimentService` · `list[Slot]` | Bộ biên dịch trả các slot theo cấu hình. |
| 16 | `ExperimentService` → `LiveSlotRunner` · `run_slot(slot, arm_payload)` | Dịch vụ giao mỗi slot cho LiveSlotRunner. |
| 17 | `LiveSlotRunner` → `ExperimentService` · `Kết quả slot` | Runner thực thi khi đủ điều kiện; dịch vụ lưu kết quả và lý do theo attempt. |
| 18 | `ExperimentService` → `LiveExperiment` · `Tổng hợp attempt` | Luồng CLI nhận kết quả tổng hợp, đọc kết quả chi tiết rồi xuất gói. |
| 19 | `LiveExperiment` → `ExperimentCli` · `Kết quả thực nghiệm và gói` | Trả dữ liệu cho CLI. |
| 20 | `ExperimentCli` → `Nhà nghiên cứu` · `Hiển thị kết quả CLI` | CLI in tóm tắt thực nghiệm. |

**Điều kiện trên hình**

- Bước 1–20 · Chạy từ Web / Chạy CLI với --live (nhánh thứ hai từ bước 11).
- Bước 6–7 · Với từng slot của Web.
- Bước 16–17 · Với từng slot của CLI.

**Ngoại lệ và phạm vi**

- Nếu revision không tồn tại, API trả `404`. Nếu thiếu quyền hoặc bản kê không hợp lệ, yêu cầu dừng. CLI thiếu `--live` dừng trước khi khởi động harness.
- Hai nhánh là hai điểm vào độc lập. Vai trò `SlotRunner` trong biểu đồ lớp được thực hiện bởi runner cụ thể tương ứng.

Mã đối chiếu: [experiments.py L86](../../src/agentqa/platform/api/experiments.py#L86) · [experiments.py L249](../../src/agentqa/platform/api/experiments.py#L249) · [runner.py L139](../../src/agentqa/platform/experiments/runner.py#L139) · [live.py L402](../../src/agentqa/platform/experiments/live.py#L402) · [__init__.py L486](../../src/agentqa/platform/cli/__init__.py#L486)

## UC-07 — Đối chiếu và tính lại kết quả (Hình 3.18)

**Tác nhân**: Nhà nghiên cứu
**Tiền điều kiện**: Nhánh Web cần hai mã lượt có quyền đọc trong workspace. Nhánh CLI cần đường dẫn đến gói đã xuất có đủ tệp bắt buộc.
**Hậu điều kiện**: Nhánh Web hiển thị kết quả đối chiếu hai lượt. CLI in kết quả tính lại và các sai khác với gói đã lưu.

| Bước | Thông điệp trên biểu đồ | Diễn giải |
|---|---|---|
| 1 | `Nhà nghiên cứu` → `ComparePage` · `Chọn hai lượt để đối chiếu` | Nhà nghiên cứu chọn hai mã lượt trên trang so sánh. |
| 2 | `ComparePage` → `RunComparisonApi` · `compare_runs(workspace_id, run_id, against)` | Trang gửi yêu cầu đọc đối chiếu hai lượt. |
| 3 | `RunComparisonApi` → `ComparisonService` · `compare(workspace_id, principal_id, run_a, run_b)` | API xác thực quyền và chuyển yêu cầu cho dịch vụ. |
| 4 | `ComparisonService` → `RunReadModel` · `run_comparison(workspace_id, principal_id, run_a, run_b)` | Dịch vụ yêu cầu read model đối chiếu. |
| 5 | `RunReadModel` → `RunReadModel` · `run_detail(run_a)` | Read model đọc chi tiết lượt thứ nhất. |
| 6 | `RunReadModel` → `RunReadModel` · `run_detail(run_b)` | Read model đọc chi tiết lượt thứ hai. |
| 7 | `RunReadModel` → `ComparisonService` · `Dữ liệu đối chiếu` | Read model trả kết quả để dịch vụ bổ sung ngữ cảnh thực nghiệm. |
| 8 | `ComparisonService` → `RunComparisonApi` · `Kết quả so sánh` | Dịch vụ trả kết quả gồm thông tin hai lượt. |
| 9 | `RunComparisonApi` → `ComparePage` · `ComparisonResponse` | API trả dữ liệu so sánh. |
| 10 | `ComparePage` → `Nhà nghiên cứu` · `Hiển thị bảng đối chiếu` | Giao diện hiển thị khác biệt giữa hai lượt. |
| 11 | `Nhà nghiên cứu` → `BundleCli` · `Nhập experiment recompute và đường dẫn gói` | Nhà nghiên cứu gọi lệnh tính lại ngoại tuyến. |
| 12 | `BundleCli` → `BundleExports` · `recompute(root)` | CLI chuyển đường dẫn gói cho bộ xuất và tính lại. |
| 13 | `BundleExports` → `BundleExports` · `load_bundle(root)` | Bộ tính lại nạp tệp của gói, đọc manifest và chuyển các dòng `slots.jsonl` thành `list[dict]`. |
| 14 | `BundleExports` → `ExperimentAnalysis` · `compute_analysis(manifest, slots)` | Bộ tính lại chuyển manifest và dữ liệu slot cho hàm thống kê. |
| 15 | `ExperimentAnalysis` → `BundleExports` · `Chỉ số tính lại` | Hàm phân tích trả các chỉ số mới. |
| 16 | `BundleExports` → `BundleCli` · `Kết quả tính lại và sai khác` | Bộ tính lại so sánh với số liệu lưu trong gói. |
| 17 | `BundleCli` → `Nhà nghiên cứu` · `In kết quả đối chiếu` | CLI in trạng thái khớp và các sai khác nếu có. |

**Điều kiện trên hình**

- Bước 1–17 · So sánh trên Web / Tính lại gói qua CLI (nhánh thứ hai từ bước 11).

**Ngoại lệ và phạm vi**

- Nếu một lượt không tồn tại hoặc không có quyền đọc, API báo lỗi và không hiển thị kết quả so sánh. Nếu gói thiếu tệp hoặc dữ liệu không hợp lệ, CLI báo lỗi.
- `Slot` của bộ biên dịch không tham gia nhánh CLI ở hình này. Dữ liệu đầu vào của `compute_analysis` là danh sách bản ghi dạng `dict`.

Mã đối chiếu: [ComparePage.tsx L36](../../apps/web/src/features/compare/ComparePage.tsx#L36) · [service.py L20](../../src/agentqa/platform/comparison/service.py#L20) · [read_models.py L442](../../src/agentqa/platform/runs/read_models.py#L442) · [exports.py L118](../../src/agentqa/platform/experiments/exports.py#L118) · [analysis.py L269](../../src/agentqa/platform/experiments/analysis.py#L269)

