# Nghiên cứu và quyết định sửa tuần 9

Ngày đối chiếu: 15/11/2026. Nguồn ưu tiên: bản Word tuần 8, hai ảnh nhận xét trong hội thoại, tài liệu môn học, mã nguồn và bundle đã có. Người dùng duyệt kế hoạch bằng “ok”.

## 1. Nguồn và kết luận quan trọng

| Kết luận | Nguồn và vị trí |
|---|---|
| Phương thức phải có đầu vào/đầu ra; lời gọi có lớp nhận và xử lý trước phản hồi | Nhận xét thầy trong hai ảnh người dùng gửi; PDF bài giảng, trang PDF 78, 83–91, 96–112; trích xuất đầy đủ phần liên quan tại audit_week9/giao_trinh_tr72_113.txt |
| Có thể đề xuất tên phương thức phân tích/thiết kế theo trách nhiệm, không phải mọi tên đều là lớp triển khai | PDF bài giảng trang 78: bước 3 đề xuất phương thức, xác định tham số đầu vào/đầu ra và gán trách nhiệm; trang 96–112: thiết kế tĩnh/động và DAO |
| RunService thực tế dùng submit(request: SubmitRequest): SubmitOutcome | D:/WORK/AgentQA/src/agentqa/platform/runs/service.py:132; SubmitRequest tại dòng 49 và SubmitOutcome tại dòng 98; bảng chữ ký trích từ AST trong audit_week9/repo_signatures.json |
| Worker thực tế dùng run_once(): WorkerSummary hoặc None và run_until_idle(max_jobs: int): list[WorkerSummary] | src/agentqa/platform/runs/worker.py:63,86; run_once claim, load, execute, finalize, release; không có claimJob trên lớp này |
| AgentRunner thực tế dùng run(): AgentRunOutcome; cấu hình được truyền khi khởi tạo, không bổ sung tham số giả | src/agentqa/agent/planning/runner.py:95; AST lưu trong audit_week9 |
| IdentityPort.resolve/rank có tham số và kết quả cụ thể | src/agentqa/contracts/ports.py:48–50; kiểu String và [] trong UML là ký pháp mô hình tương ứng str/list |
| ExecutionStatus, Verdict và GateResult khác nhau | src/agentqa/contracts/runs.py:15–43; không đồng nhất succeeded với passed hoặc gate passed |
| Word và markdown khớp phần thân trước khi sửa | So sánh văn bản Word tuần 8 với bản xuất thử từ nguồn; audit_week9/source_word_diff.txt rỗng; bản thử lưu tại audit_week9/source_week8.docx |
| Lỗi bảng CLI do tách dấu gạch đứng đã escape | export_docx.py:274 dùng split đơn giản; export_week9.py dùng regex bỏ qua dấu gạch đứng được escape, kiểm số cột trước xuất |
| Danh mục hình thiếu hình phụ và có một hình UC-07 trùng | Caption Word và các block FIG nguồn; đã bỏ bản lặp Hình 3.18, tạo danh mục từ toàn bộ caption và bookmark/PAGEREF |

## 2. Phân biệt mô hình với triển khai

Các lớp GD, DAO và phương thức tiếng Việt là **giả định thiết kế** theo bài giảng và các kịch bản UC của bản tuần 8. Chúng được ghi rõ mức mô hình trong Chương 3. Đặc biệt RunDAO, PolicyDAO, HealingDAO không được tuyên bố là tên lớp đã tồn tại trong mã nguồn. Thiết kế DAO thể hiện giao dịch truy cập dữ liệu; bản triển khai sử dụng service/SQLAlchemy. Chỉ những phương thức đã có bằng chứng AST mới được mô tả là tên thật.

Nguồn chuẩn chữ ký mô hình: audit_week9/model_contracts.json và các file JSON chọn trong diagrams/vp_spec_week9. Các kiểu DTO được giải thích tại Bảng 3.5a, đầu mục 3.3. Không thêm kết quả chạy hoặc số liệu giả.

## 3. Kiểm chứng thực nghiệm

Các file metrics.json, slot-summary.json và analysis-settings.json được chép vào research_evidence_week9; không sửa kho AgentQA và không chạy lại thí nghiệm live.

| Phát hiện đã xác minh | Nguồn |
|---|---|
| RQ1 sản phẩm 7/25 so với 6/25; oracle 16/25 so với 19/25; calls 222 + 246 = 468 | rq1-observation-commandcode-3-1792647085/metrics.json, arms.*.product_pass_rate, oracle.known_true, usage.calls |
| Estimate 0,2 không phải chênh lệch sản phẩm 0,04 | Cùng file, comparisons[0]; primary_endpoints là oracle_task_success |
| Phép ghép cặp chỉ giữ 5 khóa, ghi đè lượt lặp | src/agentqa/platform/experiments/analysis.py:114–129, khóa (case_key, variant_token, data_row) và phép gán pairs[key]; comparisons[0].pairs = 5. Không dùng kết quả này để chứng minh tương đương hay không kém hơn trên đủ 25 slot mỗi nhánh |
| RQ2 có 4 nhánh, mỗi nhánh 15 slot; chỉ 3 nhánh thử phục hồi | rq2-healing-commandcode-3-1792645698/metrics.json, arms; strict_replay.healing.attempt_denominator.not_applicable = true |
| Ba nhánh có phục hồi mỗi nhánh 5 đúng, 5 từ chối, 0 sai; calls 10/0/5, đối chứng 0 | Cùng metrics.json, healing.*, usage.calls |
| Twins tổng 20 slot trên 4 nhánh, 5 mỗi nhánh | slots.jsonl của cùng bundle, nhóm theo arm_id và case_key chứa twins; phép đếm độc lập trong audit_week9/bundle_recount.json |
| RQ3 sản phẩm lần lượt 0; 0,5; 0,1; 1; 0,5; oracle 10/10,10/10,4/10,5/10,5/10 | rq3-stability-commandcode-2-1792404305/metrics.json; thứ tự cascade_agent, healing_replay, llm_agent, static_baseline, strict_replay |
| Hiệu chuẩn v8 540/540, bound 0,0055, production vẫn provisional | docs/runbooks/research-reproduction.md, mục Finding live v8; ghi rõ đây là nguồn runbook nội bộ, không phải chạy mới trong phiên sửa báo cáo |

## 4. Nguồn web bổ sung

- https://docs.cypress.io/app/references/launching-browsers — đọc 15/11/2026: Cypress hỗ trợ các họ Chrome/Firefox và WebKit thử nghiệm.
- https://docs.cypress.io/app/guides/multi-tab-testing — đọc 15/11/2026: nhiều tab qua tích hợp Puppeteer; sửa phát biểu tuyệt đối rằng Cypress chỉ dùng được một tab.
- https://opencode.ai/docs/zen/ và https://opencode.ai/en/zen — tra cứu 15/11/2026: nguồn của OpenCode Zen; sửa tác giả tham khảo số 29 từ OpenRouter sang OpenCode. Tên route/model trong báo cáo lấy từ cấu hình mã nguồn khảo sát, không khẳng định danh sách dịch vụ mới nhất.
- https://playwright.dev/python/docs/api/class-browsertype#browser-type-connect-over-cdp — đọc 15/11/2026: connect_over_cdp chỉ hỗ trợ Chromium và có mức tương thích thấp hơn giao thức Playwright gốc.
- https://www.selenium.dev/history/ — đọc 15/11/2026: Selenium bắt đầu năm 2004; phân biệt lịch sử dự án Selenium với thành phần WebDriver.

## 5. Thay đổi mô hình có chủ đích

- Bỏ lưu trữ khỏi actor vì thuộc biên AgentQA, giữ benchmark/provider là hệ thống ngoài.
- Bổ sung Revision giữa TestCase và Run; dùng UUID phù hợp định danh trong mã.
- Composition chỉ áp dụng TestCase–Revision và Run–RunTrace trong giả định vòng đời của mô hình; không chuyển toàn bộ association sang composition.
- Đổi UC-05 chấm oracle từ extend sang include vì đánh giá cần đáp án chuẩn. UC-02 đọc kết luận là tiểu mục của mục tiêu “chạy và đọc kết luận”.
- Giữ đủ 41 biểu đồ ban đầu và tách thêm hai view lớp: Hình 3.7a và 3.13a, tổng 43 UML. Các view chia sẻ chữ ký thay vì thu chữ hoặc bỏ lớp.
- Sửa Hình 1.2 đủ năm mô-đun; Agent và Verify phụ thuộc Contracts, không nối Agent nhập Verify.
- Hình 3.2/3.2a ghi rõ rút gọn, bố trí máy là giả định triển khai; không tuyên bố có ba máy vật lý thực tế.

## 6. Cách kiểm tra

Renderer được gọi với --strict, --quality-json và --resolved-spec. Không sửa mã skill hoặc làm lại eval skill. Kiểm chữ ký, số tham số lời gọi, tập hình được nhúng, block nguồn, bảng CLI và hash tuần 8 bằng verify_week9.py. Kiểm phân trang và field bằng LibreOffice trong profile riêng, xuất PDF để đọc và kiểm hình. Đếm trang thực tế bằng PyMuPDF; không dùng DocumentStatistics của LibreOffice khi cache chưa cập nhật.

Đã đếm độc lập từ slots.jsonl cho đủ 160 slot của ba bundle bằng audit_bundles_week9.py; số sản phẩm đạt, oracle đúng, lượt gọi và các counter phục hồi khớp metrics.json. Dữ liệu gốc, manifest.json và integrity.json được giữ trong research_evidence_week9. Phép đếm này không phải một lần chạy lại browser/model hoặc sửa thuật toán thống kê của kho AgentQA.
