# 01 — NGHIÊN CỨU (nguồn cho bản mới)

## 1. Nguồn nội bộ (repo `D:\WORK\AgentQA`, đọc ngày 23/10/2026)

| Nguồn | Kết luận dùng trong báo cáo |
|---|---|
| `docs/architecture.md:11` | Modular monolith: API, worker, browser supervisor, scheduler, evaluator; PostgreSQL là nguồn sự thật |
| `docs/architecture.md:42-51` | Python 3.13, PostgreSQL 18, FastAPI, React 19, TanStack, Radix, Monaco, ECharts, pnpm |
| `docs/architecture.md:168,174` | Benchmark 3 app; không đóng băng contracts v1 |
| `docs/specs/product-spec.md`, `docs/README.md:11` | 51 FR, 12 NFR, 24 AC |
| `docs/product-brief.md:56`, `src/agentqa/models/routes.py:38-57` | Hai route OpenCode (Go chat `deepseek-v4.1-flash`, Zen systemone `jev-1.13-free`) + hai route Command Code |
| `src/agentqa/agent/policies/profiles.py:8-27` | Profile cascade hiện tại: confidence 0.6, p_max_min 0.5, margin_min 0.2, progress_stop 0.9, max_steps 24, stuck_after 3 |
| `docs/design/execution-and-models.md:68,72` | Quan sát semantic/hybrid/vision-first theo profile versioned, không cố định 8 KB |
| `docs/design/contracts-and-dsl.md:168-184` | Ports: BrowserReadPort, BrowserActionPort, IdentityPort, VerificationPort, GenerativeModelPort, DecisionModelPort, EventSink/CallLedgerPort, ArtifactPort, SecretGrantPort, FixturePort, ClockPort/BudgetPort |
| `docs/design/verification-and-healing.md` | Verdict/gate tách khỏi agent; healing minh bạch, không che lỗi ứng dụng |
| `docs/design/platform-and-storage.md:10` | PostgreSQL + artifact store, lease/fence, queue, sự kiện |
| `docs/design/experiments-and-evaluation.md:16-22` | Benchmark/mutation/oracle/scoring; RQ1–RQ3 protocol |
| `docs/research-questions.md` | Ba RQ + nguyên tắc đối chứng (giữ nguyên văn yêu cầu, không chốt cỡ mẫu trong báo cáo) |
| `docs/runbooks/research-reproduction.md:270-295` + bundle `artifacts/research` | RQ1 v3: 50 slot (25/arm), pass 0,28 vs 0,24, chênh lệch 0,2, CI 95% [0,0; 0,6], p = 0,65, 468 calls; RQ2 v3: 60 slot, 15 calls, mỗi arm 5 correct heal / 5 refusal / 0 false heal, twins 20/20 refuse; RQ3 v2: 50 slot, 181 calls, oracle cascade 10/10, healing 10/10, llm 4/10, static 5/10, strict 5/10, cascade product pass 0 do gate strict, static false pass 5/5; calibration v8: 540/540 scorable, bound 0,0055 ≤ 0,01, 0 model calls, production auto-healing vẫn provisional |
| Đếm trực tiếp 23/10/2026 | 158 file `test_*.py`; `benchmarks/apps` có `taskboard/shopflow/canvasdesk`; không còn `apps/demo-site` |

## 2. Nguồn kế thừa từ gói cũ (chỉ dùng cho Ch1/Ch2 lý thuyết)

- `do_an_agentqa\WORK\03_CHUONG_1_base.md` (§1.1–§1.4, Bảng 1.1–1.2 giữ nguyên; §1.5 viết lại).
- `do_an_agentqa\WORK\03_CHUONG_2_base.md` (§2.1–§2.3 trừ §2.3.3, §2.5–§2.6 giữ nguyên; §2.3.3, §2.4, §2.7 viết lại).
- TLTK gói cũ (33 mục) đối chiếu lại trước khi đưa vào bản mới; bổ sung nguồn stack mới.

## 3. Quy tắc số liệu

- Mọi số RQ phải đối chiếu bundle gốc trước khi xuất bản; trình bày kèm khoảng bất định và hạn chế, giữ cả kết quả âm tính/provisional.
- Các số cũ (8 KB, max_steps 20, ngưỡng 0,8/0,8/0,6, 255 options, giá Jev cũ) không dùng lại khi mô tả as-built; nếu nhắc để so sánh phải ghi rõ "bản v0.1.1 tháng 9/2026".

## 4. Nguồn “các bước đã học” (bắt buộc cho Ch3 bản tuần 8)

Nguồn: `D:\WORK\PTTK\TÀI LIỆU MÔN HỌC\BG HP TTTN 2 CNPM 2020 final.pdf` (235 trang, đọc ngày 13/11/2026, trích C3–C4 vào `C:\Users\HoangPhuc\AppData\Local\Temp\opencode\c3_c4.txt`).

- Ch3 thu thập: B1 liệt kê từ khóa theo 3 nhóm (con người / hoạt động / vật-đối tượng) → B2 gộp nhóm → B3 lập bảng glossary (PDF tr.56–57); mô tả tự nhiên 5 bước: mục đích → phạm vi (ai được làm gì) → hoạt động nghiệp vụ từng chức năng → đối tượng + thuộc tính → quan hệ số lượng (tr.58–61).
- Usecase: tổng quan 3 bước (đề xuất actor kể cả actor gián tiếp + kế thừa actor, đề xuất UC từ chức năng, mịn hóa/gộp UC trùng) + chi tiết 4 bước (trích UC con theo giao diện, phân rã, xác định include/extend/generalization, gộp UC trừu tượng); tên UC phải là động từ hành động của actor (tr.62–67).
- Kịch bản: mỗi UC chính 1 kịch bản chuẩn + n ngoại lệ; ghi actor, tiền/hậu điều kiện, từng bước chi tiết (giao diện hiện gì, user nhập gì) (tr.68–71).
- Lớp thực thể phân tích: trích danh từ 5 bước (đoạn văn → danh từ → đánh giá lớp/thuộc tính/loại bỏ → quan hệ số lượng 1-1/1-n/n-n với lớp trung gian → quan hệ đối tượng kế thừa/aggregation/composition) (tr.72–76).
- Lớp biên + điều khiển: mỗi giao diện → 1 lớp biên (thuộc tính in/out/sub), mỗi xử lý dưới hệ thống → 1 phương thức gán cho thực thể theo nguyên tắc output trước input sau (tr.76–82).
- Hoạt động phân tích: trạng thái (mỗi chờ giao diện = 1 trạng thái) + kịch bản v2 (mỗi bước là hành động của 1 lớp trong BD lớp) + BD giao tiếp → chuyển thành BD tuần tự (tr.83–91).
- Thiết kế (Ch4 slide → đưa vào Ch3 báo cáo): thực thể 4 bước (thêm id, kiểu dữ liệu, association→aggregation/composition, thuộc tính đối tượng) (tr.92–93); CSDL 5 bước (lớp→tbl, bỏ thuộc tính đối tượng, giữ quan hệ số lượng, PK/FK, loại bỏ dư thừa/dẫn xuất) (tr.94–95); tĩnh per modul (giao diện → lớp giao diện + DAO interface + thực thể liên quan) (tr.96–102); động per modul (hoạt động mỗi hành động = 1 phương thức trong BD lớp + kịch bản v3 + tuần tự thiết kế qua DAO) (tr.103–112); triển khai (gói model/dao/view + máy cài đặt) (tr.113).

## Khảo sát ban đầu tuần 9 — 15/11/2026

- Kiểm kê trực tiếp WORK/diagrams/vp_spec/*.json: 41 UML (12 class, 11 activity, 4 state, 4 usecase, 3 communication, 3 sequence, 2 package, 1 ERD, 1 deployment).
- Bao_cao_tuan_8.docx: 543 đoạn, 19 bảng, 55 hình, kiểm bằng python-docx ngày 15/11/2026; khác số ghi ở checklist cũ.
- D:/WORK/AgentQA/src/agentqa/platform/runs/service.py:134 khai báo submit(request: SubmitRequest) -> SubmitOutcome; worker.py:63 khai báo run_once() -> WorkerSummary | None. Tên submitRun()/claimJob() trong báo cáo cần truy vết và phân biệt mô hình với triển khai.
- h3_70_seqdes_uc02.json: submit → submitRun() → đóng gói → trả về, chưa thể hiện phương thức xử lý có căn cứ; khớp nhận xét thầy ở ảnh 2.
- Danh mục hình Word thiếu các hình bổ sung 3.2a, 3.3a/b, 3.8a–e, 3.12a–e, 3.14a–e; export_docx.py dùng danh sách tĩnh.
- Bảng CLI trong Word bị mất lựa chọn chứa dấu |; export_docx.py:274 tách cột bằng split đơn giản.
- RQ1 trong mục 3.5.3 và Kết luận: tỉ lệ 0,28 và 0,24 nhưng chênh lệch ghi 0,2; phải xác minh bundle, đơn vị và tập tính trước khi sửa. Chưa kết luận thống kê ghép cặp sai chỉ từ hai tỉ lệ tổng hợp.
- Cần kiểm lại mô tả năm gói/lớp tổng thể và quy tắc lớp tập con với spec thực tế; không tự chuyển association thành composition chỉ vì đổi pha thiết kế.
- Đã đọc skill vp-uml-diagrams cập nhật cùng spec-format, layout-quality, style-guide tại C:/Users/HoangPhuc/.config/opencode/skills/vp-uml-diagrams/ và skill docx tại cùng thư mục skills.

Đây là khảo sát đầu; chưa phải nghiệm thu. Đọc toàn quyển, kiểm nguồn và kiểm hình ở kích thước chèn tiếp tục sau khi duyệt kế hoạch.
