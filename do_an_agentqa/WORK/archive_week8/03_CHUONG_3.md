# CHƯƠNG 3. PHÂN TÍCH VÀ THIẾT KẾ HỆ THỐNG

Chương này trình bày phân tích yêu cầu, thiết kế và triển khai nền tảng AgentQA ở mốc as-built. Sau phần thiết kế tổng thể, bảy ca sử dụng được trình bày theo cùng một khuôn: thiết kế tĩnh bằng biểu đồ lớp, thiết kế động bằng sơ đồ hoạt động có hai phía người dùng và AgentQA, rồi thực nghiệm tương ứng nếu ca đó có câu hỏi nghiên cứu. Toàn bộ số liệu thực nghiệm và ảnh chụp hệ thống đang chạy tập trung ở §3.5 để tránh lặp lại giữa các ca. Mọi lớp xuất hiện trong các biểu đồ lớp theo ca đều là lớp đã khai báo trong biểu đồ lớp tổng thể Hình 3.3.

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

Nền tảng phục vụ hai nhóm tác nhân người: người kiểm thử (mô tả kịch bản, chạy ca, đọc kết luận) và kỹ sư nền tảng/nhà nghiên cứu (cấu hình chính sách, sinh biến thể, chạy ma trận thí nghiệm, phân tích bản ghi). Về phía hệ thống có ba tác nhân ngoài: ứng dụng benchmark, provider mô hình (qua API) và cơ sở dữ liệu/vật chứng. Hình 3.1 mô tả sơ đồ ca sử dụng; Bảng 3.3 liệt kê bảy ca sử dụng chính kèm người phụ trách.

[[FIG]]
path: diagrams/png/h3_1_usecase.png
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
| UC-03 | Xem bản ghi từng bước, bằng chứng và vật chứng | Người kiểm thử; lưu trữ | Đậu Ngọc Nghĩa |
| UC-04 | Cấu hình chính sách quyết định và chế độ quan sát | Kỹ sư/nhà nghiên cứu | Hoàng Bảo Phúc |
| UC-05 | Sinh biến thể giao diện và đánh giá phục hồi | Kỹ sư/nhà nghiên cứu; ứng dụng benchmark | Đậu Ngọc Nghĩa |
| UC-06 | Chạy ma trận thí nghiệm theo manifest | Kỹ sư/nhà nghiên cứu; lưu trữ | Hoàng Bình Minh |
| UC-07 | Phân tích kết quả và recompute bundle | Kỹ sư/nhà nghiên cứu; lưu trữ | Hoàng Bình Minh |
[[/TABLE]]

## 3.2. Thiết kế tổng thể

### 3.2.1. Kiến trúc triển khai

Hệ thống tổ chức theo modular monolith: các tiến trình API, worker, browser supervisor, scheduler và evaluator tách riêng để cách ly crash, dùng chung Contracts và database nhưng trình duyệt và mô hình không chạy trong request HTTP. PostgreSQL là nguồn sự thật cho revision, quyền, run, queue và ledger; vật chứng lớn lưu ở artifact store riêng. Frontend React dùng API và event stream; CLI là client của cùng API. Hình 3.2 mô tả kiến trúc tổng thể và quan hệ phụ thuộc giữa các lớp.

[[FIG]]
path: diagrams/png/h3_2_architecture.png
caption: Hình 3.2. Kiến trúc tổng thể nền tảng AgentQA
source: Nhóm thực hiện (theo docs/architecture.md)
[[/FIG]]

Triển khai (Hình 3.2a): máy dev chứa mã nguồn; máy chủ chứa API + Worker; máy CSDL chứa PostgreSQL.

[[FIG]]
path: diagrams/png/h3_80_deploy.png
caption: Hình 3.2a. Sơ đồ triển khai nền tảng AgentQA
source: Nhóm thực hiện
[[/FIG]]

Luồng một lần chạy đi qua năm lớp theo đúng thứ tự trách nhiệm. RunService nhận đặc tả run và bền hóa; RunWorker claim job khỏi hàng đợi có lease; AgentRunner thực hiện vòng lặp quan sát – quyết định – hành động; Verifier chạy assertion độc lập rồi Gate áp cổng quyết định; TraceStore bền hóa bản ghi và vật chứng. Quy tắc phụ thuộc: Agent không nhập Verify; cả hai chỉ phụ thuộc Contracts và port; Platform cung cấp implementation và mock qua composition.

### 3.2.2. Biểu đồ lớp tổng thể

Hình 3.3 là biểu đồ lớp tổng thể, gom toàn bộ lớp của nền tảng thành năm gói theo trách nhiệm: hợp đồng dữ liệu, thực thi, kiểm chứng – đánh giá, nền tảng và tầng chính sách – mô hình. Ở mức tổng thể, biểu đồ chỉ nêu tên lớp và quan hệ phụ thuộc giữa các gói; chi tiết thuộc tính và phương thức của từng nhóm lớp được trình bày ở biểu đồ lớp của ca sử dụng tương ứng trong §3.3. Cách chia này giữ cho hình tổng thể đọc được ở khổ A4, đồng thời bảo đảm mọi lớp dùng trong các hình sau đều đã được khai báo.

[[FIG]]
path: diagrams/png/h3_3_class_overall.png
caption: Hình 3.3. Biểu đồ lớp tổng thể nền tảng AgentQA
source: Nhóm thực hiện
[[/FIG]]

Lớp thực thể pha thiết kế (Hình 3.3a) bổ sung id và kiểu dữ liệu, chuyển association thành composition. CSDL (Hình 3.3b): tblTestCase 1–n tblRun 1–n tblRunTrace/tblHealing, khóa ngoại tblTestCaseid/tblRunid; đã loại thuộc tính dẫn xuất.

[[FIG]]
path: diagrams/png/h3_50_class_design.png
caption: Hình 3.3a. Biểu đồ lớp thực thể pha thiết kế
source: Nhóm thực hiện
[[/FIG]]

[[FIG]]
path: diagrams/png/h3_51_erd.png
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

RunService quản trị vòng đời run qua `submit_run(spec)`, `get_state(run_id)` và `cancel(run_id)`; RunWorker `claim_next()` job có lease rồi `run_until_idle(max_jobs)`; sự kiện `RunStateChanged` và `RunFinalized` phát qua EventSink có fence và idempotency. Trạng thái run đi qua `queued`, `leased`, `running`, `verifying`, rồi một trong ba trạng thái cuối `passed`, `failed`, `error`; Hình 3.4 mô tả vòng đời này. Trace và vật chứng bền hóa qua TraceStore `save(trace)` và ArtifactPort; Bảng 3.5 liệt kê các biến môi trường cấu hình chính.

[[FIG]]
path: diagrams/png/h3_10_state_run.png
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

Mỗi ca dưới đây viết theo đúng các bước đã học: kịch bản (tiền/hậu điều kiện, bước chuẩn, ngoại lệ) → lớp phân tích (lớp biên in/out/sub + phương thức gán cho thực thể) → hoạt động (mỗi hành động là một phương thức trong biểu đồ lớp). Tên lớp/phương thức lấy nguyên từ kho mã as-built. Biểu đồ lớp là tập con của Hình 3.3.

### 3.3.1. UC-01. Tác giả ca và quản trị revision

Kịch bản chuẩn (tiền: đã đăng nhập; hậu: revision bất biến được promote): 1) Mở giao diện soạn ca; 2) Nhập mô tả tự nhiên; 3) Sinh nháp theo DSL, kiểm tra schema; 4) Lưu draft; 5) Promote. Ngoại lệ: schema lỗi → báo lỗi, không promote; trùng revision → giữ bản cũ.

Lớp (Hình 3.5): biên GDChinh (subMoTa), GDSoanCa (inMoTa, outLoi, subLuu); thực thể TestCase, Revision; xử lý Validator.kiemTra() gán cho TestCase.

Hoạt động (Hình 3.6): Mở giao diện → Nhập → Kiểm tra → Lưu → Kết thúc. Điều kiện rẽ nhánh: hợp lệ / lỗi.

[[FIG]]
path: diagrams/png/h3_uc01_class.png
caption: Hình 3.5. Biểu đồ lớp chức năng tác giả ca (UC-01)
source: Nhóm thực hiện
scale: 0.9
[[/FIG]]

[[FIG]]
path: diagrams/png/h3_uc01_act.png
caption: Hình 3.6. Sơ đồ hoạt động UC-01 (người dùng và AgentQA)
source: Nhóm thực hiện
scale: 0.9
[[/FIG]]

Minh chứng: 158 file kiểm thử offline (fake/stub), CLI chạy lại được; giao diện Hình 3.19.

### 3.3.2. UC-02. Chạy ca và đọc kết luận

Kịch bản chuẩn (tiền: ca đã promote; hậu: có verdict + gate): 1) Mở giao diện chạy ca, nhập tham số; 2) RunService.submitRun() bền hóa; 3) RunWorker.claimJob() lấy job; 4) AgentRunner chạy vòng quan sát–quyết định–hành động; 5) Verifier đánh giá, Gate áp cổng, TraceStore lưu. Ngoại lệ: hết ngân sách → dừng an toàn, đánh dấu degraded; lỗi hạ tầng → mã 2.

Lớp (Hình 3.7): biên GDChayCa (inThamSo, outKetQua, subChay); RunService.submitRun(); RunWorker.claimJob(); thực thể Run, Verdict.

Hoạt động (Hình 3.8): Mở giao diện → Submit → Thực thi → Áp gate → Kết thúc. Điều kiện: submit / chạy xong / có verdict.

[[FIG]]
path: diagrams/png/h3_uc02_class.png
caption: Hình 3.7. Biểu đồ lớp chức năng chạy ca (UC-02)
source: Nhóm thực hiện
scale: 0.9
[[/FIG]]

[[FIG]]
path: diagrams/png/h3_uc02_act.png
caption: Hình 3.8. Sơ đồ hoạt động UC-02 (người dùng và AgentQA)
source: Nhóm thực hiện
scale: 0.9
[[/FIG]]

Chi tiết UC-02 (Hình 3.8a): Chạy ca include Chọn tham số và Submit run; Đọc kết luận extend. Trạng thái (Hình 3.8b): MoGD → DaSubmit → DangChay → CoVerdict. Giao tiếp phân tích (Hình 3.8c): NguoiKiemThu → GDChayCa → RunService.submitRun() → Run. Lớp thiết kế (Hình 3.8d): GDChayCa → RunDAO → Run. Tuần tự thiết kế (Hình 3.8e): submit → submitRun() → đóng gói → trả về → hiển thị.

[[FIG]]
path: diagrams/png/h3_1b_uc02_detail.png
caption: Hình 3.8a. Sơ đồ ca sử dụng chi tiết UC-02
source: Nhóm thực hiện
[[/FIG]]

[[FIG]]
path: diagrams/png/h3_20_state_uc02.png
caption: Hình 3.8b. Sơ đồ trạng thái UC-02
source: Nhóm thực hiện
[[/FIG]]

[[FIG]]
path: diagrams/png/h3_30_comm_uc02.png
caption: Hình 3.8c. Sơ đồ giao tiếp phân tích UC-02
source: Nhóm thực hiện
[[/FIG]]

[[FIG]]
path: diagrams/png/h3_60_classdes_uc02.png
caption: Hình 3.8d. Biểu đồ lớp thiết kế UC-02 (có DAO)
source: Nhóm thực hiện
[[/FIG]]

[[FIG]]
path: diagrams/png/h3_70_seqdes_uc02.png
caption: Hình 3.8e. Sơ đồ tuần tự thiết kế UC-02
source: Nhóm thực hiện
[[/FIG]]

Đo bởi RQ1/RQ3 (chi tiết §3.5); ảnh kết luận Hình 3.20, 3.21.

### 3.3.3. UC-03. Xem bản ghi, bằng chứng và vật chứng

Kịch bản chuẩn (chỉ đọc): 1) Mở giao diện bản ghi; 2) Chọn run; 3) Nạp RunTrace + receipt; 4) Xem Evidence/Artifact. Ngoại lệ: thiếu vật chứng → đánh dấu thiếu, giữ kết luận cũ.

Lớp (Hình 3.9): biên GDBanGhi (outBuoc, subLoc); thực thể RunTrace, Evidence; ArtifactStore.luuVatChung().

Hoạt động (Hình 3.10): Mở giao diện → Chọn run → Hiển thị → Xem vật chứng → Kết thúc.

[[FIG]]
path: diagrams/png/h3_uc03_class.png
caption: Hình 3.9. Biểu đồ lớp chức năng xem bản ghi và vật chứng (UC-03)
source: Nhóm thực hiện
scale: 0.9
[[/FIG]]

[[FIG]]
path: diagrams/png/h3_uc03_act.png
caption: Hình 3.10. Sơ đồ hoạt động UC-03 (người dùng và AgentQA)
source: Nhóm thực hiện
scale: 0.9
[[/FIG]]

Minh chứng: oracle RQ2 đọc lại bằng chứng độc lập (§3.5.4); ảnh Hình 3.21.

### 3.3.4. UC-04. Cấu hình chính sách và chế độ quan sát

Kịch bản chuẩn: 1) Mở giao diện cấu hình; 2) Chọn profile (confidence 0,6; p_max 0,5; margin 0,2); 3) Chọn route (OpenCode/Command Code); 4) Lưu. Ngoại lệ: profile không tương thích → báo lỗi.

Lớp (Hình 3.11): biên GDCauHinh (inNguong, subLuu); thực thể PolicyProfile, RouteModel; AgentRunner.runStep() dùng profile.

Hoạt động (Hình 3.12): Mở giao diện → Chọn profile → Chọn route → Lưu → Kết thúc.

[[FIG]]
path: diagrams/png/h3_uc04_class.png
caption: Hình 3.11. Biểu đồ lớp chức năng cấu hình chính sách và quan sát (UC-04)
source: Nhóm thực hiện
scale: 0.9
[[/FIG]]

[[FIG]]
path: diagrams/png/h3_uc04_act.png
caption: Hình 3.12. Sơ đồ hoạt động UC-04 (người dùng và AgentQA)
source: Nhóm thực hiện
scale: 0.65
[[/FIG]]

Chi tiết UC-04 (Hình 3.12a): cấu hình include chọn profile, route, lưu. Trạng thái (Hình 3.12b), giao tiếp (Hình 3.12c): KySu → GDCauHinh → PolicyProfile.getNguong(). Lớp thiết kế (Hình 3.12d) qua PolicyDAO; tuần tự thiết kế (Hình 3.12e).

[[FIG]]
path: diagrams/png/h3_1c_uc04_detail.png
caption: Hình 3.12a. Sơ đồ ca sử dụng chi tiết UC-04
source: Nhóm thực hiện
[[/FIG]]

[[FIG]]
path: diagrams/png/h3_21_state_uc04.png
caption: Hình 3.12b. Sơ đồ trạng thái UC-04
source: Nhóm thực hiện
[[/FIG]]

[[FIG]]
path: diagrams/png/h3_31_comm_uc04.png
caption: Hình 3.12c. Sơ đồ giao tiếp phân tích UC-04
source: Nhóm thực hiện
[[/FIG]]

[[FIG]]
path: diagrams/png/h3_61_classdes_uc04.png
caption: Hình 3.12d. Biểu đồ lớp thiết kế UC-04 (có DAO)
source: Nhóm thực hiện
[[/FIG]]

[[FIG]]
path: diagrams/png/h3_71_seqdes_uc04.png
caption: Hình 3.12e. Sơ đồ tuần tự thiết kế UC-04
source: Nhóm thực hiện
[[/FIG]]

Đo bởi RQ1 (hybrid 0,28 so với vision-first 0,24; chi tiết §3.5.3); ảnh Hình 3.22.

### 3.3.5. UC-05. Sinh biến thể và đánh giá phục hồi

Kịch bản chuẩn: 1) Chọn app + toán tử; 2) Sinh biến thể kèm ground truth; 3) Chạy ca (bật/tắt phục hồi); 4) Đề xuất ứng viên, chỉ phục hồi nếu an toàn; 5) Oracle chấm độc lập. Ngoại lệ: không có ứng viên an toàn → từ chối, inconclusive.

Lớp (Hình 3.13): biên GDBienThe (subSinh, outDeXuat); thực thể Mutation, HealingRecord; IdentityPort.giaiQuyet().

Hoạt động (Hình 3.14): Mở giao diện → Sinh → Chạy phục hồi → Ghi healing → Kết thúc.

[[FIG]]
path: diagrams/png/h3_uc05_class.png
caption: Hình 3.13. Biểu đồ lớp chức năng sinh biến thể và đánh giá phục hồi (UC-05)
source: Nhóm thực hiện
scale: 0.9
[[/FIG]]

[[FIG]]
path: diagrams/png/h3_uc05_act.png
caption: Hình 3.14. Sơ đồ hoạt động UC-05 (người dùng và AgentQA)
source: Nhóm thực hiện
scale: 0.9
[[/FIG]]

Chi tiết UC-05 (Hình 3.14a): đánh giá phục hồi include sinh biến thể, chạy phục hồi; chấm oracle extend. Trạng thái (Hình 3.14b), giao tiếp (Hình 3.14c), lớp thiết kế qua HealingDAO (Hình 3.14d), tuần tự thiết kế (Hình 3.14e).

[[FIG]]
path: diagrams/png/h3_1d_uc05_detail.png
caption: Hình 3.14a. Sơ đồ ca sử dụng chi tiết UC-05
source: Nhóm thực hiện
[[/FIG]]

[[FIG]]
path: diagrams/png/h3_22_state_uc05.png
caption: Hình 3.14b. Sơ đồ trạng thái UC-05
source: Nhóm thực hiện
[[/FIG]]

[[FIG]]
path: diagrams/png/h3_32_comm_uc05.png
caption: Hình 3.14c. Sơ đồ giao tiếp phân tích UC-05
source: Nhóm thực hiện
[[/FIG]]

[[FIG]]
path: diagrams/png/h3_62_classdes_uc05.png
caption: Hình 3.14d. Biểu đồ lớp thiết kế UC-05 (có DAO)
source: Nhóm thực hiện
[[/FIG]]

[[FIG]]
path: diagrams/png/h3_72_seqdes_uc05.png
caption: Hình 3.14e. Sơ đồ tuần tự thiết kế UC-05
source: Nhóm thực hiện
[[/FIG]]

Đo bởi RQ2 (mỗi arm 5 correct heal, 5 refusal, 0 false heal; chi tiết §3.5.4); ảnh Hình 3.23.

### 3.3.6. UC-06. Chạy ma trận thí nghiệm theo manifest

Kịch bản chuẩn: 1) Nạp manifest versioned; 2) Validate; 3) Phân slot ngẫu nhiên; 4) Chạy từng slot; 5) Bundle + digest. Ngoại lệ: slot lỗi hạ tầng → blocked, tách khỏi mẫu.

Lớp (Hình 3.15): biên GDMaTran (inManifest, subChay); thực thể Manifest, MatrixRun; Scheduler.lapLich().

Hoạt động (Hình 3.16): Mở giao diện → Nạp → Chạy các arm → Thu bundle → Kết thúc.

[[FIG]]
path: diagrams/png/h3_uc06_class.png
caption: Hình 3.15. Biểu đồ lớp chức năng chạy ma trận thí nghiệm (UC-06)
source: Nhóm thực hiện
scale: 0.50
[[/FIG]]

[[FIG]]
path: diagrams/png/h3_uc06_act.png
caption: Hình 3.16. Sơ đồ hoạt động UC-06 (người dùng và AgentQA)
source: Nhóm thực hiện
scale: 0.9
[[/FIG]]

Vận hành RQ3 (50 slot, 181 calls; chi tiết §3.5.5); ảnh Hình 3.24.

### 3.3.7. UC-07. Phân tích kết quả và recompute bundle

Kịch bản chuẩn: 1) Chọn bundle; 2) Kiểm tra digest; 3) Tính lại chỉ số, ghép cặp + Holm; 4) So với số công bố. Ngoại lệ: lệch số → cảnh báo, giữ số gốc.

Lớp (Hình 3.17): biên GDPhanTich (outSoSanh, subRecompute); thực thể Bundle; Scoring.tinhDiem(); Oracle.kiemTra().

Hoạt động (Hình 3.18): Mở giao diện → Chọn bundle → So sánh → Recompute → Kết thúc.

[[FIG]]
path: diagrams/png/h3_uc07_class.png
caption: Hình 3.17. Biểu đồ lớp chức năng phân tích và recompute bundle (UC-07)
source: Nhóm thực hiện
scale: 0.72
[[/FIG]]

[[FIG]]
path: diagrams/png/h3_uc07_act.png
caption: Hình 3.18. Sơ đồ hoạt động UC-07 (người dùng và AgentQA)
source: Nhóm thực hiện
scale: 0.65
[[/FIG]]

Điều kiện để số §3.5 dùng được (recompute khớp 0 sai khác); ảnh Hình 3.25.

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

[[FIG]]
path: diagrams/png/h3_uc07_act.png
caption: Hình 3.18. Sơ đồ hoạt động UC-07 (người dùng và AgentQA)
source: Nhóm thực hiện
[[/FIG]]

Chất lượng mã kiểm soát bằng pytest chạy offline với fake/stub (158 file kiểm thử), ruff, import-linter cưỡng chế ranh giới module và GitHub Actions trên mỗi thay đổi. Thí nghiệm live tách riêng, có cấu hình, đo chi phí và lưu bằng chứng; test tự động không gọi API thật.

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
scale: 0.85
[[/FIG]]

Trang kết luận ở Hình 3.20 cho thấy lượt chạy `c31d9484` kết thúc với verdict Đạt và Gate passed; bảng Assertions tách assertion `item_exists_once` khỏi agent, giá trị observed `count=1` khớp expected. Phần Usage ghi rõ không có dữ liệu chi phí thay vì mặc định bằng 0.

[[FIG]]
path: screenshots/05_ket_luan.png
caption: Hình 3.20. Kết luận lượt chạy với verdict, gate và bảng assertion độc lập (UC-02)
source: Nhóm thực hiện (phiên chạy thật do harness khởi động)
scale: 0.85
[[/FIG]]

Trang theo dõi ở Hình 3.21 hiển thị 12 sự kiện theo `run_seq`, từ `run.state_changed`, `action.settled`, `checkpoint.evaluated`, `fixture.probed` đến `run.finalized`; cột phải giữ trạng thái kết nối của luồng ảnh trình duyệt. Người dùng đọc lại được toàn bộ diễn biến của lượt chạy mà không cần mở log.

[[FIG]]
path: screenshots/06_live_timeline.png
caption: Hình 3.21. Theo dõi trực tiếp chuỗi sự kiện theo run_seq của một lượt chạy (UC-02, UC-03)
source: Nhóm thực hiện (phiên chạy thật do harness khởi động)
scale: 0.85
[[/FIG]]

Trang cấu hình ở Hình 3.22 khai báo bốn route theo hai cặp dự phòng: `opencode_zen` với `opencode_go`, và `commandcode_systemone` với `commandcode_chat`. Cột Readiness báo "Chưa cấu hình" đúng với trạng thái credential của môi trường chụp, cho thấy giao diện không che giấu cấu hình còn thiếu.

[[FIG]]
path: screenshots/10_cau_hinh.png
caption: Hình 3.22. Cấu hình bốn route mô hình theo hai cặp dự phòng (UC-04)
source: Nhóm thực hiện (phiên chạy thật do harness khởi động)
scale: 0.85
[[/FIG]]

Trang kết luận của lượt chạy phục hồi ở Hình 3.23 hiển thị đúng một bản ghi phục hồi: target gốc và target thực tế, danh sách guard check gồm uniqueness, state, role, entity scope và action state, postcondition đạt, kèm nhãn Đã phục hồi. Bản ghi này là dữ liệu đầu vào để oracle chấm độc lập ở RQ2.

[[FIG]]
path: screenshots/07_phuc_hoi.png
caption: Hình 3.23. Bản ghi phục hồi định vị kèm guard check và postcondition (UC-05)
source: Nhóm thực hiện (phiên chạy thật do harness khởi động)
scale: 0.85
[[/FIG]]

Trang thí nghiệm ở Hình 3.24 hiển thị bảng theo arm gồm pass rate của sản phẩm, khoảng oracle, số slot blocked, false pass và false heal; digest cùng seed của bundle nằm ngay trên tiêu đề để đối chiếu khi recompute.

[[FIG]]
path: screenshots/08_thi_nghiem.png
caption: Hình 3.24. Kết quả một lần chạy ma trận thí nghiệm theo arm và khoảng oracle (UC-06)
source: Nhóm thực hiện (phiên chạy thật do harness khởi động)
scale: 0.85
[[/FIG]]

Trang so sánh ở Hình 3.25 đặt bảng khác biệt cấu hình trước phần metrics và ghi giá trị của cả hai lượt cho từng trường, nhờ đó người đọc biết hai lượt có thực sự cùng cấu hình hay không trước khi so số. Phần metrics giữ trạng thái "Không có dữ liệu usage/chi phí" thay vì điền 0.

[[FIG]]
path: screenshots/09_so_sanh.png
caption: Hình 3.25. So sánh hai lượt chạy, khác biệt cấu hình hiển thị trước metrics (UC-07)
source: Nhóm thực hiện (phiên chạy thật do harness khởi động)
scale: 0.85
[[/FIG]]

### 3.5.3. Kết quả RQ1

Bundle `rq1-commandcode` gồm 50 slot (25/arm), 468 calls, 0 blocked/errors. Nhánh `agent_llm_hybrid` đạt 0,28; nhánh `agent_llm_vision_first` đạt 0,24. So sánh ghép cặp (5 pairs, bootstrap 10000, Holm) cho chênh lệch ước lượng 0,2 với CI 95% [0,0; 0,6] và p = 0,65: không bác bỏ được giả thuyết ngang nhau; non-inferiority ở margin 0,05 giữ được nhưng CI rộng, đúng như nhận định cần khoảng 750–1500 slot/arm mới đạt equivalence ở margin này. Bảng 3.9 tóm tắt kết quả.

[[TABLE]]
caption: Bảng 3.9. Kết quả RQ1 (hybrid so với vision-first)
source: docs/runbooks/research-reproduction.md (bundle rq1-commandcode)
| Nhánh | Slot | Pass | Calls |
|---|---|---|---|
| agent_llm_hybrid | 25 | 0,28 | — |
| agent_llm_vision_first | 25 | 0,24 | — |
| Tổng | 50 | chênh lệch 0,2; CI 95% [0,0; 0,6]; p = 0,65 | 468 |
[[/TABLE]]

[[FIG]]
path: diagrams/png/h3_11_rq1.png
caption: Hình 3.26. Kết quả RQ1: tỉ lệ hoàn thành hybrid so với vision-first kèm khoảng bất định
source: Nhóm thực hiện (vẽ từ bundle rq1-commandcode)
scale: 0.65
[[/FIG]]

### 3.5.4. Kết quả RQ2

Bundle `rq2-commandcode` gồm 60 slot, 15 calls, 0 blocked/errors. Mỗi arm ghi nhận 5 correct heal, 5 refusal và 0 false heal. Trên case twins (`taskboard_delete_twins_healed`), cả ba arm đều refuse 20/20 với verdict inconclusive qua gate refused; arm cascade tốn đúng 1 call/slot trên twins rồi vẫn refuse: leo thang có thật, không pass hình thức. Bảng 3.10 tóm tắt kết quả.

[[TABLE]]
caption: Bảng 3.10. Kết quả RQ2 (phục hồi trên giao diện đột biến)
source: docs/runbooks/research-reproduction.md (bundle rq2-commandcode)
| Arm | Correct heal | Refusal | False heal |
|---|---|---|---|
| Mỗi arm (3 arm) | 5 | 5 | 0 |
| Twins (mỗi arm) | — | 20/20 refuse | 0 |
| Tổng | 60 slot | 15 calls | 0 blocked/errors |
[[/TABLE]]

[[FIG]]
path: diagrams/png/h3_12_rq2.png
caption: Hình 3.27. Kết quả RQ2: phục hồi đúng, từ chối và phục hồi sai theo arm
source: Nhóm thực hiện (vẽ từ bundle rq2-commandcode)
[[/FIG]]

### 3.5.5. Kết quả RQ3

Bundle `rq3-stability-commandcode-2` gồm 50 slot, 181 calls, 0 blocked/errors. Oracle chấm: cascade 10/10, healing_replay 10/10, llm 4/10, static 5/10, strict 5/10; chi phí cascade 85 calls, llm 96 calls, còn lại 0. `cascade_agent` product pass 0,0 dù oracle 10/10: 5 slot verdict passed nhưng gate refused và 5 slot inconclusive, đúng luật gate (`product_passed = verdict == passed AND gate in (passed, None)`); đây là finding về độ khắt khe của gate, không phải lỗi chấm. `static_baseline` product pass 1,0 nhưng false pass 5/5: minh chứng không tin verdict của baseline thiếu assertion. Bảng 3.11 tóm tắt kết quả cùng hiệu chuẩn v8.

[[TABLE]]
caption: Bảng 3.11. Kết quả RQ3 và hiệu chuẩn
source: docs/runbooks/research-reproduction.md (bundle rq3-stability-commandcode-2 và calibration v8)
| Arm | Oracle | Product pass | Ghi chú |
|---|---|---|---|
| cascade_agent | 10/10 | 0,0 | Gate strict refused (5 passed + 5 inconclusive) |
| healing_replay | 10/10 | — | — |
| llm | 4/10 | — | 96 calls |
| static_baseline | 5/10 | 1,0 | False pass 5/5 |
| strict | 5/10 | — | — |
| Calibration v8 | 540/540 scorable, bound 0,0055 ≤ 0,01, 0 model calls | verified healing profile đủ điều kiện | production auto-healing vẫn provisional |
[[/TABLE]]

[[FIG]]
path: diagrams/png/h3_13_rq3.png
caption: Hình 3.28. Kết quả RQ3: oracle so với product pass theo arm và false pass của baseline
source: Nhóm thực hiện (vẽ từ bundle rq3-stability-commandcode-2)
[[/FIG]]

### 3.5.6. Thảo luận và hạn chế

Ba finding trên cho thấy nền tảng đo được đúng thứ cần đo: RQ1 chưa phân biệt được hai chế độ quan sát với cỡ mẫu hiện tại; RQ2 chứng minh leo thang và từ chối hoạt động, không có false heal; RQ3 phơi bày khoảng hở verdict-vs-oracle dưới gate strict và cảnh báo false pass của baseline thiếu assertion. Hạn chế gồm cỡ mẫu còn nhỏ ở RQ1, bound hiệu chuẩn v1 bị chặn bởi số family live-mapped (tối đa 2 units, bound tốt nhất 0,776 ở ceiling 0,01) và production auto-healing vẫn provisional chờ quyết định deployment riêng. Mọi số liệu đã qua recompute khớp bundle; phân tích không suy diễn ngoài bundle.

## 3.6. Kết chương

Chương này đã trình bày phân tích yêu cầu theo 51 FR, thiết kế tổng thể theo kiến trúc modular monolith với hợp đồng và port dùng chung, và thiết kế chi tiết cho bảy ca sử dụng theo cùng một khuôn: biểu đồ lớp cho thiết kế tĩnh, sơ đồ hoạt động hai phía cho thiết kế động, thực nghiệm tương ứng cho từng ca. Phần thực nghiệm bổ sung ảnh chụp từ phiên chạy thật để đối chiếu từng chức năng với giao diện, bên cạnh các bundle số liệu RQ1–RQ3. Toàn bộ hình trong chương đều dùng lớp đã khai báo ở biểu đồ lớp tổng thể Hình 3.3; kết quả ở §3.5 là đầu vào trực tiếp cho phần Kết luận.
