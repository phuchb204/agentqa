# MỞ ĐẦU

Kiểm thử đầu-cuối cho ứng dụng web là lớp kiểm thử gần với trải nghiệm người dùng nhất nhưng cũng tốn kém nhất để duy trì. Kịch bản truyền thống gắn chặt vào bộ định vị phần tử nên dễ gãy khi giao diện thay đổi, đồng thời hiện tượng lúc đạt lúc không gây nhiễu cho tích hợp liên tục. Sự phát triển của mô hình ngôn ngữ lớn và computer-use agent mở ra hướng mô tả kịch bản bằng ngôn ngữ tự nhiên và để agent tự quan sát, quyết định và kiểm chứng trên trình duyệt thật. Tuy vậy, các đánh giá trên website thật cho thấy khoảng cách giữa kết quả phòng thí nghiệm và khả năng sử dụng thực tế vẫn lớn, trong khi chi phí token và độ tin cậy của kết luận là các biến số chưa được đo đầy đủ.

Đồ án xây dựng AgentQA, một nền tảng kiểm thử web bằng AI agent có khả năng đo lường được. Mục tiêu của đồ án gồm: (i) thực thi kịch bản mô tả bằng ngôn ngữ tự nhiên trên trình duyệt thật và kết luận đạt hoặc không đạt dựa trên bằng chứng; (ii) chống chịu với thay đổi giao diện ở mức độ nhất định thông qua phục hồi định vị có kiểm soát và đo được; (iii) ghi nhận đầy đủ chi phí, độ ổn định và khả năng tái lập để so sánh định lượng giữa các phương án quan sát, chính sách và baseline.

Đối tượng của đồ án là ba ứng dụng benchmark do nhóm vận hành (`taskboard`, `shopflow`, `canvasdesk`) cùng hệ đột biến giao diện có đáp án chuẩn và oracle chấm độc lập. Phạm vi gồm thiết kế và triển khai nền tảng as-built (API, worker, browser supervisor, scheduler, evaluator, web UI, CLI/CI trên PostgreSQL và artifact store) và ba thực nghiệm RQ1–RQ3. Đồ án không đặt mục tiêu vận hành SaaS công khai, phân quyền đa tổ chức phức tạp hay huấn luyện mô hình cục bộ.

Phương pháp của đồ án gồm khảo sát tài liệu, thiết kế theo hợp đồng và port, triển khai theo module và đánh giá bằng thực nghiệm có đối chứng. Mọi kết luận định lượng đều dựa trên bundle đo có digest và recompute đối chiếu được; kết quả âm tính và provisional đều được giữ lại và trình bày cùng hạn chế.

Bảng 0.1 chia việc theo chức năng thay vì theo tầng: mỗi thành viên nhận trọn một chức năng và tự triển khai đủ các tầng của chức năng đó, gồm màn hình web, endpoint API, xử lý nghiệp vụ, lược đồ dữ liệu, kiểm thử tự động và phần thực nghiệm tương ứng. Hợp đồng dữ liệu, port dùng chung (Bảng 3.4) và hạ tầng nền như PostgreSQL, artifact store do cả nhóm cùng chốt, review chéo và chỉ đổi khi cả ba thống nhất.

[[TABLE]]
caption: Bảng 0.1. Phân công thực hiện của nhóm (chia theo chức năng: mỗi thành viên làm trọn một chức năng từ giao diện, API, xử lý đến dữ liệu và kiểm thử)
widths: 2.4,2.8,4.0,4.4,2.4
size: 11
| Thành viên | MSSV | Chức năng phụ trách (fullstack) | Các tầng tự triển khai | Minh chứng |
|---|---|---|---|---|
| Hoàng Bảo Phúc | B22DCCN626 | Chức năng 1 (UC-02, UC-04) — Chạy ca kiểm thử: engine thực thi, quan sát và chính sách, vòng đời run, trace và chi phí (FR §6, §7, §11, §12) | Web: trang chạy ca, theo dõi theo bước · API: submit_run, get_state, cancel, event stream · Xử lý: scheduler lease, RunWorker, AgentRunner, Observation, Executor, policy LLM và cascade · Dữ liệu: bảng run, step, queue, CallReceipt, artifact | Mã agent và trang chạy ca; Hình 3.7, 3.8, 3.11, 3.12; RQ1 (Bảng 3.9) |
| Đậu Ngọc Nghĩa | B22DCCN602 | Chức năng 2 (UC-03, UC-05) — Kiểm chứng, kết luận và phục hồi: assertion, verdict/gate, replay, healing, đánh giá phục hồi trên biến thể (FR §8, §9) | Web: màn hình kết luận, bằng chứng, báo cáo phục hồi · API: checkpoint, evidence, verdict, healing · Xử lý: Verifier, Gate strict, Healer, IdentityPort, oracle, hệ đột biến · Dữ liệu: bảng assertion, verdict, evidence, healing, CalibrationReceipt | Mã verify và màn hình kết luận; Hình 3.9, 3.10, 3.13, 3.14; RQ2 (Bảng 3.10) và hiệu chuẩn v8 |
| Hoàng Bình Minh | B22DCCN530 | Chức năng 3 (UC-01, UC-06, UC-07) — Tác giả ca, quản trị dự án và thí nghiệm/báo cáo: soạn ca, revision, manifest, recompute (FR §5, §10, §13, §14) | Web: workspace, editor ca, bộ ca, so sánh lượt chạy, báo cáo · API: CRUD case, revision, suite, manifest, bundle; CLI, callback CI · Xử lý: recompute bundle, ba benchmark app · Dữ liệu: bảng workspace, revision, suite, manifest, bundle, artifact store | Mã platform, web, CLI và ba benchmark app; Hình 3.1, 3.2, 3.5, 3.6, 3.15–3.18; RQ3 (Bảng 3.11) |
[[/TABLE]]
