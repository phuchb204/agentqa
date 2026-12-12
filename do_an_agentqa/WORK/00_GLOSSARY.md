# 00 — GLOSSARY GÓI `do_an_agentqa_v3`

> Nguồn chuẩn cho bản báo cáo mới. Kế thừa tên từ gói cũ, cập nhật theo repo as-built 10/2026. Mọi chương/hình/bảng phải khớp file này.

## 1. Tên chuẩn

| Thuật ngữ | Dạng chuẩn trong báo cáo | Ghi chú |
|---|---|---|
| AgentQA | AgentQA | Không dịch |
| AI agent | AI agent | Thống nhất, không viết "AI Agent" |
| LLM | LLM | Mô hình ngôn ngữ lớn |
| computer-use agent | computer-use agent | Agent điều khiển trình duyệt như người dùng |
| Jev | Jev | Mô hình quyết định System One; bản mới chạy qua OpenCode Zen (`jev-1.13-free`) và Command Code (`typesafe/jev`) |
| Choice / Noul / Score | Choice, Noul, Score | Ba primitive của Jev |
| Cascade | cascade Jev–LLM | Jev quyết định đóng, LLM sinh văn bản; leo thang khi thiếu tự tin |
| Escalation | escalation (leo thang) | Chuyển quyết định sang LLM khi Jev thiếu tự tin/lỗi |
| Hybrid observation | quan sát hybrid | Văn bản ngữ nghĩa mặc định, ảnh chỉ khi cần theo quy tắc |
| Vision-first | vision-first | Ảnh làm nguồn quan sát chính (nhánh đối chứng RQ1) |
| Accessibility tree (a11y) | cây trợ năng (a11y) | Nguồn ngữ nghĩa chính của quan sát |
| Self-healing locator | tự phục hồi định vị | Tìm lại phần tử khi locator cũ hỏng |
| Mutation (UI) | đột biến giao diện | Thay đổi có kiểm soát để thử độ bền; đối tượng RQ2 |
| Ground truth | ground truth (đáp án chuẩn) | Kịch bản gốc + kỳ vọng đúng |
| Assertion | assertion (khẳng định kiểm thử) | Điều kiện kiểm chứng của ca |
| RunTrace | RunTrace | Bản ghi một lần chạy (chuỗi bước, assertion, token, phiên bản) |
| Fail-closed | fail-closed | Không đủ tự tin/dữ liệu bất thường thì chuyển dự phòng, không hành động liều |
| False heal / False pass | false heal / false pass | Phục hồi nhầm phần tử; kết luận đạt sai không bằng chứng |
| RunService / RunWorker | RunService / RunWorker | API nhận và xếp hàng run; worker thực thi (Platform) |
| AgentRunner | AgentRunner | Vòng lặp agent trong worker (`src/agentqa/agent/planning/runner.py`) |
| BrowserReadPort / BrowserActionPort | BrowserReadPort / BrowserActionPort | Port đọc và port hành động trên trình duyệt |
| IdentityPort | IdentityPort | Port giải quyết danh tính phần tử |
| VerificationPort | VerificationPort | Port kiểm chứng độc lập |
| GenerativeModelPort / DecisionModelPort | GenerativeModelPort / DecisionModelPort | Port gọi LLM sinh và Jev quyết định |
| Verdict / Gate | verdict / gate | Kết luận kiểm chứng và cổng quyết định cuối |
| Flaky test | flaky test | Lúc đạt lúc không dù mã không đổi |
| PTTK | PTTK | Phân tích và thiết kế (tên Chương 3) |
| RQ1, RQ2, RQ3 | RQ1, RQ2, RQ3 | Ba câu hỏi nghiên cứu |
| PTIT | HỌC VIỆN CÔNG NGHỆ BƯU CHÍNH VIỄN THÔNG | Ghi trên bìa |
| GVHD | PGS. TS. Nguyễn Mạnh Hùng | Giảng viên hướng dẫn |

## 2. Tên sản phẩm/công nghệ (viết đúng chính tả gốc)

Playwright · Chromium · PostgreSQL 18 · SQLAlchemy · Alembic · FastAPI · React 19 · TanStack · Radix · Monaco · ECharts · Pydantic v2 · pytest · uv · pnpm · OpenCode Zen System One · OpenCode Go Chat Completions · Command Code · `deepseek-v4.1-flash` · `jev-1.13-free` · `typesafe/jev` · WebArena · Mind2Web · WebVoyager · SeeAct · Agent-E · Online-Mind2Web · Selenium · Cypress.

## 3. Dữ liệu dùng chung (as-built 10/2026)

| Dữ liệu | Giá trị chuẩn | Nguồn |
|---|---|---|
| Kiến trúc | Modular monolith: API, worker, browser supervisor, scheduler, evaluator; PostgreSQL là nguồn sự thật | `docs/architecture.md:11` |
| Yêu cầu | 51 FR, 12 NFR, 24 AC | `docs/specs/product-spec.md`, `docs/README.md` |
| Route mô hình | OpenCode Go `deepseek-v4.1-flash`; OpenCode Zen `jev-1.13-free`; Command Code chat + systemone | `src/agentqa/models/routes.py:38-57` |
| Profile cascade hiện tại | confidence_min 0.6; p_max_min 0.5; margin_min 0.2; progress_stop 0.9; max_steps 24; stuck_after 3 | `src/agentqa/agent/policies/profiles.py:8-27` |
| Quan sát | Semantic/hybrid/vision-first theo profile versioned; không còn ngân sách cứng 8 KB | `docs/design/execution-and-models.md:68,72` |
| Benchmark | 3 app `taskboard`, `shopflow`, `canvasdesk`; mutation + oracle + scoring | `benchmarks/apps`; `docs/design/experiments-and-evaluation.md:16-22` |
| Kết quả đưa vào báo cáo | RQ1 v3 (50 slot, 468 calls); RQ2 v3 (60 slot, 15 calls); RQ3 v2 (50 slot, 181 calls); calibration v8 (540/540, bound 0.0055) | `docs/runbooks/research-reproduction.md` |
| Test tự động | 158 file `test_*.py` | Đếm ngày 23/10/2026 |
| Thành viên (bìa) | Hoàng Bảo Phúc (B22DCCN626); Hoàng Bình Minh (B22DCCN530); Đậu Ngọc Nghĩa (B22DCCN602) | Kế thừa gói cũ 25/09/2026 |
| Stack | Python 3.13, FastAPI, PostgreSQL 18, React 19, pnpm | `docs/architecture.md:42-51` |

## 4. Quy ước trình bày (theo góp ý của thầy)

- Đề mục không phải câu hỏi, không dấu chấm cuối, không chú dẫn trong tiêu đề.
- Trích dẫn `[n]` đặt trước dấu câu; hình/bảng có caption "Hình X.Y"/"Bảng X.Y".
- Mở đầu/Kết luận và giới thiệu chương: câu đơn đủ chủ–vị.
- Không xưng "tôi/em"; chỉ dùng "đồ án"/"nhóm thực hiện".
- Số liệu không nguồn chỉ ghi khi là giả định, kèm chữ "(giả định)".
- **BD lớp là hợp đồng:** mọi participant trong sơ đồ tuần tự phải có trong BD lớp với stereotype `<<class>>` / `<<interface>>` / `<<external system>>`; actor người dùng đứng riêng, không tính là lớp.
- **Message chỉ dùng phương thức đã khai báo trong BD lớp**, đúng tên và chữ ký.
- **Phạm vi tuần 9:** giữ bảy sơ đồ hoạt động và ba sơ đồ tuần tự thiết kế của ba mô-đun minh họa theo tài liệu môn học và yêu cầu vẽ lại toàn bộ biểu đồ. Sơ đồ tuần tự nêu rõ tiểu luồng được mô tả; không dùng nó để ngầm mô tả các bước ngoài phạm vi hình.

## 5. Changelog

| Ngày | Phần | Thay đổi | Lý do | Ảnh hưởng |
|---|---|---|---|---|
| 23/10/2026 | Toàn gói | Tạo gói mới `do_an_agentqa_v2` | Không sửa gói cũ | — |
| 23/10/2026 | Glossary | Cập nhật provider, profile cascade, quan sát, stack, benchmark, kết quả RQ | Repo as-built 10/2026 | Ch1 §1.5, Ch2 §2.3.3/§2.4/§2.7, toàn bộ Ch3 |
| 23/10/2026 | Xuất bản | Xuất `OUTPUT\Bao_cao_AgentQA_2026.docx` (Mở đầu + 3 chương + Kết luận + Phụ lục A + TLTK; 21 hình, 19 bảng) | Hoàn thành bản mới | Không sửa gói cũ |

| 24/10/2026 | Xuất bản | Bỏ note (Nguồn: ...) dưới mọi hình/bảng trong script xuất (chỉ sửa note này) | Lần xuất sau không còn note nguồn |
| 24/10/2026 | Mở đầu | Đồng bộ 3 chỗ user sửa tay trong Word: bỏ tháng 10/2026, bỏ chạy theo manifest versioned, xóa 2 đoạn (Bố cục quyển + trỏ Bảng 0.1); TLTK không đổi | Nguồn markdown khớp file Word |
| 24/10/2026 | Toàn quyển | Xóa toàn bộ dấu vết tháng 10/2026 khỏi nội dung báo cáo (as-built dating, ngày đối chiếu/ truy cập) + vẽ lại Hình 1.2; giữ nhật ký ngày trong file WORK nội bộ | File Word vá trực tiếp, giữ nguyên định dạng tay của user |
| 24/10/2026 | Phụ lục A | Sửa file nguồn: bọc 4 bảng truy vết trong [[TABLE]], sửa chữ Kirin thành bắt buộc; vá trực tiếp Word (file đã đổi tên Báo_cáo_tuần_5.docx): 4 bảng markdown thành bảng thật + sửa câu dẫn | Nguồn và Word khớp; xuất sau không lỗi |
| 24/10/2026 | Phụ lục A | Viết lại văn phong học thuật (bảng đối chiếu thay giọng hướng dẫn AI); sửa 2 câu dẫn trong Ch3; vá trực tiếp Word | Nguồn và Word khớp |
| 24/10/2026 | Phụ lục A | Xóa hẳn phụ lục (nguồn + Word + script); vá nhầm xóa lố, dựng lại toàn bộ từ nguồn đã đồng bộ | Kiểm tra 0 tồn dư phụ lục/ngày/note nguồn |



## 6. Chuẩn tuần 9 — 15/11/2026

- Các lớp GD, DAO và phương thức tiếng Việt là **giả định thiết kế**, không đồng nhất với lớp Python as-built. Chuẩn chữ ký mô hình là audit_week9/model_contracts.json và diagrams/vp_spec_week9; từng view của cùng lớp phải dùng đúng chữ ký đó.
- Tên thật đã đối chiếu: RunService.submit(request: SubmitRequest): SubmitOutcome; RunWorker.run_once(): WorkerSummary hoặc None; RunWorker.run_until_idle(max_jobs: int = 10): list[WorkerSummary]; AgentRunner.run(): AgentRunOutcome; IdentityPort.resolve/rank theo contracts/ports.py.
- ExecutionStatus là trạng thái thực thi; Verdict là kết luận kiểm chứng; GateResult là kết quả cổng. Không dùng passed/failed của verdict thay enum thực thi. Các trạng thái cuối vẫn được lưu, không có chuyển trạng thái tự xóa record.
- UML dùng String/Float/Boolean và [] làm ký pháp mô hình; khi đối chiếu Python tương ứng str/float/bool và list. None nghĩa là không trả dữ liệu; UUID là định danh. Không thêm tham số giả cho hàm không nhận tham số.
- RunTrace có id và runId; một Run có tối đa một RunTrace tổng hợp trong view rút gọn. ERD dùng unique(runId), quan hệ 0..1. Một TestCase mới có thể chưa có Revision, vì vậy quan hệ 0..*.
- RQ1: sản phẩm đạt hybrid 7/25 = 0,28, vision-first 6/25 = 0,24; oracle 16/25 và 19/25. Chênh lệch sản phẩm 0,04; không đồng nhất với estimate 0,2 trên 5 khóa oracle. Không kết luận tương đương/không kém hơn từ phép ghép cặp bị ghi đè lượt lặp.
- RQ2: bốn nhánh × 15 slot = 60; ba nhánh có phục hồi mỗi nhánh 5 đúng, 5 từ chối, 0 sai; strict_replay không thử phục hồi. Twins tổng 20 slot, 5 mỗi nhánh. RQ3: năm nhánh × 10 slot; giữ riêng product và oracle.
- 43 UML gồm đủ 41 hình cũ và hai view lớp bổ sung 3.7a/3.13a; 3 biểu đồ RQ vẽ từ dữ liệu gốc. Hình chụp thật và hai hình công nghệ trích nguồn không biến thành UML.

### Danh mục lớp và phương thức mô hình

| Lớp | Phương thức chuẩn |
|---|---|
| GDChinh | `+moSoanCa() : None` |
| GDSoanCa | `+luu(content: CaseContent) : Revision` |
| Validator | `+kiemTra(content: CaseContent) : ValidationResult` |
| TestCase | `+getRevision(id: UUID) : Revision` |
| Revision | `+luu(content: CaseContent) : Revision`; `+promote(id: UUID) : Revision` |
| GDChayCa | `+submit(request: SubmitRequest) : SubmitOutcome`; `+hienThi(outcome: SubmitOutcome) : None` |
| RunService | `+submit(request: SubmitRequest) : SubmitOutcome` |
| RunWorker | `+run_once() : WorkerSummary hoặc None` |
| AgentRunner | `+run() : AgentRunOutcome` |
| RunDAO | `+submitRun(request: SubmitRequest) : SubmitOutcome`; `+kiemTra(request: SubmitRequest) : ValidationResult`; `+luu(run: Run) : UUID` |
| Run | `+ganDuLieu(request: SubmitRequest) : None`; `+getTrace(id: UUID) : RunTrace` |
| Verdict | Dữ liệu/giá trị |
| GDBanGhi | `+xem(runId: UUID) : RunTrace` |
| RunTrace | `+nap(runId: UUID) : RunTrace`; `+getReceipt(runId: UUID) : CallReceipt[]` |
| Evidence | `+doc(ref: String) : Evidence` |
| ArtifactStore | `+docVatChung(ref: String) : Bytes hoặc None` |
| GDCauHinh | `+luu(config: PolicyConfig) : PolicyProfile`; `+hienThi(profile: PolicyProfile) : None` |
| PolicyProfile | `+capNhat(config: PolicyConfig) : None`; `+kiemTra() : ValidationResult`; `+getNguong(id: UUID) : PolicyConfig` |
| RouteModel | `+kiemTra(routeId: UUID) : Boolean` |
| PolicyDAO | `+luuCauHinh(config: PolicyConfig) : PolicyProfile`; `+luu(profile: PolicyProfile) : UUID` |
| GDBienThe | `+sinh(request: MutationRequest) : Mutation`; `+ghi(result: HealingResult) : UUID`; `+hienThi(id: UUID) : None`; `+danhGia(request: HealingRequest) : HealingResult` |
| Mutation | `+sinh(request: MutationRequest) : Mutation` |
| HealingRecord | `+ganDuLieu(result: HealingResult) : None`; `+kiemTra() : ValidationResult` |
| IdentityPort | `+resolve(descriptor: TargetDescriptor, context_key: String) : CandidateProof[]`; `+rank(candidates: CandidateProof[], descriptor: TargetDescriptor) : CandidateProof[]` |
| HealingDAO | `+ghiHeal(result: HealingResult) : UUID`; `+luu(record: HealingRecord) : UUID` |
| Verifier | `+danhGia(request: CheckpointRequest) : AssertionResult[]` |
| Gate | `+apCong(input: GateInput) : GateResult` |
| GDMaTran | `+chay(manifest: Manifest) : Bundle` |
| Manifest | `+kiemTra() : ValidationResult` |
| MatrixRun | `+chay(manifest: Manifest) : Bundle` |
| Scheduler | `+lapLich(manifest: Manifest) : Slot[]` |
| GDPhanTich | `+tinhLai(bundle: Bundle) : Metrics`; `+soSanh(old: Metrics, new: Metrics) : Comparison` |
| Bundle | `+kiemTraDigest() : Boolean` |
| Scoring | `+tinhDiem(bundle: Bundle) : Metrics` |
| Oracle | `+kiemTra(trace: RunTrace, truth: OracleSpec) : OracleResult` |
| BenchmarkApp | Dữ liệu/giá trị |
| Healer | `+phucHoi(request: HealingRequest) : HealingResult` |
| TraceStore | `+luu(trace: RunTrace) : None` |

### Changelog tuần 9

| Ngày | Phần | Thay đổi | Lý do | Ảnh hưởng |
|---|---|---|---|---|
| 15/11/2026 | Toàn quyển | Sửa nhận xét tuần 8; xuất riêng tuần 9 | Người dùng yêu cầu và duyệt kế hoạch | Giữ nguyên file OUTPUT tuần 8 |
| 15/11/2026 | UML | Bổ sung chữ ký, xử lý trước trả về, sửa vai trò/quan hệ, vẽ lại 43 view bằng skill cập nhật | Nhận xét thầy và kiểm tra mô hình | Đồng bộ Ch3, giao tiếp, hoạt động, tuần tự |
| 15/11/2026 | RQ1–RQ3/Kết luận | Sửa chỉ số, mẫu số, diễn giải, biểu đồ và hạn chế | Đếm độc lập 160 slot, đọc thuật toán ghép cặp | Không chạy lại live hoặc sửa repo AgentQA |
| 15/11/2026 | Xuất bản | Sửa bảng escape, danh mục đủ caption, TOC/PAGEREF, số trang qua trang ngang | Kiểm tra Word và PDF phân trang | Bản cuối có field cập nhật sẵn |

| 16/11/2026 | Hình tuần 9 | Sửa hình học của 43 UML và thay vào báo cáo; giữ nguyên 13 ảnh khác | Phản hồi trực quan của người dùng | Không đổi tên, thuộc tính, phương thức, thông điệp hoặc quan hệ; không thêm liên kết actor từ phác thảo bố cục |
