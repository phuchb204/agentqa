# 21/12 · BẢN CẤP TỐC PHẢN BIỆN THỬ

**Hoàng Bảo Phúc · AgentQA · Trang 1/4 — Hiểu đồ án từ số 0**

**Lộ trình tối nay:** 25 phút trang 1, 45 phút trang 2, 45 phút trang 3, 35 phút trang 4, sau đó tập trả lời thành tiếng 20 phút. Nếu ít thời gian, tập 4 câu in đậm ở từng trang và thuộc số liệu trang 4.

## 1. Học thuộc ý, rồi nói bằng lời mình

**Hỏi: Đồ án em làm gì? Phần em phụ trách là gì?**

> AgentQA là nền tảng kiểm thử web tự động bằng AI Agent. Hệ thống hỗ trợ tạo ca kiểm thử, quan sát giao diện, thực hiện thao tác trên trình duyệt và đưa ra kết luận kiểm thử có bằng chứng. Em phụ trách UC-02 về chạy ca, UC-04 về cấu hình mô hình và tác tử, cùng RQ1 đánh giá hiệu quả quan sát lai.

**Ví dụ xuyên suốt:** Website Taskboard có chức năng tạo công việc. Ca kiểm thử yêu cầu đăng nhập, nhập tên “Viết báo cáo”, nhấn Thêm việc và kiểm tra danh sách xuất hiện đúng **một** việc có tên đó. AI giúp chọn thao tác, Playwright thực hiện, Verify kiểm tra kết quả thực tế.

| Từ khóa | Hiểu đơn giản |
|---|---|
| Test case | Mục tiêu, thao tác, dữ liệu và kết quả mong đợi. |
| Kiểm thử hồi quy | Chạy lại ca sau khi website thay đổi để tìm lỗi chức năng cũ. |
| LLM | Mô hình nhận thông tin, sinh đề xuất hành động. |
| AI Agent | Chương trình lặp quan sát → quyết định → hành động → đọc kết quả. |
| Playwright | Thư viện thao tác trình duyệt: click, fill, navigate. |
| Assertion | Điều kiện kiểm tra cụ thể. Ví dụ số công việc có tên trên bằng 1. |
| API | Cách giao diện gửi yêu cầu và nhận phản hồi từ backend. |
| Database | Nơi lưu ca, lượt chạy, công việc chờ, kết quả và cấu hình. |

## 2. Kiến trúc năm lớp [A — bắt buộc]

| Lớp | Chịu trách nhiệm |
|---|---|
| Contracts | Kiểu dữ liệu chung và giao diện giữa các thành phần. |
| Models | Kết nối và sử dụng các mô hình AI. |
| Agent | Quan sát, quyết định và thực thi hành động. |
| Verify | Kiểm chứng assertion, kết luận và điều kiện chấp nhận. |
| Platform | Giao diện, API, database, điều phối và thực nghiệm. |

**Hỏi: Tại sao tách Verify?** Vì Agent có thể chọn sai hoặc nghĩ đã hoàn thành. Verify phải đọc bằng chứng và kiểm điều kiện cố định từ ca, nhờ đó kết luận có căn cứ riêng. Báo cáo Hình 3.2, 3.3.

# 21/12 · UC-02 – từ nút Chạy đến kết luận

**Trang 2/4 — [A] Tập vẽ và kể lại luồng này không nhìn tài liệu.**

```text
Người dùng bấm Chạy → RunApi → RunService
                              ↓
                  PostgreSQL: snapshot + job
                              ↓
                   JobQueue → RunWorker
                              ↓
                 RunCoordinator → AgentRunner / ReplayRunner
                              ↓
                     Verify → Lưu kết quả
                              ↓
                   RunReadModel → giao diện
```

| Tên trong code/UML | Nói bằng lời dễ hiểu |
|---|---|
| RunApi | Nhận yêu cầu từ UI, kiểm quyền, gửi service. |
| RunService | Kiểm ca, môi trường, ghi snapshot và job; cấp run_id. |
| JobQueue | Danh sách công việc chờ trong DB, cấp quyền nhận việc. |
| RunWorker | Nhận việc, nạp dữ liệu, gọi coordinator, ghi kết quả và trả lease. |
| RunCoordinator | Chuẩn bị môi trường, chọn engine, gọi Verify. |
| AgentRunner | Quan sát, hỏi model, kiểm tra đề xuất và thực hiện. |
| RunReadModel | Đọc kết quả đã lưu cung cấp cho giao diện. |

**Hỏi: Vì sao HTTP 202?** API mới nhận yêu cầu và trả mã lượt. Test chạy nhiều bước nên worker xử lý nền độc lập. Người dùng đọc tiến độ/kết quả bằng mã đó.

**Hỏi: Snapshot là gì?** Bản cấu hình đã chốt của lượt, gồm revision ca, policy, môi trường và cấu hình chạy. Khi ca được chỉnh sau lúc gửi, worker vẫn có đầu vào đã xác định để đối chiếu.

**Hỏi: Lease và idempotency?** Lease là quyền giữ job có thời hạn, giúp phối hợp worker đồng thời. Idempotency dùng key và digest yêu cầu: cùng key/cùng nội dung nhận lại run_id; cùng key/khác nội dung báo xung đột.

## Ba kết quả hay bị hỏi nhầm

| Kết quả | Ví dụ tạo việc |
|---|---|
| Verdict | Kết luận từ assertion và bằng chứng. Có 1 việc đúng tên thì điều kiện đếm đạt. |
| Gate | Xét liệu verdict đủ điều kiện chấp nhận theo chính sách. Verdict đạt có thể vẫn bị gate từ chối khi lượt bị suy giảm. |
| Oracle | Bộ chấm nghiệp vụ độc lập của thực nghiệm, đối chiếu đáp án chuẩn trên ứng dụng. |

**Hỏi: AI click thành công có được coi là test pass?** Cần Verify kiểm tra trạng thái thực tế, completion proof, assertion bắt buộc và gate. Nếu click đã xảy ra nhưng có 2 việc mới, assertion count=1 thất bại.

**Khi thầy hỏi code:** mở `src/agentqa/platform/api/runs.py` → `runs/service.py` → `runs/worker.py` → `runs/coordinator.py`. Tập tìm `submit_run`, `submit`, `run_once`, `execute`. Hình 3.7 là lớp, Hình 3.8 là luồng gửi, worker chạy, đọc chi tiết.

# 21/12 · AI Agent, Hybrid và UC-04

**Trang 3/4 — [A] Hiểu hai trục: chế độ quan sát và chính sách quyết định.**

## 3. Quan sát và ra quyết định

| Chế độ | Hiểu và ví dụ |
|---|---|
| Semantic | Dữ liệu có cấu trúc như nút “Thêm việc”, ô nhập, vai trò, trạng thái. |
| Vision-first | Ảnh màn hình và marker giúp chọn mục tiêu có vị trí/hình dạng, như canvas không nhãn. |
| Hybrid | Ưu tiên dữ liệu ngữ nghĩa, bổ sung ảnh khi cần. |

**Hỏi: Hybrid khi nào chụp ảnh?** Khi đích có tham chiếu trực quan, đích liên quan canvas/ảnh/SVG, có ứng viên mơ hồ trong phạm vi mục tiêu, hoặc policy yêu cầu thêm ngữ cảnh. Hệ thống còn xét khả năng nhận ảnh của model. Set-of-Mark gắn mã lên vùng ảnh để ánh xạ về candidate.

**Hỏi: LLM và Jev Cascade khác nhau sao?** LLM sinh đề xuất bước. Cascade lập tập cặp hành động–đối tượng hợp lệ, dùng mô hình quyết định chọn cặp, kiểm độ tin cậy và khả năng phân biệt; nếu thiếu căn cứ có thể fallback LLM. Runner kiểm đề xuất; Verify chấm bằng chứng. RQ1 dùng cùng LLM cho cả ba nhánh quan sát.

## 4. Cấu hình UC-04

| Khái niệm | Hiểu nhanh |
|---|---|
| Provider | Nhà cung cấp AI (Google, OpenCode, OpenAI-compatible...). |
| Driver | Giao thức gọi API như `openai_chat`, `google_gemini`. |
| Connection | Cấu hình kết nối của workspace, endpoint/model và credential ref. |
| Binding | Chọn connection/model cho LLM và Decision độc lập. |
| BYOK | Người dùng cung cấp key riêng; backend mã hóa key dạng envelope. |
| Profile / Skill | Hồ sơ tác tử và quy trình QA tái sử dụng. |
| Plan / Build | Plan chỉ đọc, Build dùng công cụ theo quyền. |
| Allow / Ask / Deny | Cho phép, yêu cầu duyệt, hoặc từ chối công cụ. |

**Hỏi: Nếu người dùng đổi rule thành Allow trong Plan thì sao?** Backend `PermissionEvaluator` chặn cứng công cụ ghi/chạy/external trong Plan trước khi xét override. Điều này được thực hiện bằng code, tách khỏi lời hướng dẫn model.

**Hỏi: Key có được trả về UI?** UI chỉ thấy metadata và key_hint che bớt. Dịch vụ credential mã hóa data key bằng master key và mã hóa secret bằng data key. Backend giải theo quyền để gọi provider.

**Đường code:** `agent/observation/hybrid.py`, `agent/policies/cascade.py`, `platform/providers/service.py`, `platform/chat/permissions.py`. Hình 3.11 và 3.12 gồm các đường tạo kết nối/binding, skill, profile và rule quyền. React component, AES-GCM và HTTP driver là công nghệ/chi tiết có thể dùng AI hoặc thư viện hỗ trợ; phải hiểu cách tích hợp.

# 21/12 · RQ1 và lời tập nói nhanh

**Trang 4/4 — [A] Số liệu bắt buộc thuộc tối nay.**

RQ1 xem Hybrid có giảm tài nguyên trong khi giữ kết quả so với Vision-first. **12 ca × 5 lần lặp × 3 nhánh = 180 slot**, 60/nhánh, cùng policy LLM. Ba ứng dụng: Taskboard, Shopflow, Canvasdesk. Oracle chấm độc lập.

| Chỉ số | Hybrid | Vision-first | Semantic |
|---|---:|---:|---:|
| Oracle đạt | 26/60 | 21/60 | 28/60 |
| Gọi có ảnh | 43 | 295 | 0 |
| Thời gian TB (s) | 36,06 | 42,43 | 42,36 |
| Chi phí (USD/60 slot) | 0,4184 | 0,4426 | 0,4870 |

**Hỏi: Kết luận RQ1?** Hybrid giảm 85,4% lượt gọi có ảnh. Oracle cao hơn Vision-first **8,3 điểm phần trăm**, khoảng tin cậy 95% **[-3,3; +20,0]**, cận dưới -3,3 vượt biên -5 đã đặt. Đạt tiêu chí không kém hơn trong mẫu. Khoảng chứa 0 nên chưa đủ bằng chứng vượt trội. Thời gian/chi phí ghi nhận giảm khoảng 15% và 5,5%.

**Hỏi: Semantic đạt cao nhất, Hybrid có ý nghĩa gì?** Đúng, Semantic có 28/60; nhiều ca đủ dữ liệu ngữ nghĩa. Ở hotspot không nhãn, Vision 5/5, Hybrid 4/5, Semantic 2/5. Hybrid giảm sử dụng ảnh, vẫn giữ khả năng bổ sung khi cần. Kết luận tùy bộ ca. Shopflow Hybrid/Vision đều 0/20; cần nghiên cứu thêm chất lượng agent.

## Sáu slide của mày – mỗi ý nói 20–30 giây

| Slide | Lời nói trọng tâm |
|---|---|
| 06 | Em tách LLM/Decision, provider connection và binding; profile và quyền theo workspace. |
| 07 | Ca đã chốt → RunService ghi job → Worker → engine → Verify và kết quả. |
| 08 | Hybrid ưu tiên semantic, thêm ảnh có điều kiện. Cascade dùng quyết định trước và fallback khi cần. |
| 09 | 12 × 5 × 3, cùng LLM và oracle độc lập, ghép theo ca/lần lặp. |
| 10 | 43 vs 295 ảnh; 26 vs 21/60; không kém hơn theo biên −5. |
| 11 | Chọn revision/môi trường, gửi ca, chỉ run_id/status, bàn giao phần xem vật chứng. |

**Nếu hỏi AI hỗ trợ:** Trình bày đúng thực tế AI hỗ trợ tìm hiểu, hiện thực, kiểm thử; thư viện React, Playwright, AES-GCM và mô hình đã có sẵn. Phải giải thích kiến trúc, code nghiệp vụ, cách chấm và RQ1. Nếu chưa rõ một hàm, nêu vai trò và mở code để xác nhận.

**Tự luyện 5 phút:** Kể luồng Taskboard, vẽ 5 lớp, giải thích 202, 4 trigger Hybrid, 3 kết quả Verdict/Gate/Oracle, hai vai model và đọc bảng RQ1.
