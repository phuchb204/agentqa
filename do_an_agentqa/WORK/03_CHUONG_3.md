# CHƯƠNG 3. PHÂN TÍCH VÀ THIẾT KẾ HỆ THỐNG

Chương này trình bày yêu cầu, mô hình phân tích, mô hình thiết kế và kết quả triển khai AgentQA. Bảy ca sử dụng được mô tả bằng kịch bản và biểu đồ lớp, hoạt động; ba mô-đun UC-02, UC-04, UC-05 được trình bày thêm bằng ca sử dụng chi tiết, trạng thái, giao tiếp và tuần tự thiết kế. Số liệu thực nghiệm và ảnh chụp giao diện tập trung ở mục 3.5. Các mô hình được xây dựng theo quy trình trong tài liệu môn học [34].

## 3.1. Phân tích yêu cầu

### 3.1.1. Yêu cầu chức năng

Yêu cầu chức năng của nền tảng rút ra từ đặc tả sản phẩm (51 FR, `docs/specs/product-spec.md` §5–§14). Bảng 3.1 gom 51 yêu cầu thành 10 nhóm theo hành trình người dùng; cột cuối truy vết về mục đặc tả để kiểm tra đầy đủ.

[[TABLE]]
caption: Bảng 3.1. Yêu cầu chức năng của nền tảng AgentQA (gom nhóm từ 51 FR)
source: Nhóm thực hiện (theo docs/specs/product-spec.md)
| Nhóm | Nội dung | Truy vết spec |
|---|---|---|
| Tác giả ca kiểm thử | Mô tả ca bằng ngôn ngữ tự nhiên, khám phá từ URL, quản trị revision ca, khai báo dữ liệu và điều kiện kiểm chứng | §5 |
| Engine thực thi | Ba chế độ chạy (agent, replay, tĩnh), không gian hành động gồm điều hướng/nhấn/nhập/kết thúc, xử lý tab/frame/tải tệp | §6 |
| Quan sát và chính sách | Ba chế độ quan sát, hai chính sách LLM thuần và cascade Jev–LLM, route OpenCode và Command Code | §7 |
| Replay và phục hồi | Phát hiện mismatch, đề xuất ứng viên, kiểm tra trước khi tiếp tục, ghi vết phục hồi, phân biệt phục hồi với sửa ca | §8 |
| Kiểm chứng và kết luận | Assertion thực thi bằng mã, ba chiều kết quả (nghiệp vụ/trạng thái/bằng chứng), gate profile strict | §9 |
| Giao diện sản phẩm | Quản trị workspace, yêu cầu, bộ ca, lượt chạy, thí nghiệm; theo dõi trực tiếp và so sánh | §10 |
| Điều phối và vòng đời run | Xếp hàng, lease/fence, thử lại, hủy, song song, cách ly crash giữa các tiến trình | §11 |
| Trace và kế toán | Dữ liệu bắt buộc mỗi bước, vật chứng, usage và chi phí theo từng lượt gọi mô hình | §12 |
| Hệ thực nghiệm | Manifest versioned, ma trận bắt buộc RQ1–RQ3, định nghĩa chỉ số trước khi chạy, recompute | §13 |
| CLI, API và CI | Submit run, truy vấn trạng thái/kết quả, workflow CI, callback có chữ ký | §14 |
[[/TABLE]]

### 3.1.2. Yêu cầu phi chức năng

Bảng 3.2 tóm tắt 12 yêu cầu phi chức năng. Hai điểm nhấn là tái lập (mọi kết luận truy được về cấu hình, phiên bản và dữ liệu gốc) và trung thực chi phí (chi phí chưa biết giữ trạng thái thiếu dữ liệu, không suy ra bằng không từ gói miễn phí).

[[TABLE]]
caption: Bảng 3.2. Yêu cầu phi chức năng của nền tảng AgentQA
source: Nhóm thực hiện (theo docs/specs/product-spec.md §15)
| Mã | Yêu cầu | Tiêu chí nghiệm thu |
|---|---|---|
| NFR-01 | Tái lập thí nghiệm | Chạy lại manifest cho bundle khớp digest |
| NFR-02 | Ghi vết đầy đủ | Mọi bước và lượt gọi mô hình đều có receipt |
| NFR-03 | Fail-closed | Bất định chuyển dự phòng, không hành động liều |
| NFR-04 | Cách ly lỗi | Crash worker không mất run đã commit |
| NFR-05 | Bảo mật bí mật | Secret không vào prompt/trace/báo cáo |
| NFR-06 | Kiểm soát tài nguyên | Ngân sách theo profile, cắt giảm có ghi nhận |
| NFR-07 | Trung thực chi phí | Thiếu dữ liệu giá thì báo thiếu, không báo không |
| NFR-08 | Hiệu năng điều phối | Mở rộng worker độc lập, hàng đợi không nghẽn API |
| NFR-09 | Khả dụng giao diện | Web theo dõi trực tiếp, so sánh và báo cáo |
| NFR-10 | Tương thích môi trường | Chạy trên Windows và Linux, không yêu cầu GPU |
| NFR-11 | Kiểm thử tự động | Test offline bằng fake/stub, tách live conformance |
| NFR-12 | Mở rộng có kiểm soát | Thêm provider/benchmark bằng thay đổi có version |
[[/TABLE]]

### 3.1.3. Tác nhân và ca sử dụng

Nền tảng phục vụ người kiểm thử và kỹ sư nền tảng/nhà nghiên cứu. Kỹ sư có thể thực hiện các chức năng của người kiểm thử và có thêm quyền cấu hình, đánh giá biến thể, quản trị thí nghiệm. Ứng dụng benchmark và provider mô hình là hai hệ thống ngoài tương tác với nền tảng. Cơ sở dữ liệu và kho vật chứng thuộc phạm vi AgentQA, không được xem là tác nhân ngoài. Hình 3.1 và Bảng 3.3 mô tả bảy ca sử dụng chính cùng người phụ trách.

[[FIG]]
path: diagrams/week9/h3_1_usecase.png
caption: Hình 3.1. Sơ đồ ca sử dụng của nền tảng AgentQA
source: Nhóm thực hiện
[[/FIG]]

[[TABLE]]
caption: Bảng 3.3. Tác nhân và ca sử dụng chính
source: Nhóm thực hiện
widths: 1.6,5.4,5.0,4.0
| Mã | Ca sử dụng | Tác nhân | Người phụ trách |
|---|---|---|---|
| UC-01 | Mô tả ca bằng ngôn ngữ tự nhiên, quản trị revision của ca | Người kiểm thử | Hoàng Bình Minh |
| UC-02 | Chạy ca và đọc kết luận kèm bằng chứng | Người kiểm thử; ứng dụng benchmark; provider mô hình | Hoàng Bảo Phúc |
| UC-03 | Xem bản ghi từng bước, bằng chứng và vật chứng | Người kiểm thử | Đậu Ngọc Nghĩa |
| UC-04 | Cấu hình chính sách quyết định và chế độ quan sát | Kỹ sư/nhà nghiên cứu | Hoàng Bảo Phúc |
| UC-05 | Sinh biến thể giao diện và đánh giá phục hồi | Kỹ sư/nhà nghiên cứu; ứng dụng benchmark | Đậu Ngọc Nghĩa |
| UC-06 | Chạy ma trận thí nghiệm theo manifest | Kỹ sư/nhà nghiên cứu | Hoàng Bình Minh |
| UC-07 | Phân tích kết quả và recompute bundle | Kỹ sư/nhà nghiên cứu | Hoàng Bình Minh |
[[/TABLE]]

## 3.2. Thiết kế tổng thể

### 3.2.1. Kiến trúc triển khai

Hệ thống tổ chức theo modular monolith: các tiến trình API, worker, browser supervisor, scheduler và evaluator tách riêng để cách ly crash, dùng chung Contracts và database nhưng trình duyệt và mô hình không chạy trong request HTTP. PostgreSQL là nguồn sự thật cho revision, quyền, run, queue và ledger; vật chứng lớn lưu ở artifact store riêng. Frontend React dùng API và event stream; CLI là client của cùng API. Hình 3.2 mô tả rút gọn các khối giao diện, API, worker và lưu trữ. Liên hệ API–worker là điều phối qua hàng đợi bền hóa, không phải thực thi trình duyệt ngay trong request HTTP.

[[FIG]]
path: diagrams/week9/h3_2_architecture.png
caption: Hình 3.2. Kiến trúc tổng thể nền tảng AgentQA
source: Nhóm thực hiện (theo docs/architecture.md)
[[/FIG]]

Hình 3.2a là giả định bố trí triển khai rút gọn: máy phát triển chứa mã nguồn, máy chủ ứng dụng chứa API và worker, máy CSDL chứa PostgreSQL. Các vai trò có thể cùng chạy trên một máy ở môi trường phát triển; hình không khẳng định hệ thống đã được triển khai trên ba máy vật lý riêng.

[[FIG]]
path: diagrams/week9/h3_80_deploy.png
caption: Hình 3.2a. Sơ đồ triển khai nền tảng AgentQA
source: Nhóm thực hiện
[[/FIG]]

Luồng một lần chạy đi qua năm lớp theo đúng thứ tự trách nhiệm. RunService nhận đặc tả run và bền hóa; RunWorker claim job khỏi hàng đợi có lease; AgentRunner thực hiện vòng lặp quan sát – quyết định – hành động; Verifier chạy assertion độc lập rồi Gate áp cổng quyết định; TraceStore bền hóa bản ghi và vật chứng. Quy tắc phụ thuộc: Agent không nhập Verify; cả hai chỉ phụ thuộc Contracts và port; Platform cung cấp implementation và mock qua composition.

### 3.2.2. Biểu đồ lớp tổng thể

Hình 3.3 là mô hình dữ liệu khái niệm dùng chung: TestCase có các Revision; Run tham chiếu Revision bất biến, có bản ghi RunTrace, Evidence và HealingRecord; Manifest tổ chức thí nghiệm, Bundle lưu dữ liệu xuất. Các lớp giao diện và xử lý xuất hiện trong từng biểu đồ mô-đun ở mục 3.3; chúng không nhất thiết thuộc biểu đồ thực thể tổng thể.

[[FIG]]
path: diagrams/week9/h3_3_class_overall.png
caption: Hình 3.3. Biểu đồ lớp tổng thể nền tảng AgentQA
source: Nhóm thực hiện
[[/FIG]]

Hình 3.3a bổ sung định danh UUID và kiểu dữ liệu cho mô hình thực thể. Composition chỉ dùng khi thành phần phụ thuộc vòng đời của đối tượng chứa; những tham chiếu độc lập giữ association. Hình 3.3b là lược đồ CSDL thiết kế rút gọn cho một ca trong một lượt chạy; suite và execution chi tiết nằm ngoài view. Đây không phải toàn bộ lược đồ triển khai: tblTestCase → tblRevision → tblRun; tblRun liên kết tblRunTrace và tblHealing. Khóa ngoại có kiểu UUID và chỉ rõ quan hệ một–nhiều; các bảng triển khai thực tế được quản lý bằng SQLAlchemy và Alembic [35].

[[FIG]]
path: diagrams/week9/h3_50_class_design.png
caption: Hình 3.3a. Biểu đồ lớp thực thể pha thiết kế
source: Nhóm thực hiện
[[/FIG]]

[[FIG]]
path: diagrams/week9/h3_51_erd.png
caption: Hình 3.3b. Sơ đồ CSDL nền tảng AgentQA
source: Nhóm thực hiện
[[/FIG]]

### 3.2.3. Hợp đồng dữ liệu và port dùng chung

Hợp đồng dữ liệu là tiếp giáp giữa các lớp: mọi dữ liệu trao đổi đều là mô hình Pydantic v2 versioned, validation tập trung, wire JSON và JSON Schema sinh từ cùng nguồn. Bảng 3.4 tóm tắt các hợp đồng và port chính; port tách interface khỏi implementation để thay thế thành phần và mock khi kiểm thử offline.

[[TABLE]]
caption: Bảng 3.4. Hợp đồng dữ liệu và port dùng chung
source: Nhóm thực hiện (theo docs/design/contracts-and-dsl.md)
| Hợp đồng/Port | Vai trò |
|---|---|
| TestCase, ObservationSnapshot, Action, StepResult | Đầu vào, quan sát, hành động và kết quả từng bước |
| AssertionSpec, Evidence, Verdict, GateDecision | Kiểm chứng, bằng chứng và cổng quyết định |
| RunSnapshot, RunResult, RunTrace | Trạng thái, kết quả và bản ghi đầy đủ một lần chạy |
| HealingRecord, CalibrationReceipt, CallReceipt | Ghi vết phục hồi, hiệu chuẩn và từng lượt gọi mô hình |
| BrowserReadPort / BrowserActionPort | Đọc trạng thái và điều phối hành động trên trình duyệt |
| IdentityPort | Giải quyết danh tính phần tử và ứng viên thay thế |
| VerificationPort | Đánh giá checkpoint, kết luận verdict, áp gate |
| GenerativeModelPort / DecisionModelPort | Gọi LLM sinh và Jev quyết định theo schema |
| EventSink / CallLedgerPort, ArtifactPort, FixturePort, ClockPort / BudgetPort | Sự kiện, ledger gọi, vật chứng, fixture và ngân sách |
[[/TABLE]]

### 3.2.4. Vòng đời một lần chạy và cấu hình

Trong mã triển khai, RunService.submit(request: SubmitRequest) trả SubmitOutcome sau khi giao dịch tiếp nhận được hoàn tất; RunWorker.run_once() trả WorkerSummary hoặc None nếu không có việc, còn run_until_idle(max_jobs: int = 10) trả danh sách WorkerSummary [35]. Trạng thái thực thi ExecutionStatus, kết luận Verdict và GateResult là ba chiều riêng biệt: succeeded không đồng nghĩa với gate passed. Hình 3.4 mô tả các chuyển trạng thái chính; các trạng thái cuối gồm succeeded, failed, error, inconclusive, cancelled và skipped. Kiểm chứng và áp gate thuộc quá trình hoàn tất; chúng không phải các giá trị trạng thái leased/verifying trong enum ExecutionStatus.

[[FIG]]
path: diagrams/week9/h3_10_state_run.png
caption: Hình 3.4. Sơ đồ trạng thái vòng đời một lần chạy (mô tả vòng đời thực thể Run)
source: Nhóm thực hiện
[[/FIG]]

[[TABLE]]
caption: Bảng 3.5. Các biến môi trường cấu hình chính
source: Nhóm thực hiện (theo .env.example và kho mã)
| Biến | Vai trò |
|---|---|
| AGENTQA_LLM_API_KEY / AGENTQA_LLM_BASE_URL / AGENTQA_LLM_MODEL | Route LLM (mặc định OpenCode Go `deepseek-v4.1-flash`) |
| AGENTQA_JEV_API_KEY / AGENTQA_JEV_BASE_URL / AGENTQA_JEV_MODEL | Route Jev (mặc định OpenCode Zen `jev-1.13-free`) |
| AGENTQA_CMD_API_KEY / AGENTQA_CMD_BASE_URL / AGENTQA_CMD_CHAT_MODEL / AGENTQA_CMD_DECISION_MODEL | Cặp route dự phòng Command Code |
| AGENTQA_DATABASE_DSN (+ DSN theo role API/worker/supervisor/evaluator) | Kết nối PostgreSQL 18 |
| AGENTQA_POLICY / AGENTQA_OBSERVATION_MODE | Chính sách và chế độ quan sát mặc định |
[[/TABLE]]

## 3.3. Phân tích và thiết kế theo từng ca sử dụng

Mỗi ca dưới đây gồm tiền/hậu điều kiện, kịch bản chuẩn, ngoại lệ, lớp phân tích và hoạt động. Các lớp GD, DAO và phương thức tiếng Việt là giả định thiết kế nhằm phân bổ trách nhiệm theo giáo trình; chúng không khẳng định có lớp Python cùng tên. Những tên đã kiểm chứng trực tiếp trong mã gồm RunService.submit, RunWorker.run_once, AgentRunner.run và IdentityPort.resolve/rank [35]. Các view lớp trong cùng mô-đun dùng chung chữ ký; lời gọi trong sơ đồ tương tác phải trùng phương thức của lớp nhận. Kiểu tham số và kiểu trả về được ghi đầy đủ, kể cả None khi không trả dữ liệu.



Các tham số dạng đối tượng gom các trường liên quan; ký hiệu [] là danh sách, UUID là định danh và None là không trả dữ liệu. SubmitRequest trong mã bao gồm workspace_id, principal_id, actor, idempotency_key; danh sách case_revision_ids hoặc suite_revision_id; environment_revision_id, policy, observation_mode, budgets, cache_profile, gate_profile và provided_capabilities. SubmitOutcome trả run_id, snapshot_digest, created, blocked, blocked_reasons, planned_executions và status [35]. Các kiểu dưới đây là hợp đồng mô hình thiết kế cho những mô-đun còn lại.

[[TABLE]]
caption: Bảng 3.5a. Hợp đồng đầu vào và đầu ra trong mô hình thiết kế
| Kiểu | Các trường hoặc ý nghĩa |
|---|---|
| CaseContent / ValidationResult | Nội dung DSL của ca; kết quả kiểm tra gồm valid và danh sách errors |
| PolicyConfig | profileId, routeId, confidenceMin, pMaxMin, marginMin, observationMode |
| MutationRequest / Mutation | app, operator, seed; biến thể trả về có id và groundTruth |
| HealingRequest / HealingResult | mutationId, runId, descriptor, contextKey; kết quả có status, candidate, guardChecks, postcondition, evidence |
| GateInput / GateResult | profile, verdict, healed, healingAllowed; kết quả passed, refused hoặc error |
| Bundle / Metrics | Dữ liệu slot, manifest và digest; chỉ số sản phẩm/oracle, số lượng mẫu, usage và so sánh |
[[/TABLE]]

### 3.3.1. UC-01. Tác giả ca và quản trị revision

Kịch bản chuẩn (tiền: đã đăng nhập; hậu: revision bất biến được promote): 1) Mở giao diện soạn ca; 2) Nhập mô tả tự nhiên; 3) Sinh nháp theo DSL, kiểm tra schema; 4) Lưu draft; 5) Promote. Ngoại lệ: schema lỗi → báo lỗi, không promote; trùng revision → giữ bản cũ.

Lớp (Hình 3.5): GDChinh mở GDSoanCa; Validator.kiemTra(content: CaseContent): ValidationResult kiểm tra dữ liệu. Revision.luu(content: CaseContent): Revision lưu bản nháp và Revision.promote(id: UUID): Revision chuyển bản hợp lệ sang ready. Kiểm tra và promote là hai bước riêng.

Hoạt động (Hình 3.6): Mở giao diện → Nhập → Kiểm tra → Lưu → Kết thúc. Điều kiện rẽ nhánh: hợp lệ / lỗi.

[[FIG]]
path: diagrams/week9/h3_uc01_class.png
caption: Hình 3.5. Biểu đồ lớp chức năng tác giả ca (UC-01)
source: Nhóm thực hiện
[[/FIG]]

[[FIG]]
path: diagrams/week9/h3_uc01_act.png
caption: Hình 3.6. Sơ đồ hoạt động UC-01 (luồng xử lý chức năng)
source: Nhóm thực hiện
[[/FIG]]

Minh chứng: bộ kiểm thử offline dùng fake/stub và giao diện Hình 3.19; số 158 file kiểm thử là thống kê tại mốc khảo sát mã nguồn ban đầu, không phải số ca kiểm thử hoặc minh chứng riêng cho UC-01.

### 3.3.2. UC-02. Chạy ca và đọc kết luận

Kịch bản chuẩn (tiền: revision ready và có quyền chạy; hậu: tiếp nhận run, sau đó có kết quả khi worker hoàn tất): 1) Nhập SubmitRequest; 2) RunService.submit(request) kiểm tra quyền, revision và tính lặp an toàn, rồi ghi snapshot/hàng đợi; 3) Trả SubmitOutcome với mã run, chưa phải verdict; 4) Worker nhận việc và thực thi; 5) Kiểm chứng độc lập, áp gate và lưu trace; 6) Người dùng đọc kết quả. Ngoại lệ: yêu cầu không hợp lệ hoặc xung đột khóa lặp → báo lỗi; thiếu tài nguyên → blocked; hết ngân sách → kết thúc theo kết quả thực thi và bằng chứng thực tế.

Lớp (Hình 3.7 và 3.7a): GDChayCa gọi RunService.submit(request: SubmitRequest): SubmitOutcome. RunWorker.run_once(): WorkerSummary hoặc None điều phối AgentRunner.run(): AgentRunOutcome; Verifier.danhGia(request: CheckpointRequest): AssertionResult[] kiểm tra assertion, Gate.apCong(input: GateInput): GateResult áp cổng và TraceStore.luu(trace: RunTrace): None lưu bản ghi. Các phương thức Verifier, Gate và TraceStore là hợp đồng mô hình thiết kế.

Hoạt động (Hình 3.8) phân biệt tiếp nhận với thực thi nền: submit → kiểm tra yêu cầu → worker điều phối vòng lặp agent → đánh giá assertion → áp gate → lưu trace. Nhánh yêu cầu bị từ chối kết thúc trước khi worker chạy. Trong triển khai, AgentRunner được gọi bên trong điều phối worker; hình diễn tả các trách nhiệm trong luồng, không phải worker gọi agent hai lần.

[[FIG]]
path: diagrams/week9/h3_uc02_class.png
caption: Hình 3.7. Biểu đồ lớp chức năng chạy ca (UC-02)
source: Nhóm thực hiện
[[/FIG]]

[[FIG]]
path: diagrams/week9/h3_uc02_verify_class.png
caption: Hình 3.7a. Các lớp kiểm chứng, áp gate và lưu trace của UC-02
source: Nhóm thực hiện
[[/FIG]]

[[FIG]]
path: diagrams/week9/h3_uc02_act.png
caption: Hình 3.8. Sơ đồ hoạt động UC-02 (luồng xử lý chức năng)
source: Nhóm thực hiện
[[/FIG]]

Chi tiết UC-02 (Hình 3.8a) phân rã chọn tham số, gửi yêu cầu và đọc kết luận. Hình 3.8b mô tả trạng thái giao diện của kịch bản, khác với enum thực thi ở Hình 3.4. Hình 3.8c thể hiện phương thức xử lý trong mô hình phân tích. Hình 3.8d–e minh họa riêng giao dịch tiếp nhận qua RunDAO: kiểm tra yêu cầu, gán dữ liệu cho Run, lưu run cùng việc xếp hàng trong một giao dịch rồi trả SubmitOutcome. Đây là giả định thiết kế DAO; trong mã, trách nhiệm giao dịch nằm ở RunService._submit_transaction. Lời gọi ganDuLieu(request) thực hiện trước phản hồi None; luu(run) thực hiện trước khi trả outcome. Worker và việc lấy verdict diễn ra sau giao dịch này, theo Hình 3.8.

[[FIG]]
path: diagrams/week9/h3_1b_uc02_detail.png
caption: Hình 3.8a. Sơ đồ ca sử dụng chi tiết UC-02
source: Nhóm thực hiện
[[/FIG]]

[[FIG]]
path: diagrams/week9/h3_20_state_uc02.png
caption: Hình 3.8b. Sơ đồ trạng thái UC-02
source: Nhóm thực hiện
[[/FIG]]

[[FIG]]
path: diagrams/week9/h3_30_comm_uc02.png
caption: Hình 3.8c. Sơ đồ giao tiếp phân tích UC-02
source: Nhóm thực hiện
[[/FIG]]

[[FIG]]
path: diagrams/week9/h3_60_classdes_uc02.png
caption: Hình 3.8d. Biểu đồ lớp thiết kế UC-02 (có DAO)
source: Nhóm thực hiện
[[/FIG]]

[[FIG]]
path: diagrams/week9/h3_70_seqdes_uc02.png
caption: Hình 3.8e. Sơ đồ tuần tự thiết kế UC-02
source: Nhóm thực hiện
[[/FIG]]

Đo bởi RQ1/RQ3 (chi tiết §3.5); ảnh kết luận Hình 3.20, 3.21.

### 3.3.3. UC-03. Xem bản ghi, bằng chứng và vật chứng

Kịch bản chuẩn (chỉ đọc): 1) Mở giao diện bản ghi; 2) Chọn run; 3) Nạp RunTrace + receipt; 4) Xem Evidence/Artifact. Ngoại lệ: thiếu vật chứng → đánh dấu thiếu, giữ kết luận cũ.

Lớp (Hình 3.9): GDBanGhi.xem(runId: UUID): RunTrace nạp bản ghi; Evidence.doc(ref: String): Evidence và ArtifactStore.docVatChung(ref: String): Bytes hoặc None phục vụ đọc bằng chứng. UC này chỉ đọc, không gọi hàm ghi vật chứng.

Hoạt động (Hình 3.10): Mở giao diện → Chọn run → Hiển thị → Xem vật chứng → Kết thúc.

[[FIG]]
path: diagrams/week9/h3_uc03_class.png
caption: Hình 3.9. Biểu đồ lớp chức năng xem bản ghi và vật chứng (UC-03)
source: Nhóm thực hiện
[[/FIG]]

[[FIG]]
path: diagrams/week9/h3_uc03_act.png
caption: Hình 3.10. Sơ đồ hoạt động UC-03 (luồng xử lý chức năng)
source: Nhóm thực hiện
[[/FIG]]

Minh chứng: oracle RQ2 đọc lại bằng chứng độc lập (§3.5.4); ảnh Hình 3.21.

### 3.3.4. UC-04. Cấu hình chính sách và chế độ quan sát

Kịch bản chuẩn: 1) Mở giao diện cấu hình; 2) Chọn profile (confidence 0,6; p_max 0,5; margin 0,2); 3) Chọn route (OpenCode/Command Code); 4) Lưu. Ngoại lệ: profile không tương thích → báo lỗi.

Lớp (Hình 3.11): GDCauHinh.luu(config: PolicyConfig): PolicyProfile nhận cấu hình; RouteModel.kiemTra(routeId: UUID): Boolean kiểm route; PolicyProfile.capNhat(config: PolicyConfig): None gán giá trị và kiemTra(): ValidationResult kiểm các ngưỡng trước lưu. Việc lưu cấu hình không kích hoạt AgentRunner.run().

Hoạt động (Hình 3.12): nhận cấu hình → kiểm route → cập nhật profile → kiểm các ngưỡng → lưu. Route hoặc profile không hợp lệ đều đi tới thông báo lỗi; chỉ nhánh hợp lệ mới gọi PolicyDAO.luu(profile): UUID.

[[FIG]]
path: diagrams/week9/h3_uc04_class.png
caption: Hình 3.11. Biểu đồ lớp chức năng cấu hình chính sách và quan sát (UC-04)
source: Nhóm thực hiện
[[/FIG]]

[[FIG]]
path: diagrams/week9/h3_uc04_act.png
caption: Hình 3.12. Sơ đồ hoạt động UC-04 (luồng xử lý chức năng)
source: Nhóm thực hiện
[[/FIG]]

Chi tiết UC-04 ở Hình 3.12a–c phân biệt chọn route, cập nhật và kiểm tra profile. Trong thiết kế Hình 3.12d–e, GDCauHinh gọi PolicyDAO.luuCauHinh(config: PolicyConfig): PolicyProfile; DAO gọi capNhat(config), rồi kiemTra() trên PolicyProfile. Với cấu hình hợp lệ, DAO thực hiện luu(profile: PolicyProfile): UUID trước khi trả profile. Nhánh lỗi trả thông báo và không lưu; hình tuần tự mô tả kịch bản chuẩn hợp lệ. Đọc getNguong(id) không được dùng thay thao tác lưu.

[[FIG]]
path: diagrams/week9/h3_1c_uc04_detail.png
caption: Hình 3.12a. Sơ đồ ca sử dụng chi tiết UC-04
source: Nhóm thực hiện
[[/FIG]]

[[FIG]]
path: diagrams/week9/h3_21_state_uc04.png
caption: Hình 3.12b. Sơ đồ trạng thái UC-04
source: Nhóm thực hiện
[[/FIG]]

[[FIG]]
path: diagrams/week9/h3_31_comm_uc04.png
caption: Hình 3.12c. Sơ đồ giao tiếp phân tích UC-04
source: Nhóm thực hiện
[[/FIG]]

[[FIG]]
path: diagrams/week9/h3_61_classdes_uc04.png
caption: Hình 3.12d. Biểu đồ lớp thiết kế UC-04 (có DAO)
source: Nhóm thực hiện
[[/FIG]]

[[FIG]]
path: diagrams/week9/h3_71_seqdes_uc04.png
caption: Hình 3.12e. Sơ đồ tuần tự thiết kế UC-04
source: Nhóm thực hiện
[[/FIG]]

Đo bởi RQ1 (hybrid 0,28 so với vision-first 0,24; chi tiết §3.5.3); ảnh Hình 3.22.

### 3.3.5. UC-05. Sinh biến thể và đánh giá phục hồi

Kịch bản chuẩn: 1) Chọn app + toán tử; 2) Sinh biến thể kèm ground truth; 3) Chạy ca (bật/tắt phục hồi); 4) Đề xuất ứng viên, chỉ phục hồi nếu an toàn; 5) Oracle chấm độc lập. Ngoại lệ: không có ứng viên an toàn → từ chối, inconclusive.

Lớp (Hình 3.13 và 3.13a): GDBienThe.sinh(request: MutationRequest): Mutation tạo biến thể có đáp án chuẩn. Healer.phucHoi(request: HealingRequest): HealingResult tổng hợp tìm ứng viên, kiểm tra an toàn và kết quả chạy; IdentityPort.resolve(descriptor: TargetDescriptor, context_key: String): CandidateProof[] và rank(candidates: CandidateProof[], descriptor: TargetDescriptor): CandidateProof[] là hợp đồng đã có trong mã. Oracle.kiemTra(trace: RunTrace, truth: OracleSpec): OracleResult chấm độc lập theo mô hình thiết kế.

Hoạt động (Hình 3.14): tạo biến thể → kiểm tra đầu vào → đánh giá phục hồi → oracle chấm → HealingDAO.ghiHeal(result) lưu kết quả. Healer chỉ chọn ứng viên khi các guard và hậu điều kiện đạt; HealingResult ghi rõ phục hồi hoặc từ chối. Từ chối là một kết quả hợp lệ của đánh giá, không tự chuyển thành pass.

[[FIG]]
path: diagrams/week9/h3_uc05_class.png
caption: Hình 3.13. Biểu đồ lớp chức năng sinh biến thể và đánh giá phục hồi (UC-05)
source: Nhóm thực hiện
[[/FIG]]

[[FIG]]
path: diagrams/week9/h3_uc05_eval_class.png
caption: Hình 3.13a. Các lớp đánh giá phục hồi và oracle của UC-05
source: Nhóm thực hiện
[[/FIG]]

[[FIG]]
path: diagrams/week9/h3_uc05_act.png
caption: Hình 3.14. Sơ đồ hoạt động UC-05 (luồng xử lý chức năng)
source: Nhóm thực hiện
[[/FIG]]

Chi tiết UC-05 (Hình 3.14a) gồm sinh biến thể, chạy đánh giá và chấm oracle bắt buộc. Hình 3.14b–c mô tả trạng thái và tương tác phân tích; Healer tạo result trước khi HealingRecord nhận dữ liệu. Hình 3.14d–e minh họa tiểu luồng lưu kết quả đã đánh giá: ghiHeal(result: HealingResult): UUID → ganDuLieu(result) → kiemTra(): ValidationResult → luu(record): UUID → trả id. Sơ đồ không dùng thao tác ghi thay cho quá trình sinh biến thể hay chạy phục hồi. Nhánh kiểm tra lỗi không ghi CSDL.

[[FIG]]
path: diagrams/week9/h3_1d_uc05_detail.png
caption: Hình 3.14a. Sơ đồ ca sử dụng chi tiết UC-05
source: Nhóm thực hiện
[[/FIG]]

[[FIG]]
path: diagrams/week9/h3_22_state_uc05.png
caption: Hình 3.14b. Sơ đồ trạng thái UC-05
source: Nhóm thực hiện
[[/FIG]]

[[FIG]]
path: diagrams/week9/h3_32_comm_uc05.png
caption: Hình 3.14c. Sơ đồ giao tiếp phân tích UC-05
source: Nhóm thực hiện
[[/FIG]]

[[FIG]]
path: diagrams/week9/h3_62_classdes_uc05.png
caption: Hình 3.14d. Biểu đồ lớp thiết kế UC-05 (có DAO)
source: Nhóm thực hiện
[[/FIG]]

[[FIG]]
path: diagrams/week9/h3_72_seqdes_uc05.png
caption: Hình 3.14e. Sơ đồ tuần tự thiết kế UC-05
source: Nhóm thực hiện
[[/FIG]]

Đo bởi RQ2 (mỗi nhánh có phục hồi: 5 đúng, 5 từ chối, 0 sai; chi tiết mục 3.5.4); ảnh Hình 3.23.

### 3.3.6. UC-06. Chạy ma trận thí nghiệm theo manifest

Kịch bản chuẩn: 1) Nạp manifest versioned; 2) Validate; 3) Lập slot theo manifest và seed; 4) Chạy từng slot; 5) Bundle + digest. Ngoại lệ: slot lỗi hạ tầng → ghi blocked/error đúng trạng thái, công bố riêng mẫu số; không loại bỏ âm thầm.

Lớp (Hình 3.15): Manifest.kiemTra(): ValidationResult kiểm đặc tả; Scheduler.lapLich(manifest: Manifest): Slot[] lập ma trận; MatrixRun.chay(manifest: Manifest): Bundle thực hiện các slot và thu bundle. Các phương thức này là hợp đồng phân tích của chức năng thí nghiệm.

Hoạt động (Hình 3.16): Mở giao diện → Nạp → Chạy các arm → Thu bundle → Kết thúc.

[[FIG]]
path: diagrams/week9/h3_uc06_class.png
caption: Hình 3.15. Biểu đồ lớp chức năng chạy ma trận thí nghiệm (UC-06)
source: Nhóm thực hiện
[[/FIG]]

[[FIG]]
path: diagrams/week9/h3_uc06_act.png
caption: Hình 3.16. Sơ đồ hoạt động UC-06 (luồng xử lý chức năng)
source: Nhóm thực hiện
[[/FIG]]

Vận hành RQ3 (50 slot, 181 calls; chi tiết §3.5.5); ảnh Hình 3.24.

### 3.3.7. UC-07. Phân tích kết quả và recompute bundle

Kịch bản chuẩn: 1) Chọn bundle; 2) Kiểm tra digest; 3) Tính lại chỉ số, ghép cặp + Holm; 4) So với số công bố. Ngoại lệ: lệch số → cảnh báo, giữ số gốc.

Lớp (Hình 3.17): Bundle.kiemTraDigest(): Boolean kiểm tính toàn vẹn; Scoring.tinhDiem(bundle: Bundle): Metrics tính lại chỉ số; Oracle.kiemTra(trace: RunTrace, truth: OracleSpec): OracleResult kiểm kết quả nghiệp vụ. Đầu ra so sánh phải giữ riêng chỉ số sản phẩm và oracle.

Hoạt động (Hình 3.18): nhận bundle → kiểm digest → Scoring.tinhDiem(bundle) tính lại chỉ số → GDPhanTich.soSanh(old: Metrics, new: Metrics): Comparison đối chiếu với kết quả lưu. Digest sai kết thúc ở nhánh báo lỗi.

[[FIG]]
path: diagrams/week9/h3_uc07_class.png
caption: Hình 3.17. Biểu đồ lớp chức năng phân tích và recompute bundle (UC-07)
source: Nhóm thực hiện
[[/FIG]]

[[FIG]]
path: diagrams/week9/h3_uc07_act.png
caption: Hình 3.18. Sơ đồ hoạt động UC-07 (luồng xử lý chức năng)
source: Nhóm thực hiện
[[/FIG]]

Các số liệu ở mục 3.5 được đối chiếu với metrics.json và slot-summary.json của bundle được nêu ở tài liệu tham khảo [36]; ảnh Hình 3.25 minh họa màn hình so sánh. Đối chiếu file lưu không thay thế một lượt chạy live mới.

## 3.4. Triển khai

Môi trường phát triển dùng Python 3.13 với uv, Node/pnpm cho web, Playwright quản trị Chromium, chạy được trên Windows và Linux, không yêu cầu GPU. Backend FastAPI tổ chức theo module agent/contracts/models/platform/verify; frontend React 19 với TanStack, Radix, Monaco và ECharts; CLI là client của cùng API nên mọi thao tác tay đều chạy lại được bằng script. Bảng 3.6 liệt kê tham số chạy và mã thoát của CLI.

[[TABLE]]
caption: Bảng 3.6. Tham số chạy và mã thoát
source: Nhóm thực hiện (theo mã nguồn CLI)
| Tham số/Mã | Ý nghĩa |
|---|---|
| `--manifest` | Manifest thí nghiệm versioned (bắt buộc cho run thực nghiệm) |
| `--mode agent\|replay\|static` | Chế độ chạy |
| `--policy llm\|jev-cascade` | Chính sách quyết định |
| `--observation semantic\|hybrid\|vision-first` | Chế độ quan sát |
| `--gate-profile strict` | Profile cổng quyết định cho run live |
| Mã 0 / 1 / 2 | Đạt / không đạt / lỗi hạ tầng |
[[/TABLE]]



Chất lượng mã kiểm soát bằng pytest chạy offline với fake/stub (158 file kiểm thử tại mốc khảo sát ban đầu), ruff, import-linter cưỡng chế ranh giới module và GitHub Actions trên mỗi thay đổi. Thí nghiệm live tách riêng, có cấu hình, đo chi phí và lưu bằng chứng; test tự động không gọi API thật.

## 3.5. Thực nghiệm và kết quả

### 3.5.1. Phương pháp, môi trường và protocol

Thí nghiệm chạy theo manifest versioned, bundle có digest, recompute đối chiếu được; cấu hình và chỉ số chốt trước khi chạy; lặp và so sánh cặp trên cùng ca; trình bày phân bố và bất định, không chỉ số trung bình. Đối tượng kiểm thử gồm ba benchmark app `taskboard`, `shopflow` và `canvasdesk` do nhóm vận hành, thay cho demo login/todo của bản đầu; mỗi app có fixture reset được, dữ liệu nghiệp vụ cố định trong bundle và oracle chấm độc lập. Bảng 3.7 tóm tắt ba app, Bảng 3.8 tóm tắt ma trận thực nghiệm và chỉ số đo theo ba câu hỏi nghiên cứu.

[[TABLE]]
caption: Bảng 3.7. Ba ứng dụng benchmark
source: Nhóm thực hiện (theo benchmarks/apps)
| App | Miền nghiệp vụ | Vai trò trong RQ |
|---|---|---|
| taskboard | Quản trị công việc | RQ1 chính, RQ2 twins, calibration |
| shopflow | Thương mại điện tử | RQ2 biến thể mới, calibration ambiguous |
| canvasdesk | Quản trị nội dung | RQ2 biến thể mới, calibration ambiguous |
[[/TABLE]]

[[TABLE]]
caption: Bảng 3.8. Ma trận thực nghiệm và chỉ số đo theo ba câu hỏi nghiên cứu
source: Nhóm thực hiện (theo docs/design/experiments-and-evaluation.md và research-questions.md)
| RQ | So sánh | Chỉ số chính |
|---|---|---|
| RQ1 | hybrid so với vision-first, cùng LLM đối chứng | Tỉ lệ hoàn thành, token văn bản/ảnh, chi phí, thời gian, tỉ lệ dùng ảnh |
| RQ2 | Bật/tắt phục hồi và baseline định vị trên cùng biến thể | Phát hiện đúng/sai, phục hồi đúng/sai, từ chối, tỉ lệ hoàn thành, false pass |
| RQ3 | Kịch bản tĩnh, agent LLM, agent cascade, replay có/không phục hồi | Nhất quán kết quả, thời gian/chi phí, tỉ lệ lỗi, tài nguyên song song |
[[/TABLE]]

Môi trường chạy gồm benchmark apps, route OpenCode và Command Code, gate strict cho run live và oracle chấm độc lập tách khỏi assertion sản phẩm. Chi phí chưa biết giữ trạng thái thiếu dữ liệu; token hoặc API miễn phí không suy ra tổng chi phí bằng không.

### 3.5.2. Kết quả chạy thực tế trên giao diện

Bên cạnh các bundle số liệu, nhóm chụp lại giao diện của hệ thống đang chạy để đối chiếu từng chức năng đã trình bày ở §3.3. Các ảnh dưới đây lấy từ một phiên chạy thật do harness khởi động: PostgreSQL, API, worker và Chromium đều chạy thật, chỉ có lượt gọi mô hình được thay bằng mô hình giả để không phát sinh chi phí. Ảnh giữ nguyên giao diện và trạng thái thực tế, không chỉnh sửa.

Trình soạn ca ở Hình 3.19 cho thấy ca `capture_case` ở trạng thái Ready (chỉ đọc) với tám bước và checkpoint; panel Validation báo nội dung hợp lệ theo schema `case/1`, panel Revision ghi bản v1 kèm digest. Đây là trạng thái sau khi revision được promote, đúng luồng tĩnh và động của UC-01.

[[FIG]]
path: screenshots/03_case_editor.png
caption: Hình 3.19. Trình soạn ca với tám bước, validation schema và revision đã promote (UC-01)
source: Nhóm thực hiện (phiên chạy thật do harness khởi động)
[[/FIG]]

Trang kết luận ở Hình 3.20 cho thấy lượt chạy `c31d9484` kết thúc với verdict Đạt và Gate passed; bảng Assertions tách assertion `item_exists_once` khỏi agent, giá trị observed `count=1` khớp expected. Phần Usage ghi rõ không có dữ liệu chi phí thay vì mặc định bằng 0.

[[FIG]]
path: screenshots/05_ket_luan.png
caption: Hình 3.20. Kết luận lượt chạy với verdict, gate và bảng assertion độc lập (UC-02)
source: Nhóm thực hiện (phiên chạy thật do harness khởi động)
[[/FIG]]

Trang theo dõi ở Hình 3.21 hiển thị 12 sự kiện theo `run_seq`, từ `run.state_changed`, `action.settled`, `checkpoint.evaluated`, `fixture.probed` đến `run.finalized`; cột phải giữ trạng thái kết nối của luồng ảnh trình duyệt. Người dùng đọc lại được toàn bộ diễn biến của lượt chạy mà không cần mở log.

[[FIG]]
path: screenshots/06_live_timeline.png
caption: Hình 3.21. Theo dõi trực tiếp chuỗi sự kiện theo run_seq của một lượt chạy (UC-02, UC-03)
source: Nhóm thực hiện (phiên chạy thật do harness khởi động)
[[/FIG]]

Trang cấu hình ở Hình 3.22 khai báo bốn route theo hai cặp dự phòng: `opencode_zen` với `opencode_go`, và `commandcode_systemone` với `commandcode_chat`. Cột Readiness báo "Chưa cấu hình" đúng với trạng thái credential của môi trường chụp, cho thấy giao diện không che giấu cấu hình còn thiếu.

[[FIG]]
path: screenshots/10_cau_hinh.png
caption: Hình 3.22. Cấu hình bốn route mô hình theo hai cặp dự phòng (UC-04)
source: Nhóm thực hiện (phiên chạy thật do harness khởi động)
[[/FIG]]

Trang kết luận của lượt chạy phục hồi ở Hình 3.23 hiển thị đúng một bản ghi phục hồi: target gốc và target thực tế, danh sách guard check gồm uniqueness, state, role, entity scope và action state, postcondition đạt, kèm nhãn Đã phục hồi. Bản ghi này là dữ liệu đầu vào để oracle chấm độc lập ở RQ2.

[[FIG]]
path: screenshots/07_phuc_hoi.png
caption: Hình 3.23. Bản ghi phục hồi định vị kèm guard check và postcondition (UC-05)
source: Nhóm thực hiện (phiên chạy thật do harness khởi động)
[[/FIG]]

Trang thí nghiệm ở Hình 3.24 hiển thị bảng theo arm gồm pass rate của sản phẩm, khoảng oracle, số slot blocked, false pass và false heal; digest cùng seed của bundle nằm ngay trên tiêu đề để đối chiếu khi recompute.

[[FIG]]
path: screenshots/08_thi_nghiem.png
caption: Hình 3.24. Kết quả một lần chạy ma trận thí nghiệm theo arm và khoảng oracle (UC-06)
source: Nhóm thực hiện (phiên chạy thật do harness khởi động)
[[/FIG]]

Trang so sánh ở Hình 3.25 đặt bảng khác biệt cấu hình trước phần metrics và ghi giá trị của cả hai lượt cho từng trường, nhờ đó người đọc biết hai lượt có thực sự cùng cấu hình hay không trước khi so số. Phần metrics giữ trạng thái "Không có dữ liệu usage/chi phí" thay vì điền 0.

[[FIG]]
path: screenshots/09_so_sanh.png
caption: Hình 3.25. So sánh hai lượt chạy, khác biệt cấu hình hiển thị trước metrics (UC-07)
source: Nhóm thực hiện (phiên chạy thật do harness khởi động)
[[/FIG]]

### 3.5.3. Kết quả hiệu chuẩn và RQ1

Trước khi chạy ma trận RQ1–RQ3, cả hai tuyến mô hình được xác minh conformance live và khóa bất biến xuyên suốt bộ thực nghiệm: LLM & Vision `opencode_go:deepseek-v4.1-flash` (`text`, `usage`, `cache`, `session`, `structured_output`, `image` đều `verified`, `blocked = []`) và Decision model `google_gemini_decision:gemini-decision-1` (`native_systemone`, `text`, `structured_output`, `usage` đều `verified`, `blocked = []`). Phép hiệu chuẩn độc lập chạy trên 6 family tách biệt hoàn toàn với tập đánh giá (`artifacts/calibration/final-{heuristic,llm,cascade}.json`): cả 3 bộ xếp hạng (`heuristic`, `llm`, `cascade`) đều đạt 3/3 phục hồi đúng, 3/3 từ chối an toàn trên tình huống mơ hồ và 0 phục hồi sai (`unscorable = 0`). Do cỡ mẫu 6 family độc lập cho cận trên Clopper–Pearson một phía ở mức tin cậy 95% là `0,393` (lớn hơn ngưỡng mục tiêu `0,01`), cấu hình tự phục hồi production giữ trung thực trạng thái `provisional` (Hình 3.26a).

[[FIG]]
path: diagrams/final/h3_calibration_final.png
caption: Hình 3.26a. Kết quả hiệu chuẩn độc lập 3 bộ xếp hạng phục hồi trên 6 family
source: Nhóm thực hiện (vẽ từ artifacts/calibration/final-*.json)
[[/FIG]]

Bundle RQ1 hoàn chỉnh (`artifacts/research/rq1-final`, `slots_sha256: 8be590c6...`, recompute offline khớp 100%) gồm **180 slot** (12 ca cân bằng trên 3 ứng dụng × 5 lượt lặp × 3 nhánh quan sát), tổng **1.701 lượt gọi LLM** và 0 slot blocked/error. Trên cặp đối chứng chính bằng paired cluster bootstrap (12 cụm ca, 60 cặp, 10.000 mẫu lặp, seed `20261213`), `agent_llm_hybrid` đạt Oracle thành công `26/60 = 43,3%` so với `21/60 = 35,0%` của `agent_llm_vision_first` — chênh lệch `+8,33` điểm phần trăm, khoảng tin cậy 95% `[-3,33%; +20,00%]`, **đạt tiêu chuẩn không kém hơn (`non_inferior = true`) ở ngưỡng 5 điểm phần trăm**. Quan trọng hơn, Hybrid chỉ kích hoạt **43 lượt gọi ảnh** (`9,07%` số bước quan sát — tập trung đúng trên ứng dụng trực quan `canvasdesk` nơi nó đạt `17/20 = 85,0%`, cao hơn cả Vision-First `14/20 = 70,0%` lẫn Semantic `16/20 = 80,0%`), giảm **6,86 lần** số lượt gọi ảnh so với Vision-First (`295` lượt), nhanh hơn **15,0%** (`36,06s` so với `42,43s`/slot), chi phí thấp hơn (`$0,4184` so với `$0,4426`) và đạt `0` false pass. So với nhánh ablation `agent_llm_semantic` (`28/60 = 46,7%`, 1 false pass, `$0,4870`, `42,36s`/slot), Hybrid nhanh hơn `14,9%`, tiết kiệm `14,1%` chi phí và không phát sinh false pass. Bảng 3.9 và Hình 3.26 trình bày số liệu đầy đủ đã kiểm toán.

[[TABLE]]
caption: Bảng 3.9. Kết quả RQ1 hoàn chỉnh (180 slot = 12 ca x 5 lặp x 3 nhánh)
source: audit_final/bundle_recount_final.json (artifacts/research/rq1-final)
| Nhánh | Slot | Sản phẩm đạt | Oracle đúng | False pass | Lượt gọi (Ảnh) | Thời gian TB | Chi phí USD |
|---|---|---|---|---|---|---|---|
| agent_llm_hybrid | 60 | 26/60 (43,3%) | 26/60 (43,3%) | 0 | 543 (43) | 36,06s | $0,4184 |
| agent_llm_vision_first | 60 | 22/60 (36,7%) | 21/60 (35,0%) | 1 | 552 (295) | 42,43s | $0,4426 |
| agent_llm_semantic | 60 | 28/60 (46,7%) | 28/60 (46,7%) | 1 | 606 (0) | 42,36s | $0,4870 |
| Tổng / So sánh chính | 180 | Hybrid − VF: +6,7pp | Hybrid − VF: +8,3pp (95% CI [-3,3%; +20,0%], non-inferior) | 2 | 1.701 (338) | 40,28s | $1,3479 |
[[/TABLE]]

[[FIG]]
path: diagrams/final/h3_rq1_final.png
caption: Hình 3.26. Kết quả RQ1 hoàn chỉnh: chất lượng hoàn thành, thời gian thực thi và số lượt gọi ảnh
source: Nhóm thực hiện (vẽ từ artifacts/research/rq1-final)
[[/FIG]]

### 3.5.4. Kết quả RQ2

Bundle RQ2 hoàn chỉnh (`artifacts/research/rq2-final`, `slots_sha256: 56f59c0c...`, recompute offline khớp 100%) gồm **272 slot** phủ **17 biến thể** trên cả 3 ứng dụng chia thành 4 nhóm đột biến (5 đột biến lành tính = 80 slot, 4 gây nhầm/trùng tên = 64 slot, 6 lỗi nghiệp vụ = 96 slot, 2 trễ bất đồng bộ = 32 slot), mỗi biến thể chạy 4 lượt lặp trên 4 nhánh, không có slot blocked/error.

Trên toàn bộ 272 slot, **không phát sinh bất kỳ false pass nào (`0/272`)**, kể cả trên 96 slot chứa 6 lỗi nghiệp vụ và trên các lượt thử phục hồi sai — chứng minh trực tiếp vai trò kiểm chứng độc lập của lớp Verify. Nhánh `decision_cascade` (kết hợp `gemini-decision-1` + `deepseek-v4.1-flash`) đạt tỉ lệ Oracle thành công cao nhất `36/68 = 52,9%` (vượt `strict_replay` `12/68 = 17,6%` tới `+35,3` điểm phần trăm, 95% CI `[+11,8%; +58,8%]`, `p = 0,0331` trước hiệu chỉnh Holm `0,1324`), khôi phục được `16/20 = 80,0%` trên đột biến lành tính và `4/8 = 50,0%` trên nhóm trễ bất đồng bộ (so với `0/20 = 0%` và `0/8 = 0%` của `strict_replay`). Nhánh `heuristic_ranker` đạt `32/68 = 47,1%` với 0 lượt gọi mô hình và thời gian trung bình chỉ `2,98s`/slot nhưng thất bại hoàn toàn ở nhóm trễ bất đồng bộ (`0/8`). Nhánh `healing_llm` thuần quá thận trọng (`55/60` từ chối, `0` phục hồi đúng trên đột biến lành tính) và chậm nhất (`49,31s`/slot), cho thấy lợi ích rõ rệt của kiến trúc xếp hạng đa tầng `decision_cascade`. Bảng 3.10 và Hình 3.27 trình bày chi tiết kết quả theo nhánh và ma trận 4 nhóm đột biến.

[[TABLE]]
caption: Bảng 3.10. Kết quả RQ2 hoàn chỉnh (272 slot = 17 biến thể x 4 lặp x 4 nhánh trên 4 nhóm đột biến)
source: audit_final/bundle_recount_final.json (artifacts/research/rq2-final)
| Nhánh | Slot | Oracle đúng | Sản phẩm đạt | Phục hồi (Đúng/Từ chối/Sai) | False pass | Lượt gọi | Thời gian TB |
|---|---|---|---|---|---|---|---|
| decision_cascade | 68 | 36/68 (52,9%) | 24/68 (35,3%) | 12 / 36 / 20 | 0 | 32 | 29,03s |
| heuristic_ranker | 68 | 32/68 (47,1%) | 24/68 (35,3%) | 12 / 40 / 20 | 0 | 0 | 2,98s |
| healing_llm | 68 | 24/68 (35,3%) | 13/68 (19,1%) | 0 / 55 / 5 | 0 | 60 | 49,31s |
| strict_replay | 68 | 12/68 (17,6%) | 8/68 (11,8%) | Không áp dụng | 0 | 0 | 2,57s |
| Tổng | 272 | 104/272 | 69/272 | 24 / 131 / 45 | 0 | 92 | 20,97s |
[[/TABLE]]

[[FIG]]
path: diagrams/final/h3_rq2_final.png
caption: Hình 3.27. Kết quả RQ2 hoàn chỉnh: kết quả phục hồi theo nhánh và ma trận Oracle theo 4 nhóm đột biến
source: Nhóm thực hiện (vẽ từ artifacts/research/rq2-final)
[[/FIG]]

### 3.5.5. Kết quả RQ3

Bundle RQ3 hoàn chỉnh (`artifacts/research/rq3-final`, `slots_sha256: 6fcbaac5...`, recompute offline khớp 100%) gồm **225 slot** (9 ca kiểm thử trên 3 ứng dụng gồm cả đột biến giao diện lành tính × 5 lượt lặp × 5 nhánh), tổng **859 lượt gọi mô hình** và 0 slot blocked/error.

Nhánh `healing_replay` dẫn đầu ở cả hai chiều đo: Oracle thành công `40/45 = 88,9%` và Sản phẩm đạt `30/45 = 66,7%`, vượt `strict_replay` và `static_baseline` (`25/45 = 55,6%`, đều hỏng `0/15` khi gặp đột biến lành tính) tới `+33,3` điểm phần trăm (95% CI `[0,0%; +66,7%]`), đồng thời chỉ tốn trung bình **`3,38s`/slot** (nhanh hơn `llm_agent` **9,5 lần** và nhanh hơn `cascade_agent` **5,6 lần**) với chỉ 10 lượt gọi decision và chi phí biên `$0,00`/lượt replay. Giữa hai nhánh agent tự hành, `cascade_agent` (`gemini-decision-1` + `deepseek-v4.1-flash`) đạt Oracle `35/45 = 77,8%` — **vượt `llm_agent` `32/45 = 71,1%`** (`+6,7pp`) trong khi chỉ leo thang **`17,83%`** bước quan sát (`69/387`) sang LLM (còn `82,17%` do `gemini-decision-1` xử lý trực tiếp), nhờ đó giảm **43,7%** chi phí (`$0,1894` so với `$0,3366`) và **41,2%** thời gian (`18,78s` so với `31,93s`/slot). Ở chiều sản phẩm, `cascade_agent` có `verdict_passed = 22/45 (48,9%)` nhưng `product_passed = 0/45` do cổng `strict` chủ ý từ chối các lượt chạy agent chưa promote thành revision cố định — minh họa rõ sự tách bạch giữa năng lực hoàn thành nhiệm vụ, verdict kiểm thử và cổng phát hành CI. Bảng 3.11 và Hình 3.28 trình bày chi tiết kết quả và đường cong chi phí tích lũy theo `N = 1..50` chu kỳ hồi quy.

[[TABLE]]
caption: Bảng 3.11. Kết quả RQ3 hoàn chỉnh (225 slot = 9 ca x 5 lặp x 5 nhánh)
source: audit_final/bundle_recount_final.json (artifacts/research/rq3-final)
| Nhánh | Oracle đúng | Sản phẩm đạt | Lượt gọi | Thời gian TB | Chi phí USD | Ghi chú |
|---|---|---|---|---|---|---|
| healing_replay | 40/45 (88,9%) | 30/45 (66,7%) | 10 | 3,38s | $0,0000 | Nhanh nhất trong nhóm chịu đột biến |
| cascade_agent | 35/45 (77,8%) | 0/45 (0,0%) | 422 | 18,78s | $0,1894 | Leo thang 17,8% bước; verdict 48,9%, gate strict chặn |
| llm_agent | 32/45 (71,1%) | 23/45 (51,1%) | 427 | 31,93s | $0,3366 | Thuần LLM, chi phí & độ trễ cao nhất |
| strict_replay | 25/45 (55,6%) | 25/45 (55,6%) | 0 | 2,69s | $0,0000 | Hỏng 0/15 trên đột biến lành tính |
| static_baseline | 25/45 (55,6%) | 25/45 (55,6%) | 0 | 2,49s | $0,0000 | Hỏng 0/15 trên đột biến lành tính |
[[/TABLE]]

[[FIG]]
path: diagrams/final/h3_rq3_final.png
caption: Hình 3.28. Kết quả RQ3 hoàn chỉnh: Oracle vs Sản phẩm đạt và đường cong chi phí tích lũy N = 1..50
source: Nhóm thực hiện (vẽ từ artifacts/research/rq3-final)
[[/FIG]]

### 3.5.6. Thảo luận và hạn chế

Bộ dữ liệu hoàn chỉnh 677 slot live trên cùng một cặp mô hình đã xác minh conformance (`opencode_go:deepseek-v4.1-flash` và `google_gemini_decision:gemini-decision-1`, toàn bộ 3 bundle recompute offline không sai lệch và 0 rò rỉ bí mật) củng cố bốn kết luận thực nghiệm cốt lõi: (1) ở RQ1, quan sát `hybrid` đạt tiêu chuẩn không kém hơn `vision_first` (`+8,3pp`, 95% CI `[-3,3%; +20,0%]`) đồng thời giảm `6,86×` lượt gọi ảnh và `15%` thời gian thực thi; (2) ở RQ2, `decision_cascade` nâng tỉ lệ Oracle trên giao diện đột biến từ `17,6%` (`strict_replay`) lên `52,9%` với `0/272` false pass trên mọi lỗi nghiệp vụ nhờ kiểm chứng độc lập; (3) ở RQ3, kiến trúc kết hợp *author bằng agent rồi hồi quy bằng `healing_replay`* cho đồng thời độ ổn định cao nhất (`88,9%` Oracle) và chi phí biên tiến về 0 khi số chu kỳ hồi quy `N` tăng, trong khi `cascade_agent` tiết kiệm `43,7%` chi phí và `41,2%` thời gian so với `llm_agent` thuần; và (4) cần luôn tách bạch ba chiều `oracle_task_success`, `verdict` và `gate`.

Hạn chế cần ghi nhận trung thực gồm: (a) hiệu chuẩn trên 6 family độc lập tuy đạt `0` phục hồi sai nhưng cận trên Clopper–Pearson (`0,393`) còn lớn hơn ngưỡng production `0,01`, nên tự phục hồi giữ trạng thái `provisional` và cần mở rộng lên tối thiểu ~300 family độc lập nếu muốn chứng minh cận dưới 1%; (b) trong RQ2 vẫn còn `20/68` lượt thử phục hồi sai ở `decision_cascade` và `heuristic_ranker` (tuy đều bị Verify chặn, không gây false pass), cho thấy cần tiếp tục tinh chỉnh đặc trưng định vị cho các tình huống thay đổi cấu trúc DOM phức tạp; (c) bộ benchmark gồm 3 ứng dụng kiểm soát (24 ca, 16 mutation operators) chưa đại diện cho toàn bộ ứng dụng SPA/multi-tenant thực tế ngoài môi trường kiểm soát; và (d) ảnh hưởng từ provider prompt cache (`cached_tokens`) cần tiếp tục được báo cáo kèm mọi số liệu chi phí.

## 3.6. Kết chương

Chương này đã trình bày yêu cầu, mô hình thực thể và bảy ca sử dụng, đồng thời mô tả các tiểu luồng thiết kế có DAO cho ba mô-đun chính. Mỗi lời gọi xử lý trong sơ đồ tương tác có phương thức tương ứng với tham số vào và kiểu trả về. Phần triển khai phân biệt hợp đồng thiết kế với mã nguồn thực tế. Thực nghiệm giữ riêng kết quả sản phẩm và oracle, chỉ rõ mẫu số và giới hạn của phép phân tích; đây là cơ sở cho Kết luận.
