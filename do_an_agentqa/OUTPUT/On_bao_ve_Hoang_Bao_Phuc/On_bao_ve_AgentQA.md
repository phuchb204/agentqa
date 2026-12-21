---
title: "ÔN BẢO VỆ ĐỒ ÁN AGENTQA"
subtitle: "Từ nền tảng đến mã nguồn, thiết kế UML và thực nghiệm"
author: "Hoàng Bảo Phúc · B22DCCN626"
lang: vi-VN
---

**Phạm vi cá nhân:** UC-02 (chạy ca và đọc kết luận), UC-04 (cấu hình mô hình, chính sách và tác tử), RQ1 (quan sát lai).

**Đối tượng sử dụng:** Sinh viên đã biết Python cơ bản, mới tiếp cận React, API, cơ sở dữ liệu, kiến trúc AgentQA và AI Agent.

Tài liệu học cá nhân bám theo báo cáo đóng gói cập nhật UML ngày 17/12/2026, slide bảo vệ ngày 20/12/2026, mã nguồn hiện hành và gói kết quả thực nghiệm đã lưu. Các số trang báo cáo ghi theo số trang in trong báo cáo, trang PDF tương ứng cộng 6. Hình UML và ảnh triển khai được trích từ PDF trong `do_an_agentqa/OUTPUT/Bao_cao_do_an_AgentQA_2026.zip`. Các đoạn minh họa tự dựng có ghi chú riêng. Tên đường dẫn bắt đầu từ repo `D:/WORK/AgentQA`. Tài liệu dùng để học và kiểm tra hiểu biết, không thay thế báo cáo nộp hội đồng.

# 0. Cách sử dụng tài liệu

## Mức độ cần nắm

| Mức | Cách học | Mục tiêu khi bị hỏi |
|---|---|---|
| **A — Bắt buộc học kỹ** | Đọc giải thích, mở code theo đường dẫn, tự vẽ luồng và giải thích nhánh lỗi. | Tự trình bày đầu vào, thuật toán hoặc quyết định thiết kế, đầu ra, ví dụ và giới hạn. |
| **B — Phải hiểu cơ chế** | Hiểu nguyên lý, vai trò, ranh giới và một ví dụ thực tế trong AgentQA. | Giải thích vì sao dùng, cách tích hợp, dữ liệu và trường hợp lỗi chính. AI có thể hỗ trợ các chi tiết hiện thực. |
| **C — Công nghệ tham khảo/hỗ trợ** | Nhận biết thư viện, phương pháp và API được sử dụng. | Nêu đúng nguồn hoặc công cụ, hiểu ứng dụng trong hệ thống. Có thể tra cú pháp chi tiết. |

Mức học và nguồn hỗ trợ là hai thông tin riêng. Có thể có mã lõi mức A được AI hỗ trợ hiện thực. Khi hội đồng hỏi, hãy trình bày đúng việc thực tế đã thực hiện, rồi chứng minh khả năng hiểu và đánh giá mã. Các thư viện và phương pháp do người khác phát triển cần được ghi nhận đúng nguồn.

## Lộ trình học dành cho người mới

| Lượt | Chương | Việc cần làm sau khi đọc |
|---|---|---|
| 1 | 1–2 | Nói được AgentQA là gì trong 60 giây và vẽ luồng một ca tạo việc. |
| 2 | 3–4 | Tự lần từ nút Chạy đến `RunService`, database, `RunWorker` và `AgentRunner`. |
| 3 | 5–6 | Giải thích Semantic/Hybrid/Vision-first, LLM/Jev, assertion/verdict/gate bằng ví dụ. |
| 4 | 7–8 | Giải thích provider, BYOK, profile, skill, permission; đọc bốn UML cá nhân. |
| 5 | 9 | Thuộc số liệu RQ1, hiểu cặp, cụm, khoảng tin cậy, giới hạn. |
| 6 | 10–12 | Tập nói theo slide, luyện phản biện và tự kiểm tra bằng tờ ôn nhanh. |

Khi đọc code, tìm tên hàm bằng Ctrl+Shift+F trong IDE. Bắt đầu từ chữ ký hàm, xác định tham số và giá trị trả về. Sau đó đọc các lời gọi bên trong và lần đến hàm được gọi. Với đoạn trích có dấu `...`, hãy mở file gốc để xem toàn bộ phần bị lược. Ví dụ và mã giả được ghi rõ, dùng để học ý tưởng, không dán vào sản phẩm.

# 1. Hiểu AgentQA từ đầu

## 1.1. Kiểm thử phần mềm và kiểm thử web [A]

Giả sử có một website Taskboard để quản lý công việc. Người dùng đăng nhập, nhập tên "Viết báo cáo", nhấn nút Thêm việc. Yêu cầu nghiệp vụ là công việc mới phải xuất hiện đúng một lần trong danh sách. Nếu giao diện thông báo thành công nhưng dữ liệu không được lưu, sản phẩm vẫn có lỗi nghiệp vụ. Nếu công việc xuất hiện hai lần, cũng là lỗi.

Một test case (ca kiểm thử) là một mô tả có mục tiêu, điều kiện đầu vào, thao tác và kết quả kỳ vọng. Test execution là quá trình thực hiện ca trên môi trường cụ thể. Test result là kết quả đánh giá điều kiện mong đợi kèm thông tin thực thi. Test regression (kiểm thử hồi quy) kiểm tra tính năng cũ sau khi sản phẩm thay đổi, ví dụ sau khi đổi tên nút hoặc cập nhật giao diện.

| Thuật ngữ | Ví dụ Taskboard |
|---|---|
| Requirement – yêu cầu | Người dùng tạo được một công việc mới. |
| Test case – ca | Đăng nhập, nhập tên công việc, bấm thêm và đếm đúng một công việc tên đó. |
| Test data – dữ liệu kiểm thử | Tài khoản kiểm thử, tên công việc, môi trường Taskboard. |
| Action – thao tác | Điều hướng URL, nhập văn bản, click. |
| Assertion – điều kiện kiểm tra | Số hàng mang tên công việc mục tiêu bằng 1. |
| Expected / actual | Mong đợi 1, thực tế có thể là 0, 1 hoặc 2. |
| Evidence – bằng chứng | Kết quả đếm, ảnh, trạng thái trang và dấu vết hành động. |
| Regression | Chạy lại ca sau khi tên nút thay đổi hoặc ứng dụng được triển khai bản mới. |

Kiểm thử thủ công cần người nhấn từng nút. Kiểm thử tự động thông thường lưu các bước và locator trong script. AgentQA hỗ trợ tạo ca dựa trên yêu cầu, cho phép tác tử AI quan sát và đề xuất bước thích hợp, đồng thời có thể phát lại ca và phục hồi định vị theo chính sách. Kết quả vẫn phụ thuộc vào điều kiện kiểm chứng độc lập.

## 1.2. AI, LLM, LMM, tác tử và công cụ [A]

- **LLM (Large Language Model)** là mô hình nhận nội dung và sinh phản hồi. Trong AgentQA, đầu vào có thể chứa mục tiêu, trạng thái trang đã chuẩn hóa, lịch sử hành động và lược đồ phản hồi. Đầu ra có thể là JSON đề xuất hành động.
- **Mô hình đa phương thức** có thể nhận nhiều loại dữ liệu, như văn bản và ảnh. Khả năng nhận ảnh phải được xác minh đối với tuyến mô hình được dùng trong thực nghiệm.
- **Decision Model** phục vụ các câu hỏi có tập phương án hoặc dạng kết quả được quy định. Ví dụ chọn `p2` trong các cặp hành động–đối tượng hợp lệ.
- **Agent** là chương trình điều phối nhiều bước: quan sát, dùng mô hình theo policy, kiểm tra đề xuất, gọi công cụ, ghi kết quả và tiếp tục. Một lần gọi LLM chỉ là một bước của vòng lặp này.
- **Tool** là chức năng do hệ thống cung cấp để thực hiện công việc. Playwright là thư viện điều khiển trình duyệt. Chat tools là các chức năng cấp workspace (đọc ca, đề xuất sửa ca, gửi lượt chạy...).
- **Policy** là chiến lược ra quyết định của chương trình, ví dụ LLM thuần hoặc Jev Cascade. Policy sử dụng mô hình qua interface và quy tắc kiểm tra của hệ thống.

Ví dụ minh họa: mô hình nhìn thấy một nút và đề xuất `click` vào candidate `c5`. Agent phải xác nhận `c5` thuộc quan sát hiện tại, thao tác được và phù hợp mục tiêu. Playwright gửi click tới trình duyệt. Hệ thống tiếp tục thu thập trạng thái và đánh giá assertion đếm số việc. Mô hình sinh đề xuất, mã AgentQA chịu trách nhiệm điều phối và Verify đánh giá kết quả.

AgentQA sử dụng mô hình bên ngoài qua API. Đồ án tập trung tích hợp, điều phối, quan sát, kiểm chứng và đánh giá thực nghiệm. Nó không huấn luyện một LLM mới. Các ví dụ Jev thể hiện cách sử dụng quyết định có cấu trúc; tuyến Decision thực nghiệm cuối cùng cần nêu đúng manifest ở chương 9.

## 1.3. Mục tiêu, điểm đóng góp và giới hạn [A]

AgentQA là nền tảng kiểm thử hồi quy web bằng AI agent, từ quản lý yêu cầu và ca kiểm thử đến thực thi trên trình duyệt, phục hồi có kiểm soát, theo dõi và cung cấp kết luận truy được về bằng chứng. Website mục tiêu là đối tượng được kiểm thử. Taskboard (quản lý việc), Shopflow (mua sắm), Canvasdesk (giao diện trực quan/canvas) là ba ứng dụng benchmark để đánh giá trong môi trường kiểm soát.

Các đóng góp kỹ thuật cần nêu cụ thể gồm hợp đồng ca có phiên bản, engine chung hỗ trợ agent/replay, ba chế độ quan sát và cơ chế chuyển ảnh có điều kiện, cascade quyết định, kiểm chứng tách khỏi policy, tổ chức thực nghiệm với manifest và oracle độc lập. Giá trị đo được là kết quả ba RQ với số liệu thực tế, có cả kết quả thấp và giới hạn. Số lượt chạy cao không tự chứng minh tỷ lệ thành công cao. Cơ chế hybrid, SoM, cascade, cơ sở dữ liệu và thư viện tự động hóa đều có nền tảng từ công nghệ hoặc nghiên cứu có trước. Đóng góp của đồ án là thiết kế, kết hợp, triển khai và đánh giá chúng trong bối cảnh kiểm thử web.

## 1.4. Phần của mình trong bảy UC

![Hình 3.1 của báo cáo, trang 21. Biểu đồ ca sử dụng tổng thể.](hinh/hinh_3_1.png){width=12cm}

| UC | Ý nghĩa | Phụ trách theo Bảng 0.1, trang 2 |
|---|---|---|
| UC-01 | Soạn ca và quản lý bản sửa đổi; chốt đầu vào để chạy. | Hoàng Bình Minh |
| **UC-02 [A]** | **Gửi ca, thực thi, điều phối và đọc kết luận.** | **Hoàng Bảo Phúc** |
| UC-03 | Theo dõi trình duyệt, xem chứng cứ, tiếp quản có kiểm soát. | Đậu Ngọc Nghĩa |
| **UC-04 [A]** | **Cấu hình nhà cung cấp, mô hình, chính sách và tác tử.** | **Hoàng Bảo Phúc** |
| UC-05 | Tạo biến thể, phát lại, phục hồi và đánh giá bằng oracle. | Đậu Ngọc Nghĩa |
| UC-06 | Chạy ma trận thực nghiệm từ bản kê. | Hoàng Bình Minh |
| UC-07 | So sánh, đối chiếu và tính lại kết quả. | Hoàng Bình Minh |

Điểm bàn giao: UC-01 tạo revision đã sẵn sàng; UC-02 sinh `run_id`, trạng thái, sự kiện và kết quả để UC-03 theo dõi; UC-04 cung cấp kết nối mô hình và cấu hình chính sách cho runtime. Replay và Verify được sử dụng chung giữa UC-02 và UC-05. Oracle phục vụ RQ1/RQ2/RQ3. RQ1 do Phúc phụ trách, RQ2 do Nghĩa, RQ3 do Minh.

**Tự kiểm tra:** Nếu hội đồng hỏi “Phần của em bắt đầu và kết thúc ở đâu?”, hãy mô tả từng điểm bàn giao và cách kiểm chứng, rồi nêu RQ1. Đừng chỉ đọc tên UC.

## 1.5. Ôn cơ sở lý thuyết và nghiên cứu liên quan trong báo cáo [B/C]

Chương 1 mục 1.3 và Bảng 1.1 tổng hợp nghiên cứu điều hướng web, định vị/phục hồi và đánh giá dựa trên lỗi. Các tài liệu ở đây là nguồn đã ghi trong báo cáo, cần hiểu ý tưởng ở mức áp dụng vào AgentQA.

| Nguồn được báo cáo trích | Ý tưởng cần biết khi bị hỏi |
|---|---|
| Mind2Web [7], WebArena [8] | Đánh giá khả năng web agent thực hiện nhiệm vụ; xây task/benchmark/môi trường có thể so sánh. AgentQA tổ chức oracle kiểm tra mục tiêu nghiệp vụ và môi trường do nhóm kiểm soát. |
| WebVoyager [9], SeeAct [10] | Dùng mô hình đa phương thức và grounding giữa đề xuất với phần tử. Liên hệ Semantic, ảnh và SoM ở Chương 5 của tài liệu ôn. |
| ReAct [11] | Ý tưởng đan xen reasoning/action và nhận quan sát mới. AgentQA áp dụng vòng observe–propose–dispatch, thêm guard và Verify tách riêng. |
| Robula+ [12], Similo [13], nghiên cứu LLM định vị [14] | Tạo locator bền hơn, kết hợp nhiều dấu hiệu tương tự hoặc mô hình hỗ trợ tìm phần tử. AgentQA dùng nhận diện theo scope, refusal và postcondition. |
| Mutation analysis E2E [3], flaky tests [6] | Tạo biến thể có đáp án, đo được khả năng phát hiện sai và sự biến động khi lặp. Liên hệ RQ2/RQ3, sample và reset. |
| Efron–Tibshirani [23], Holm [24], Clopper–Pearson [25] | Bootstrap, hiệu chỉnh nhiều so sánh và cận sai nhị thức. AgentQA áp dụng vào bộ slot và calibration có phạm vi riêng. |

Tên đầy đủ cần nhớ khi hỏi nguồn: *Mind2Web: Towards a Generalist Agent for the Web*, *WebArena: A Realistic Web Environment for Building Autonomous Agents*, *WebVoyager: Building an End-to-End Web Agent with Large Multimodal Models*, *GPT-4V(ision) Is a Generalist Web Agent, If Grounded*, *ReAct: Synergizing Reasoning and Acting in Language Models*, *An Introduction to the Bootstrap*. Số tài liệu tham khảo là số in trong báo cáo, không là phiên bản mô hình. Không lấy tỷ lệ kết quả của benchmark khác để xếp hạng trực tiếp AgentQA vì task/oracle/cấu hình khác nhau.

Ở Chương 2, Transformer và cơ chế attention là kiến thức nền về LLM đã được báo cáo nhắc [17], [18]: văn bản được biểu diễn thành token, mô hình tạo output điều kiện trên ngữ cảnh, attention giúp mô hình liên hệ các vị trí. AgentQA sử dụng inference qua API (gửi prompt có cấu trúc), không hiện thực thuật toán attention hay huấn luyện trọng số. Prompt chứa chỉ dẫn, mục tiêu, quan sát, lịch sử; schema và phía backend kiểm tra output. Học ReAct và grounding như nguyên lý, đọc code observation/runner/cascade để nắm triển khai cụ thể của đồ án.

Bảng 1.2 đối chiếu các phương án kiểm thử. Khi được hỏi lý do so sánh script tĩnh, replay và agent, giải thích script tĩnh có các bước viết trước, replay dùng lại ca có cấu trúc (có thể thêm healing), agent chọn bước theo trạng thái. Các cách có đánh đổi về công chuẩn bị, độ ổn định, tài nguyên, khả năng thích ứng và chất lượng bằng chứng. RQ3 đo một phần đánh đổi đó, còn RQ1 cô lập chế độ quan sát bên trong agent LLM.

# 2. Nền tảng lập trình, dữ liệu và kiến trúc

## 2.1. Frontend, backend, API và HTTP [B]

Frontend là phần giao diện chạy trên trình duyệt người sử dụng AgentQA. Backend là chương trình phục vụ yêu cầu, thực hiện nghiệp vụ và truy cập database. Frontend trao đổi với backend qua API (giao diện lập trình ứng dụng). Backend dùng FastAPI để nhận HTTP và kiểm tra dữ liệu. Lượt kiểm thử tác động lên một trình duyệt được hệ thống quản lý, có thể là tiến trình khác với trình duyệt giao diện AgentQA.

Ví dụ khi bấm Chạy, frontend gửi một HTTP POST đến `/workspaces/{workspace_id}/runs`. Body kiểu JSON chứa định danh revision, môi trường, policy và các cấu hình liên quan. Backend kiểm tra quyền, nhận yêu cầu, cấp `run_id`. Sau đó frontend có thể gửi GET để tra trạng thái hoặc nhận sự kiện. HTTP 202 Accepted biểu thị yêu cầu chạy đã được tiếp nhận xử lý. Thành công của HTTP không cho biết kết quả test case.

| HTTP | Ý nghĩa thường gặp trong luồng |
|---|---|
| POST | Tạo hoặc thực hiện một yêu cầu, ví dụ gửi lượt chạy. |
| GET | Đọc trạng thái, kết quả hoặc danh sách kết nối. |
| PUT/PATCH | Cập nhật cấu hình theo API tương ứng. |
| DELETE | Xóa hoặc yêu cầu thu hồi tài nguyên theo API. |
| 200 | Yêu cầu đọc/cập nhật trả kết quả thành công. |
| 202 | Chấp nhận công việc xử lý nền, cấp mã lượt. |
| 403 | Thiếu quyền. |
| 404 | Không tìm thấy tài nguyên trong phạm vi truy cập. |
| 409 | Xung đột hoặc yêu cầu đọc kết quả cuối khi lượt chưa terminal. |

JSON là định dạng dữ liệu để trao đổi. TypeScript và Pydantic có kiểu dữ liệu/validation ở hai đầu. OpenAPI mô tả endpoint và kiểu request/response; typed client sinh từ schema giúp giảm sai lệch giữa frontend và backend. API vẫn phải kiểm tra quyền và dữ liệu độc lập với biểu mẫu giao diện.

## 2.2. React ở mức đủ hiểu [B]

React dựng UI bằng component (hàm nhận props và trả JSX/TSX). State là dữ liệu có thể đổi khiến UI được render lại (ví dụ môi trường đã chọn, trạng thái đang gửi). Props là dữ liệu được truyền vào component. Event handler nhận sự kiện click. `async` gọi API và `await` chờ Promise hoàn thành rồi điều hướng/cập nhật trạng thái. TanStack Query hỗ trợ lấy dữ liệu server, cache UI và mutation cập nhật. Một lỗi API có thể được trình bày trong UI, quyền truy cập vẫn được xác định tại backend.

Đường đọc: `apps/web/src/features/cases/CaseEditorPage.tsx` hàm `startReadyRun()` (khoảng dòng 233), nơi gọi `api.submitRun(workspaceId, {...})`. Trang `apps/web/src/features/runs/RunDetailPage.tsx` đọc `api.getRunDetail(workspaceId, runId)` thông qua query. `apps/web/src/features/live/LiveRunPage.tsx` trình bày tiến trình. `ProvidersPage.tsx` dùng mutation cho cập nhật bindings, probe, rotate và revoke.

Đoạn TSX minh họa khái niệm, rút gọn từ việc bấm nút chạy:

```tsx
<button onClick={() => void startReadyRun()}>
  Chạy ca
</button>
```

Khi được hỏi về giao diện, hãy giải thích event handler → API client → HTTP → backend → phản hồi chứa `run_id` → hiển thị phiên. JSX, CSS, thiết kế component chi tiết là mức C. Nguồn kỹ thuật React/Vite/TanStack Query đã được ghi ở `docs/architecture.md` mục 3.

## 2.3. Python backend cần đọc được [A/B]

`class` gom dữ liệu và phương thức, `self` là đối tượng hiện tại. Constructor `__init__` nhận dependency làm việc, ví dụ `RunWorker(queue, coordinator, ...)`. Nhờ truyền dependency, worker có thể dùng coordinator khác trong test hoặc triển khai. Thuộc tính có tiền tố `_` thường được sử dụng nội bộ theo quy ước Python. Kiểu `UUID | None` nghĩa là giá trị có thể là UUID hoặc không có; `list[T]` là danh sách T. `@dataclass` giúp định nghĩa các bản dữ liệu như `ExecutionSpec`; `StrictModel` trong Contracts dựa trên Pydantic dùng cho validation.

`async def` là hàm bất đồng bộ. `await` chờ một tác vụ I/O, cho phép chương trình tiếp tục phục vụ tác vụ khác trong event loop. `async` giúp tận dụng thời gian chờ database, HTTP, browser. Nó không tự biến mọi việc thành an toàn đồng thời. Transaction, lease và ownership vẫn cần thiết. `async with session.begin()` mở phạm vi transaction, commit khi thành công hoặc rollback khi lỗi. `try/except` dùng để phân nhánh xử lý ngoại lệ (ví dụ lỗi load dữ liệu hoặc transport model). `Protocol` định nghĩa hợp đồng hành vi mà những implementation phù hợp cung cấp, xem `src/agentqa/contracts/ports.py`.

## 2.4. Database từ đầu đến dữ liệu AgentQA [A/B]

Database PostgreSQL lưu dữ liệu bền vững qua các hàng và cột. Mỗi bảng có khóa chính (primary key) để định danh một hàng. Foreign key liên kết hàng dữ liệu với hàng ở bảng khác. UUID dùng làm định danh. Trong một workspace, có thể có nhiều ca/lượt. Một `run` có thể có nhiều `execution` khi chạy suite hoặc nhiều dòng dữ liệu. Một execution có nhiều attempt khi có các lần thử theo cơ chế hệ thống. `run_id` là mã lượt để người dùng theo dõi; `execution_id` định danh một đơn vị thực thi trong lượt; `attempt_id` định danh lần thử. `job_id` và `lease_id` chuyên dùng cho điều phối; chúng có vai trò riêng với run.

Transaction là tập thao tác database được commit cùng nhau. Ví dụ lưu run và job trong cùng transaction giúp giảm rủi ro có lượt chạy mà hàng đợi không có job tương ứng. Row locking khóa những hàng đang thao tác để phối hợp nhiều worker. `FOR UPDATE SKIP LOCKED` cho phép worker khác bỏ qua hàng đang bị khóa và tìm việc khác. `RLS` (Row Level Security) giới hạn hàng theo phạm vi workspace và principal. Application cũng kiểm tra RBAC (quyền theo vai trò). `JSONB` giúp lưu nội dung cấu hình/ca linh hoạt trong PostgreSQL.

![Hình 3.4 của báo cáo, trang 25. ERD dữ liệu lượt chạy và sự kiện.](hinh/hinh_3_4.png){width=16cm}

| Bảng thực tế | Vai trò |
|---|---|
| `workspaces`, `memberships` | Không gian làm việc, thành viên và quyền. |
| `case_revisions`, `environment_revisions` | Bản ca/nội dung và môi trường đã có revision. |
| `runs`, `run_snapshots` | Trạng thái lượt và cấu hình đầu vào có digest để đối chiếu. |
| `executions`, `attempts` | Đơn vị thực thi, lần thử và fence epoch. |
| `jobs`, `worker_leases`, `resource_slots` | Hàng đợi, quyền giữ việc có thời hạn, tài nguyên sử dụng. |
| `run_events`, `run_event_payloads` | Sự kiện bền vững và payload, có `run_seq` để đọc theo thứ tự. |
| `action_commands`, `command_receipts` | Lệnh trình duyệt và trạng thái/biên nhận thực hiện. |
| `assertion_results`, `healing_records` | Kết quả kiểm chứng và dấu vết phục hồi. |
| `model_calls`, `usage_entries`, `cost_entries` | Lượt gọi mô hình, mức sử dụng và chi phí. |
| `artifacts` | Metadata hoặc tham chiếu vật chứng, blob lớn lưu qua artifact store. |
| `provider_connections`, `workspace_model_bindings`, `credential_records` | Kết nối mô hình, binding theo vai trò và bí mật đã bảo vệ. |
| `workspace_agent_settings`, `workspace_skills`, `workspace_agent_profiles`, `workspace_mcp_servers`, `workspace_commands` | Các thiết lập UC-04. |
| `chat_sessions`, `chat_messages`, `chat_tool_approvals` | Trạng thái và dữ liệu hội thoại/phê duyệt. |

Nguồn hiện thực: `src/agentqa/platform/storage/tables.py` (tìm từng tên bảng). Migrations tại `infra/migrations/versions/`. Hình 3.4 là ERD rút gọn để giải thích khóa và quan hệ; mã bảng đầy đủ có thêm cột, constraints, index và thuộc tính. Khi thầy chỉ vào ký hiệu chân quạ, hãy nói đầu “một” và “nhiều”, giải thích khóa liên kết. Ví dụ `executions.run_id` liên kết `runs.id`; `attempts.execution_id` liên kết một execution; `run_events.run_id` cho phép nhiều sự kiện một lượt. `execution_id` của event có thể rỗng khi event thuộc cả run.

**Ví dụ minh họa cấp dữ liệu:** Một run R1 chạy suite 2 ca. Có execution E1 và E2; mỗi execution có một attempt ban đầu; hệ thống tạo job. Trong quá trình chạy E1 phát sinh event có run_seq tăng dần; khi truy vấn R1 ta có thể xem kết quả cả hai execution. Đây là tên ví dụ để dễ đọc, thực tế dùng UUID.

## 2.5. Kiến trúc 5 lớp [A]

![Hình 3.2 của báo cáo, trang 23. Biểu đồ thành phần kiến trúc năm lớp.](hinh/hinh_3_2.png){width=12cm}

| Lớp | Chịu trách nhiệm | Ví dụ mã thật |
|---|---|---|
| Contracts | Kiểu dữ liệu, schema, ports, cấu trúc ca/lượt/observations. | `contracts/case.py`, `runs.py`, `models.py`, `ports.py` |
| Models | Adapter giao tiếp AI, retry/schema usage, danh mục provider, dựng client. | `models/factory.py`, `structured_decision.py`, `drivers/` |
| Agent | Quan sát, lập kế hoạch, policy đề xuất hành động, thực thi, replay và phục hồi. | `agent/planning/runner.py`, `observation/`, `policies/`, `replay/` |
| Verify | Kiểm chứng assertion, bằng chứng hoàn thành, verdict và gate. | `verify/evaluators/`, `completion.py`, `verdict.py`, `gate.py` |
| Platform | API, workspace, lưu dữ liệu, job/worker, browser supervisor, runtime chat, thực nghiệm, giao diện qua API. | `platform/api/`, `runs/`, `providers/`, `chat/`, `experiments/` |

Ports là giao diện trao đổi của các lớp. Models phụ thuộc Contracts. Agent phụ thuộc Contracts và Models. Verify chỉ phụ thuộc Contracts; Agent và Verify không import nhau. Platform là lớp điều phối ghép các thành phần và truyền hooks/ports. `lint-imports` kiểm tra ranh giới phụ thuộc này. Verify đọc dữ kiện qua giao diện dữ liệu đã quy định, nên luật kiểm tra có thể được kiểm thử độc lập với LLM. Platform có thể sử dụng cả Agent và Verify.

Kiến trúc backend là modular monolith, có ranh giới module và một cơ sở dữ liệu điều phối bền vững, đồng thời tổ chức API, worker, browser supervisor, scheduler thành các tiến trình khi triển khai phù hợp. Chế độ local có worker nhúng với vòng lặp nền. Việc tách browser và worker giúp HTTP có thể phản hồi nhanh, quản lý crash, tài nguyên và vòng đời trình duyệt. PostgreSQL đảm nhiệm transaction giữa revisions, run, job, event. Xem ADR 0001 và 0002. Việc áp dụng microservices cho từng lớp sẽ tăng số ranh giới giao dịch/phân tán; topology hiện tại chọn kết hợp module với tiến trình xử lý dài hạn.

![Hình 3.3 của báo cáo, trang 24. Biểu đồ lớp tổng thể.](hinh/hinh_3_3.png){width=16cm}

Hình 3.3 thể hiện các nhóm lớp quan trọng liên kết qua ranh giới: RevisionService bàn giao bản chốt, RunService lưu snapshot/job, RunWorker gửi qua RemoteCoordinator đến SupervisorServer/RunCoordinator, VerifyGate nhận verdict và context, ProviderService quản lý kết nối, BrowserStreamApi phục vụ theo dõi, ComparisonService và ExperimentService tái sử dụng dữ liệu của lượt. Tên như `VerifyGate` hoặc `RunApi` là lớp trách nhiệm trong UML. Hiện thực có thể là module gồm hàm, vì Python/FastAPI cho phép các hàm độc lập. Hãy chỉ đúng file chứa hàm thay vì tìm một class cùng tên trong mọi trường hợp.

## 2.6. Phân biệt kênh dữ liệu [B]

HTTP REST cung cấp thao tác request/response như submit, read result. SSE (Server-Sent Events) cho phép server đẩy event một chiều liên tục, dùng `run_seq` để đọc tiếp khi reconnect. WebSocket cung cấp kênh hai chiều để nhận ảnh trình duyệt, overlay và gửi lệnh điều khiển. CDP (Chrome DevTools Protocol) hỗ trợ lấy khung hình từ Chromium. Cả SSE và WebSocket đều có kiểm tra workspace/quyền tại backend. UC-03 phụ trách viewport và tiếp quản. UC-02 cần ghi sự kiện, biết run_id và trạng thái để bàn giao đúng luồng.

# 3. UC-02 – Từ nút Chạy đến job nền

## 3.1. Toàn bộ luồng nghiệp vụ [A]

1. Người kiểm thử chọn revision đã chốt, môi trường và policy (ca có điều kiện mong đợi). `CaseEditorPage` hoặc công cụ Chat gửi yêu cầu.
2. `submit_run()` kiểm tra `Permission.RUN_SUBMIT`, browser guard, khóa idempotency và tạo `SubmitRequest`. `RunService.submit()` kiểm tra dữ liệu, tạo snapshot và job trong transaction.
3. API trả `SubmitRunResponse` với `run_id`, digest, trạng thái, số execution dự kiến và lý do bị chặn nếu có. Giao diện chuyển qua trạng thái theo dõi/tra cứu.
4. `EmbeddedLocalWorker` được khởi động khi vòng đời API bắt đầu ở chế độ nhúng. Nó thăm dò công việc, gọi `RunWorker.run_once()`. Trong triển khai worker riêng, `WorkerDaemon` thực hiện vòng chạy nền.
5. `JobQueue.claim()` chọn việc, kiểm tra quyền sử dụng tài nguyên và cấp lease. Worker dùng `execution_id` tải dữ liệu, snapshot và case, hình thành `ExecutionSpec`.
6. Worker gửi `execute(spec)` qua RemoteCoordinator/SupervisorServer. `RunCoordinator` chuẩn bị fixture, browser, dependency và lựa chọn AgentRunner/ReplayRunner.
7. Runner quan sát/đề xuất/thực thi/ghi bằng chứng. Verify đánh giá assertion, completion, verdict và gate.
8. Worker ghi kết quả và release lease. `RunReadModel` đọc bản ghi đã lưu, API trả chi tiết/kết quả để hiển thị.

Luồng có ba mốc cần phân biệt: tiếp nhận, thực thi nền và đọc kết quả. Một HTTP request ngắn không bắt buộc chờ hoàn thành test. Worker có thể nhận việc trước hoặc sau lúc UI nhận HTTP 202 do vòng nền độc lập.

## 3.2. Ca kiểm thử thực tế Taskboard [A]

File `benchmarks/public/cases/taskboard/login_create_item.yaml`. Mục tiêu trong file là tạo một việc mới và xác nhận xuất hiện đúng một lần. Trích các phần chính (lược những node đầu và metadata khác):

```yaml
  - id: item_name
    kind: action
    operation: fill
    target: {intent: new_item, role: textbox, name: Việc mới}
    value: {kind: parameter, name: item_name, type: string}
    side_effect: reversible
  - id: add_item
    kind: action
    operation: click
    target: {intent: create_item, role: button, name: Thêm việc}
    side_effect: external_write
    postconditions: [item_created]
  - id: result
    kind: checkpoint
    assertions:
      - id: item_exists_once
        required: true
        target:
          intent: created_item_row
          role: listitem
          entity_scope: {field: text, value: {kind: parameter, name: item_name, type: string}}
        comparator: count_equals
        expected: {kind: literal, value: 1}
        source_refs: [create_item]

completion:
  required_nodes: [add_item, result]
  required_assertions: [item_exists_once]
```

`action` là thao tác, `checkpoint` là điểm đánh giá. `target` mô tả ý định và căn cứ định vị; `value` là dữ liệu đầu vào của fill. `item_name` được khai báo là tham số; lần chạy phải cung cấp giá trị của nó. `side_effect` biểu thị tác động (click tạo việc có tác động ghi). `postconditions` kiểm tra sau thao tác. `completion` nêu các node và assertion bắt buộc. Các bước đầu trong file thực hiện điều hướng và đăng nhập; tài khoản/mật khẩu được tham chiếu thông qua credential reference. Kỳ vọng được chốt trong ca và có nguồn `create_item`. Người học phải giữ điều kiện count=1 qua mọi ví dụ và hiểu việc phần tử hiển thị chưa chứng minh nghiệp vụ đã đúng.

## 3.3. API `submit_run` [A]

Nguồn `src/agentqa/platform/api/runs.py:259`, hàm `submit_run`. Trích các câu lệnh tiêu biểu của hàm, lược bớt bằng `...`:

```python
@router.post("/workspaces/{workspace_id}/runs", status_code=202, response_model=SubmitRunResponse)
async def submit_run(request: Request, workspace_id: UUID, body: SubmitRunRequest) -> SubmitRunResponse:
    principal = await _require(request, workspace_id, Permission.RUN_SUBMIT)
    enforce_browser_guard(request, principal)
    runtime = get_runtime(request)
    idempotency_key = request.headers.get("idempotency-key") or body.idempotency_key or uuid4().hex
    ...
    outcome = await runtime.runs.submit(SubmitRequest(...))
```

- Decorator `@router.post` khai báo đường API, method, status 202 và response model.
- `Request` chứa HTTP context; `body` được parse/validate; `workspace_id` nằm trong URL. `principal` là người hoặc danh tính đã xác thực. `_require()` kiểm tra quyền trước khi thực hiện.
- `enforce_browser_guard()` áp dụng kiểm tra an toàn của request browser. `get_runtime()` lấy các service đã được composition khi app khởi động.
- Khóa idempotency ưu tiên header, rồi body, cuối cùng phát sinh nếu không có. Khi client thử lại cần dùng cùng khóa để nhận lại kết quả cùng yêu cầu.
- API chuẩn hóa input thành `SubmitRequest`, gồm workspace, principal, actor, revision, policy, budgets, gate... rồi gọi service. Cuối hàm tạo `SubmitRunResponse` từ outcome. Quyền xử lý nghiệp vụ nằm ở service.

Chi tiết thực tế đáng nhớ: endpoint `submit_run()` hiện truyền `observation_mode=Modality.SEMANTIC`. RQ1 chọn ba chế độ quan sát bằng manifest qua pipeline thực nghiệm. Khi bảo vệ, trình bày khả năng engine hỗ trợ ba chế độ và đường thực nghiệm điều khiển các nhánh; demo nút chạy thông thường có cấu hình mặc định riêng.

## 3.4. RunService, snapshot và idempotency [A]

`src/agentqa/platform/runs/service.py:134`, đoạn mã nguyên văn:

```python
async def submit(self, request: SubmitRequest) -> SubmitOutcome:
    request_digest = digest_content(request.portable())
    try:
        return await self._submit_transaction(request, request_digest)
    except _ConcurrentReplay:
        return await self._replay(request, operation=SUBMIT_OPERATION)
```

`request.portable()` tạo dữ liệu chuẩn hóa để tính digest của yêu cầu. Digest là giá trị băm dùng kiểm tra nội dung có khớp; không chứa ý nghĩa nghiệp vụ để giải mã ngược. Transaction làm việc với database. `_ConcurrentReplay` là trường hợp gửi đồng thời cần đọc kết quả đã ghi bởi yêu cầu kia.

Trong `_submit_transaction()` (khoảng dòng 178), code tra `idempotency_keys` trong phạm vi workspace, principal và operation. Nếu key đã có và digest trùng, đọc response_ref để trả `run_id`, `snapshot_digest`, `created=False` và trạng thái trước. Nếu digest khác, báo `IdempotencyConflict`. Sau đó hệ thống kiểm tra revision/môi trường, tính danh sách capability cần thiết và các lý do không đủ điều kiện, tạo `RunSnapshot`, ghi `runs`, `run_snapshots`, `executions`, `jobs` cùng dữ liệu idempotency khi thích hợp trong transaction. Lượt bị chặn có lý do quan sát được, tránh khởi chạy việc thiếu điều kiện.

`RunSnapshot` ở `src/agentqa/contracts/runs.py:77` giữ `resolved_revision_ids`, `content_digests`, `environment_revision`, `policy`, `observation_mode`, `budgets`, `cache_profile`, `gate_profile` và các trường cấu hình khác. `RunService` tạo snapshot và digest tại thời điểm nhận ca. Provider refs còn được giải quyết cho resource keys; đối với mô hình thực tế và thực nghiệm, tra provenance model calls và manifest. Không giả định toàn bộ bí mật hoặc toàn bộ route người dùng được đóng băng chỉ bởi sự tồn tại của snapshot. API đọc kết quả theo mã run đã cấp, giúp truy vết đúng đầu vào của lần chạy thay vì dùng bản draft đang được sửa.

Ví dụ cùng key K và cùng ca được gửi lại khi mất mạng, service trả R1. Cùng key K nhưng đổi revision sẽ xung đột. Khóa idempotency bảo vệ việc tạo lượt trùng trong phạm vi API. Đối với click có tác động ghi trên website bên ngoài, cần cơ chế command receipt và outcome riêng, chương 4.

**Câu hỏi tự kiểm tra:** Vì sao cần POST 202 khi đã có `run_id`? Vì sao key và digest đều cần thiết? Điều gì xảy ra nếu cập nhật ca trong khi worker đang chạy? Trả lời bằng phân tách tiếp nhận/thực thi, idempotency và snapshot.

## 3.5. Job queue, lease và worker [A]

Một queue tổ chức việc chờ. `JobQueue.claim()` ở `src/agentqa/platform/queue/leases.py:82` đọc job `queued` đúng workspace/kind và `available_at <= now()`. Job ưu tiên cao được thử trước, rồi theo thời gian và id. Trong transaction, code thử khóa run, execution và job bằng `with_for_update(skip_locked=True)`, kiểm tra tài nguyên, tăng `claim_epoch`, cập nhật trạng thái `claimed`, thông tin worker và thời gian hết hạn; tạo `worker_leases` với epoch; trả `ClaimResult`. Nếu chẳng có job phù hợp, row đang bị khóa hoặc tài nguyên chưa sẵn sàng, kết quả có thể là `None`.

Lease là quyền giữ job có thời hạn, có heartbeat/cơ chế phát hiện mất quyền. Fence epoch là con số thế hệ quyền sở hữu, tăng khi nhận việc, giúp từ chối lệnh/kết quả từ chủ cũ khi quyền đã mất. Khi timeout/crash, luồng recovery cần xem tình trạng job và command receipt. Lease là cơ chế quản lý quyền thực thi và tài nguyên. Hành động đã tới website vẫn có thể đã xảy ra. Không tự động phát lại thao tác chưa xác định kết quả.

Trích `RunWorker.run_once()` (`platform/runs/worker.py:64`, nguyên văn phần chính):

```python
claim = await self.queue.claim(self.worker_id)
if claim is None:
    return None
if claim.execution_id is None:
    await self.queue.quarantine(claim.lease_id, reason="job_without_execution")
    return WorkerSummary(execution_id=UUID(int=0), status="error", verdict=None)
try:
    spec = await self._load(claim.execution_id)
    pending_control = await self._pending_control(spec.workspace_id, spec.run_id)
    if pending_control is not None:
        await self.coordinator.apply_control(pending_control)
    outcome = await self.coordinator.execute(spec)
    await self._finalize(spec, outcome)
    await self.queue.release(
        claim.lease_id,
        job_state="succeeded" if outcome.status == ExecutionStatus.SUCCEEDED.value else "failed",
    )
    return WorkerSummary(execution_id=spec.execution_id, status=outcome.status, verdict=outcome.verdict)
```

Giải nghĩa lần lượt: nhận job, bỏ qua nếu không có, cách ly job thiếu dữ liệu, tải `ExecutionSpec`, áp dụng control đang chờ, thực thi qua coordinator, ghi kết quả, release lease và trả tóm tắt. Khối `except ExecutionLoadError` đánh dấu lỗi load và quarantine; ngoại lệ khác cũng quarantine rồi ném lại. `_load()` đọc execution, snapshot, revision hoặc draft trong snapshot, environment, attempt. Nó hợp nhất parameters của môi trường và execution, lấy policy/gate/observation, giữ các định danh và fence epoch; thiếu target URL hoặc fixture cần thiết có `ExecutionLoadError`. `_finalize()` ghi outcome về dữ liệu. Mã luồng nhúng xem `runs/embedded_worker.py` (`start`, `_loop`, `poll_once`); luồng tiến trình riêng xem `runs/worker_daemon.py`.

Ba tình huống cần tự giải thích:

| Tình huống | Hành vi cần nêu |
|---|---|
| Worker 1 đã nhận A, Worker 2 cùng thử A | Row locks và điều kiện state ngăn lấy cùng job đang được claim; worker khác có thể nhận job khác hoặc trả None. |
| Đã claim nhưng không tìm được ca/môi trường | `_load()` phát hiện sai dữ liệu; worker đánh dấu lỗi và cách ly việc, lưu lý do. |
| Worker mất heartbeat sau khi gửi click tạo việc | Cơ chế ownership/receipt và recovery giữ trạng thái chưa biết khi thiếu chứng cứ; phải probe hoặc reset phù hợp trước khi thực hiện lại. |

## 3.6. RunReadModel, sự kiện, các trạng thái [A/B]

Các endpoint state/result/detail trong `platform/api/runs.py` phục vụ việc đọc. `get_run_state` đọc `run_state()`. `get_run_result` đọc `run_result()`, trả 409 nếu chưa terminal. `get_run_detail` khoảng dòng 366 gọi `run_detail()` để cung cấp chi tiết đã lưu cho UI. `RunReadModel` tại `platform/runs/read_models.py` thực hiện đọc theo workspace và principal. `EventService` tại `platform/events/service.py` lưu event có `run_seq`. SSE đọc tiếp theo số thứ tự, UI có thể reconnect. Ảnh/vật chứng lớn được lấy qua artifact thay vì nhồi vào mọi event.

| Trạng thái/khái niệm | Ý nghĩa |
|---|---|
| queued, running, waiting | Trạng thái tiến trình, ca đang chờ/chạy/chờ điều kiện. |
| cancel_requested, cancelled | Yêu cầu hủy và trạng thái đã hủy. |
| succeeded, failed, error, skipped, inconclusive | Các trạng thái thực thi cuối với ngữ nghĩa khác nhau. |
| verdict passed/failed/inconclusive | Kết luận kiểm thử từ Verify ở mức nghiệp vụ. |
| gate passed/refused/error | Kết quả xét điều kiện chấp nhận. |

`ExecutionStatus`, `Verdict`, `GateResult` là ba enum trong `contracts/runs.py`. Một execution `succeeded` nghĩa vòng thực hiện kết thúc theo logic hệ thống, vẫn cần đọc assertion và verdict. Job state quản lý công việc, tách với pass/fail của test. Hãy luôn chỉ đúng trường khi giải thích ảnh giao diện.

Hủy là thao tác quản lý vòng đời. Cơ chế control/cancel barrier cần ngăn phát lệnh mới sau khi có hiệu lực và ghi kết quả thực tế của lệnh đang thực hiện, tránh hứa hoàn tác tác động ghi của website. Khi đọc SSE thì cần phân biệt event bị trễ với trạng thái bền vững trong DB.

## 3.7. Chat là một đường gửi ca [B]

Trong `platform/chat/tools.py`, nhánh `start_case_run` tìm revision, môi trường, policy rồi gửi `RunService.submit(SubmitRequest(...))`, trả `run_card` có `run_id`, status và verdict ban đầu `None`. `start_adhoc_qa_run` kiểm tra/compile case document, tạo entity, gửi `submit_draft()`, cũng trả `run_card`. Cơ chế chat có thể đi qua Verify/hook để gắn verdict khi có kết quả. Một lời Chat "đã xong" chỉ có ý nghĩa tiến độ; để kết luận cần bản ghi kết quả độc lập qua engine và Verify. Luồng soạn ca và chốt revision thuộc UC-01. Điểm giao UC-02 là gửi chạy và trả kết quả.

Hình dung từ report: khi chọn ca đã chốt rồi bấm chạy, màn hình hiện mã lượt. Hình này dùng để chỉ đầu vào/đầu ra của API. Chi tiết thực thi sẽ được đọc từ các lớp ở chương tiếp theo.

# 4. UC-02 – Bộ điều phối, browser và vòng lặp thực thi

## 4.1. RunCoordinator, ExecutionSpec và RunBundle [A]

`src/agentqa/platform/runs/coordinator.py:726`, `RunCoordinator.execute(spec)` là điểm tập trung điều phối một execution. `ExecutionSpec` là dữ liệu đã nạp như workspace, run_id, execution_id, case, thông tin môi trường/fixture, parameters, policy, observation_mode, gate, fence, research lock. `ExecutionOutcome` là đầu ra chứa execution status, verdict, gate, kết quả assertion và thông tin thực thi. `RunBundle` là biểu diễn dữ liệu bước, node đã thăm, checkpoint, kết quả assertion,... thống nhất từ Agent hoặc Replay (`runs/composition.py`). `RunWorker` dùng outcome để ghi kết quả.

Thứ tự khái quát của coordinator có thể đối chiếu trực tiếp tại hàm `execute()`:

1. Xác định policy agent/replay, kiểm tra tổ hợp hợp lệ và ghi trạng thái `running`.
2. Giải quyết case parameters, kiểm tra capability, chuẩn bị fixture/namespace và browser session; xử lý lỗi đầu vào/fixture thành trạng thái cuối phù hợp.
3. Tạo hooks và ghép model/ledger; thiết lập các thành phần hỗ trợ theo spec.
4. Nếu policy thuộc nhóm Agent, gọi `run_agent_bundle`; nếu thuộc Replay, dựng `ReplayRunner` và thực hiện các node đã lưu. Chuyển kết quả sang `RunBundle`.
5. Xây `CompletionPlan`, `ExecutionProof`, xét assertion áp dụng, tạo `AttemptEvidence`; gọi `reduce_verdict` và `evaluate_gate`.
6. Probe/cleanup fixture, ghi các sự kiện và thông tin thực thi; trả `ExecutionOutcome` cho worker.

Trích đoạn nhánh engine từ `coordinator.py` (mã thật, các phần chuẩn bị khác được lược):

```python
if agent_policy:
    bundle = await run_agent_bundle(self, spec, hooks, case=case,
                                    composition=models, taint=self.taint)
else:
    runner = ReplayRunner(case, hooks=hooks, guard=self.guard,
                          healer=self.active_healer, actor=spec.actor)
    replay = await runner.run()
    bundle = bundle_from_replay(replay)
```

Trong UML, `AgentExecution` là nhóm hàm `run_agent_bundle()` và `bundle_from_agent()` ở `platform/runs/composition.py`. `AgentModels` gồm generative và decision model ports, cùng các dependency giá trị. `CoordinatorHooksPort` cung cấp dữ kiện browser và các thao tác thực thi cho runner. Đây là cách dùng chung engine giữa web, chat và nghiên cứu. RunCoordinator chỉ có `_active_spec` trong phạm vi một execution đang được điều phối tại thời điểm tương ứng.

## 4.2. AgentRunner – thuật toán vòng lặp [A]

Đây là hàm cần mở và đọc nhiều lần, `src/agentqa/agent/planning/runner.py:96`. Ý tưởng rất đơn giản: có mục tiêu, nhìn trạng thái hiện tại, quyết định bước tiếp theo, kiểm tra an toàn, làm, nhận phản hồi, lặp có giới hạn. Khi LLM trả stop, xử lý dừng theo điều kiện, kiểm chứng vẫn cần bằng chứng.

Trích đầu phương thức `run()` (mã thật):

```python
plan = build_plan(self._case)
outcome = AgentRunOutcome(status="succeeded")
evaluated_any = False
need_context_next = False
for step in range(1, self._profile.max_steps + 1):
    hint_fn = getattr(self._hooks, "set_observation_hint", None)
    if callable(hint_fn):
        next_target = _next_unvisited_target(self._case, outcome.visited_nodes)
        hint_fn(target=next_target, need_more_context=need_context_next)
    observation = await self._hooks.observe()
    need_context_next = False
    policy_result = await self._policy.propose(
        observation=observation, plan=plan, history=self._history,
    )
```

Giải nghĩa: `build_plan()` tạo mục tiêu/subgoal từ ca. `AgentRunOutcome` thu kết quả. Vòng `for` giới hạn số bước. Hint về target còn chưa thăm và cờ need-context được truyền cho observation. Hook `observe()` tạo quan sát. Policy nhận plan, observation, history, trả `PolicyOutcome` (`ACTION`, `STOP`, `NEED_CONTEXT` hoặc các trạng thái lỗi). Mode observation quy định dữ liệu nào sẽ tới mô hình; policy quy định cách chọn hành động. Hai chiều này độc lập về khái niệm, nhưng có ma trận tổ hợp hợp lệ.

Luồng còn lại của `run()` được diễn giải đầy đủ dưới đây, mã giả học thuật theo logic thực tế:

```text
với mỗi bước trong ngân sách:
    quan sát và nhận đề xuất từ policy
    ghi policy version / trạng thái suy giảm
    nếu cần thêm ngữ cảnh hoặc guard từ chối có thể thử lại:
        ghi từ chối và lịch sử; yêu cầu quan sát lại
        dừng nếu số từ chối đạt giới hạn stuck
    xử lý đề xuất stop hoặc lỗi
    tìm candidate theo ID của observation
    kiểm tra tồn tại, hiển thị, khả năng thao tác
    liên hệ với node trong ca, giải quyết giá trị cần nhập
    tạo ActionNode và dispatch với scene_version
    lưu StepRecord, receipt và lịch sử; cập nhật node đã thăm
    nếu bị lặp lỗi quá giới hạn: dừng
    kiểm chứng các checkpoint
khi hết ngân sách hoặc dừng: finalize outcome/checkpoint
```

Trong code, ứng viên thiếu với operation cần target sinh `candidate_unknown`; candidate không hiển thị hoặc bị disabled sinh `candidate_not_actionable`. Hint `NEED_CONTEXT` ảnh hưởng lượt quan sát tiếp theo. `_resolve_value()` dùng nguồn giá trị từ ca/tham số/capture hoặc cơ chế giá trị tương ứng. Lịch sử dùng để phản hồi lỗi và phát hiện stuck. `_collect_checkpoints()` lưu receipt và assertion results, `_finalize()` thu checkpoint nếu cần. Ở quá trình finalize, nếu required nodes/assertions đã có đủ và tình trạng chứng minh hoàn thành thỏa điều kiện, code có thể ghi lý do `policy_stop:completed_before_...`. Đầu ra vẫn cần tầng Verify kiểm tra completion và verdict cuối.

**Tập mô phỏng bằng miệng:** Bước 1 điều hướng, bước 2 nhìn thấy textbox tài khoản, bước 3 fill, bước tiếp theo click đăng nhập. Khi trang chính xuất hiện, policy chọn textbox “Việc mới” và click “Thêm việc”. Kiểm tra `item_exists_once` dùng expected=1, observed count thực tế. Nếu policy nhầm candidate hoặc scene thay đổi, guard phải xem xét lại. Nếu mô hình cứ trả cùng lỗi, runner dừng theo giới hạn stuck và giữ dữ liệu lỗi.

## 4.3. Playwright, Browser context, locator và scene [B]

Playwright là thư viện điều khiển trình duyệt Chromium trong hệ thống. Page là trang/tab, Frame là phần nhúng trong trang, BrowserContext là vùng lưu cookie, local storage và phiên tách biệt. Một tài khoản thử nghiệm ở context A không tự chia sẻ cookie với context B. Dữ liệu backend của website vẫn có thể chung, nên fixture reset/namespace còn cần thiết. Browser supervisor quản lý vòng đời và quyền của browser session.

Locator là cơ chế tìm phần tử. Ví dụ `get_by_role("button", name="Thêm việc")`, `get_by_label("Mật khẩu")`. Cần chọn đúng phạm vi thực thể, như nút Xóa thuộc hàng tên “A” khi nhiều nút giống nhau. Role/name chỉ là một phần căn cứ; `TargetDescriptor` còn có intent, locator alternatives, entity scope và visual ref. `scene_version` thể hiện phiên bản trạng thái trang; dùng cùng context/page/frame để đối chiếu đối tượng trước khi dispatch. Page thay đổi có thể làm candidate cũ mất ý nghĩa.

`src/agentqa/agent/browser/action_registry.py` định nghĩa operation/capability và `PlaywrightActionPort`, gồm `build_locator`, `dispatch`, `_click_like`, `_fill`, `_single_locator`. `agent/browser/contexts.py`, `session.py`, `capture.py` duy trì context/capture. `platform/supervisor/runtime.py` và `journal.py` quản lý browser runtime và biên nhận. Các API cụ thể của Playwright là công nghệ tham khảo, nắm cách dùng và ranh giới thay vì học thuộc implementation thư viện.

## 4.4. An toàn thao tác, receipt, lỗi và recovery [B]

Ví dụ người dùng click tạo việc, website lưu thành công nhưng kết nối của worker mất trước khi phản hồi. Nếu mặc định retry click, sẽ tạo hai việc. Do đó engine tách đề xuất, chuẩn bị command, admission, dispatch và settled/unknown. `platform/supervisor/journal.py` có `prepare()`, `admit()`, `mark_dispatched()`, `settle()`, `mark_unknown()` và kiểm tra fence/control. Biên nhận command giúp xác định lệnh đã được gửi/settled hay thiếu chứng cứ. ID command và ownership dùng để tránh lặp không an toàn; kiểm tra postcondition/probe giúp biết nghiệp vụ đã xảy ra hay chưa. Một DB transaction không thể rollback click đã đến website ngoài. Fixture reset chỉ dùng theo thiết kế môi trường kiểm thử.

Identity guard kiểm tra định vị đúng đối tượng dù locator còn resolve. Khi UI đổi label, replay có healing có thể tìm ứng viên phù hợp, nhưng phải giữ đúng mục tiêu/expectation. Xem `agent/identity/guard.py`, `agent/replay/runner.py`, `agent/healing/healer.py`. Phúc cần hiểu điểm giao và điều kiện Verify/gate; Nghĩa phụ trách sâu thuật toán đánh giá phục hồi và biến thể (UC-05/RQ2).

Research lock là yêu cầu chặn can thiệp tay vào phiên RQ1–RQ3 tại backend. Phiên thường được tiếp quản theo quyền và trạng thái, có event `human_intervention` và cờ `tainted_by_human`. Chứng cứ đó báo tác động của người dùng vào lượt, giúp phân tích tính hợp lệ của kết quả. UI hiển thị chỉ đọc là một biểu hiện, backend cần từ chối lệnh thực sự. Các file `platform/api/streams.py`, `platform/supervisor/runtime.py`, `tests/api/test_browser_stream.py` và `tests/browser/test_screencast_and_takeover.py` là các điểm đối chiếu. Đây là ranh giới sử dụng chung với UC-03, đặc biệt trong RQ1.

## 4.5. Agent và Replay [A/B]

Agent ra quyết định từng bước từ quan sát/policy và có giới hạn, sử dụng mục tiêu và kiểm tra thực tế. Replay đi theo các node trong ca đã lưu, có action, checkpoint, branch, loop và khả năng phục hồi tùy policy; đường replay không là một lần lập kế hoạch mới từ đầu. Strict replay giữ định vị và các điều kiện; healing replay có thêm bước tìm ứng viên khi định vị/identity bị sai lệch. Cả hai dùng engine browser, hooks và Verify. Chế độ thực nghiệm RQ3 so cả static script, agent LLM/cascade, replay strict/healing. RQ1 chỉ chọn agent LLM để kiểm soát policy.

### Bài tự luyện code sau chương 4

- Mở `CaseEditorPage.tsx`, tìm `startReadyRun`; qua `api/runs.py`, tìm đúng URL và kiểu response.
- Mở `service.py`, tìm nơi `RunSnapshot` được tạo, nơi `tables.jobs` insert và nhánh `IdempotencyConflict`.
- Mở `leases.py`, tìm `skip_locked=True`; mở `worker.py` và tự giải thích 10 dòng trong `run_once()`.
- Mở `coordinator.py`, tìm `if agent_policy`, `evaluate_completion`, `reduce_verdict`, `evaluate_gate`. Kể được đến đây là engine đã trả gì.
- Mở `agent/planning/runner.py`, chỉ vị trí `observe`, `propose`, `dispatch`, `_collect_checkpoints`, giới hạn vòng lặp. Thử kể đường đi của `NEED_CONTEXT` và một candidate không tồn tại.

# 5. Quan sát và quyết định – trọng tâm thuật toán của Phúc

## 5.1. DOM, cây trợ năng và ảnh [A]

DOM là biểu diễn có cấu trúc của tài liệu web, gồm các phần tử như nút, ô nhập, hàng, tiêu đề. Accessibility tree (cây trợ năng) biểu diễn vai trò, tên được nhận diện và trạng thái để hỗ trợ công cụ trợ năng. Dữ liệu ngữ nghĩa có thể diễn đạt nút là `role=button`, `name=Thêm việc`, visible, enabled, vùng nội dung, v.v. Ảnh màn hình là các pixel, hữu ích khi nội dung chỉ hiện qua hình, canvas hoặc bố cục. Dữ liệu DOM đầy đủ có thể rất dài, chứa nội dung thừa, phần tử ẩn và dữ liệu cần bảo vệ; AgentQA thu scene và chuyển thành tập ứng viên giới hạn. Cần nắm sự khác nhau giữa DOM, biểu diễn ngữ nghĩa rút gọn và ảnh.

| Dữ liệu | Ví dụ tình huống có lợi | Giới hạn |
|---|---|---|
| Ngữ nghĩa | Nút `Thêm việc` có tên duy nhất, textbox có label. | Không đọc được mọi trạng thái canvas/ảnh; tên có thể trùng. |
| Ảnh | Chọn hotspot không có nhãn, nhận biết màu sắc hoặc bố cục. | Tốn dữ liệu, có thể khó hiểu, pixel/tọa độ thay đổi khi cuộn. |
| Ngữ nghĩa + ảnh | Hai ứng viên thiếu tín hiệu phân biệt hoặc đích phụ thuộc vào thị giác. | Cần cơ chế chuyển ảnh, kiểm tra capability và ánh xạ an toàn. |

Token là đơn vị provider dùng để biểu diễn dữ liệu của mô hình. Số token đầu vào/đầu ra, token cache, độ trễ và chi phí phụ thuộc provider/model và loại dữ liệu. Ảnh được provider mã hóa/chuyển đổi bằng cơ chế của họ. Số lần gọi có ảnh là một chỉ số hữu ích riêng, không đồng nhất với số token ảnh hoặc tổng tiền. Đây là lý do thực nghiệm RQ1 ghi nhiều chỉ số.

## 5.2. Semantic Observation → tập candidate [A]

Nguồn `src/agentqa/agent/observation/semantic.py`. `RawScene` chứa danh sách `RawCandidate` lấy từ nguồn browser, metadata trang và scene version. `SemanticObservationBuilder.build()` chuyển candidate sang dạng hợp đồng, gán ID, giữ role/name/text/state/actionability/phạm vi, xử lý dữ liệu nhạy cảm, dùng `BudgetSelector` chọn tập phù hợp. Sau đó tạo `SemanticSnapshot`, dữ liệu payload và `ModalityAudit` để có thể truy vết dữ liệu được sử dụng.

Trích hai dòng quan trọng trong `build()`:

```python
candidates = [self._map_candidate(raw, index) for index, raw in enumerate(scene.candidates)]
selection = self._selector.select(candidates, subgoal_terms=subgoal_terms, mandatory_ids=mandatory_ids)
```

`_map_candidate` gán `candidate_id=f"c{index}"`, role/name/text/visible/actionability, dùng `_opaque_entity`, `_opaque_region`, xử lý redactor/taint trước khi snapshot. Candidate ID chỉ có ý nghĩa trong quan sát tương ứng, không phải selector bền vững qua mọi lần tải trang. `BudgetSelector` ở `observation/selection.py` xếp ưu tiên theo mức liên quan, visibility và mandatory IDs, áp giới hạn số candidate và byte; ghi kept/dropped bytes, estimated tokens và lý do. Khi cắt, có thể thêm sentinel `none/need_more_context`, cho phép báo thiếu ngữ cảnh thay vì phải cố chọn ứng viên còn lại. Profile mặc định ở file `selection.py` có `max_candidates=60`, `max_bytes=32_000`, `max_tokens=8_000`, `max_image_bytes=1_500_000`; vòng chọn thực tế áp giới hạn candidate/bytes và ghi token ước tính. Các trị số này là cấu hình implementation, có thể đổi theo profile.

Ví dụ minh họa payload rút gọn của một trang Taskboard, không phải schema đầy đủ:

```json
{"candidates": [
  {"candidate_id": "c2", "role": "textbox", "name": "Việc mới"},
  {"candidate_id": "c3", "role": "button", "name": "Thêm việc"}
]}
```

Policy nhận mã và đặc điểm để chọn action. Trình thực thi tìm/kiểm chứng đúng đối tượng ở scene hiện thời.

## 5.3. Vision-first và Set-of-Mark [A/B]

Set-of-Mark (SoM) là phương pháp đánh dấu những vùng/phần tử trên ảnh bằng mã để giúp mô hình liên kết thị giác với đối tượng. Tầng browser biết vị trí các ứng viên từ DOM/scene, gắn marker `m0`, `m1`..., vẽ lên ảnh, lưu mapping nội bộ từ marker sang candidate/handle. Mô hình có thể trả marker thay vì tọa độ tự sinh. Trước thực thi phải giải mã marker và kiểm tra đúng scene/hành động. Một marker ở hai ảnh khác nhau có thể chỉ tới đối tượng khác.

Trong `agent/observation/vision.py`, `VisionObservationBuilder.build()` kiểm tra giới hạn byte ảnh, duyệt những raw candidate có box, tạo `VisionMark` gồm x, y, width, height và `ExecutorHandle` có `candidate_ref=f"c{index}"`, `source_id`, box. `layout_digest` gắn mapping với bố cục; `revalidate()` có thể kiểm tra layout digest/marker ở scene mới. `platform/runs/composition.py` dùng `render_set_of_marks` và lưu ảnh marked qua callback. `vision_payload()` dành cho mô hình theo chế độ ảnh. Một số candidate metadata được giữ nội bộ để ground và thực thi; nhánh Vision-first gửi payload ảnh/marker theo cấu hình, bài kiểm thử `tests/agent/test_modality_leaks.py` kiểm soát payload semantic lọt sang nhánh đối chứng.

Trích `AgentObservation.candidate()` tại `agent/planning/observation.py:28`:

```python
def candidate(self, candidate_id: str) -> SemanticCandidate | None:
    resolved_id = self.vision_marks.get(candidate_id, candidate_id)
    return next((item for item in self.candidates if item.candidate_id == resolved_id), None)
```

Ví dụ mapping nội bộ `m4 → c7`. Policy trả `m4`, hàm giải thành `c7`, tìm đối tượng trong candidate list. Không có đối tượng sẽ trả `None` và đi qua guard. SoM là phương pháp tham khảo từ nghiên cứu tác tử web đa phương thức (báo cáo Chương 2 mục 2.2.1, tài liệu [9], [10]). Phần thiết kế của AgentQA ở cách tổ hợp quan sát, ánh xạ, giới hạn, kiểm tra và đánh giá thực nghiệm.

## 5.4. Hybrid Observation – thuật toán cần làm chủ [A]

Phương pháp hybrid ưu tiên ngữ nghĩa rồi bổ sung ảnh theo tín hiệu. Học code theo hai điểm: `agent/observation/hybrid.py` quyết định có cần ảnh; `platform/runs/composition.py` `_AgentHooks.observe()` thực hiện cách thu và xây payload. Hai trục khác nhau gồm **modality** (dữ liệu nhìn thấy) và **policy** (cách quyết định bước).

Luồng của Hybrid, sơ đồ học tập dạng chữ:

```text
RawScene --> SemanticObservationBuilder --> SemanticSnapshot
                                              |
                                       HybridPolicy.decide()
                                              |
                    +-------------------------+-------------------------+
                    |                                                   |
            Không có trigger                                   Có trigger
                    |                                                   |
             semantic_payload                           kiểm tra capability ảnh
                                                                        |
                                                 đủ điều kiện --> chụp ảnh + SoM
                                                 --> semantic payload kèm ảnh
                                                 bị chặn --> ghi lý do / xử lý giới hạn
```

Các trigger thật trong `HybridPolicy._triggers()`:

| Trigger | Điều kiện triển khai | Ví dụ |
|---|---|---|
| `STRUCTURED_NEED_CONTEXT` | Cờ `structured_need_context` được đặt. | Policy trước đề nghị đọc thêm. |
| `VISUAL_REF` | Target có `visual_ref`. | Ca muốn thao tác vật thể có tham chiếu ảnh. |
| `VISUAL_TARGET` | Target khớp visual candidate (`img`, `canvas`, `svg`), hoặc target chưa rõ và có visual candidate không tên. | Hotspot canvas. |
| `AMBIGUOUS_CANDIDATES` | `_ambiguous(candidates, target)` phát hiện ứng viên trùng dấu hiệu trong scope đã lọc. | Hai nút khó phân biệt trong cùng nhóm. |

Trong `_ambiguous()`, hệ thống bỏ candidate engine/sentinel và item thiếu tên, thu hẹp theo role/name của target nếu biết, sau đó kiểm tra trùng bộ `(role, tên casefold/strip, entity_key chuẩn hóa)`. Hai nút cùng tên ở hai thực thể đã phân biệt rõ có thể khác entity key. Nhờ scope, ứng viên trùng ngoài target không tạo escalation vô ích. Trigger được loại trùng. Một quyết định trước đó cần thêm ngữ cảnh được AgentRunner truyền qua `set_observation_hint()` cho lượt sau.

Trích phần chính `HybridPolicy.decide()` (lược nhánh trả về chi tiết):

```python
triggers = self._triggers(target, candidates, structured_need_context)
if not triggers:
    return HybridDecision(use_image=False, triggers=[], reason="semantic_sufficient")
try:
    self._gate.require_image(route=self._route, model=self._model,
                             provider_id=self._provider_id, now=now)
except CapabilityBlockedError as error:
    ...
return HybridDecision(use_image=True, triggers=triggers,
                      reason="image_required", ...)
```

CapabilityGate có receipt theo route/provider/model và thời gian; `require_image()` từ chối nếu receipt thiếu, hết hiệu lực hoặc capability ảnh chưa được xác minh. Khi `_AgentHooks.observe()` có hybrid policy đã cấu hình, dùng quyết định đó; có đường dựng tạm trigger từ scene khi policy không được cấp trong composition. Đây là hai đường implementation hiện tại. Trong nghiên cứu, khả năng ảnh của route/model được xác minh ở khâu admission/conformance, giữ công bằng giữa arm. Không diễn giải rằng mọi provider/phiên đều tự động có vision.

Sau `observe()`, nếu use_image và chụp ảnh thành công, code xây `VisionSnapshot`, mark, lưu image ref/digest, tăng `image_escalations`/`image_calls`, ghép semantic payload kèm `image_escalated` và `escalation_reasons`. Nếu không dùng ảnh, trả dữ liệu ngữ nghĩa. Nhánh Vision-first chủ động xây ảnh/payload vision ở các lượt quan sát có capture. LLMPolicy `_build_request()` thêm `GenerationImagePart` khi observation có image ref và SHA-256. Runtime ghi lại modality và lượt gọi qua ledger. Khung hình live hiển thị người dùng và ảnh gửi model là hai đường dữ liệu có mục đích riêng.

**Bài mô phỏng 1:** target là button “Thêm việc”, chỉ có một candidate ngữ nghĩa rõ, không visual ref, no need-context. Triggers rỗng, dùng semantic. **Bài 2:** target phụ thuộc canvas hoặc model trả cần thêm ngữ cảnh; trigger có mặt, kiểm tra capability, chụp/mark và bổ sung ảnh. Sau bước tiếp theo, kiểm lại target theo scene mới. **Bài 3:** hai “Xóa” khác dòng A và B. Nếu entity scope đã rõ có thể phân biệt bằng ngữ nghĩa. Nếu vẫn mơ hồ, escalation/guard/refusal phù hợp; assertion không được thay đổi cho khớp thao tác nhầm.

Các test hồi quy nên đọc: `tests/agent/test_hybrid_escalation.py`, `test_phase1_upgrades.py` (target ambiguity), `test_modality_leaks.py`, `test_vision_grounding.py`, `test_budgets.py`. Hãy mô tả một test semantic đủ → no image và một test mơ hồ → trigger, cùng test vision-first không rò DOM payload.

## 5.5. LLM Policy [A]

File `agent/policies/llm.py`, lớp `LLMPolicy`. `_build_request()` tạo request từ plan goal, subgoals, observation payload, history, allowed_operations và schema response. URL/title được thêm theo chế độ phù hợp; nếu có image ref/digest thì thêm `GenerationImagePart`. `GenerativeModelPort.generate()` gửi request thông qua adapter, trả `GenerationResult` với output, usage và metadata. `_parse()` nhận structured response hoặc trích JSON object từ text. `parse_agent_decision()` chuẩn hóa decision/action/value/ratio. Nếu parse sai lần đầu, `_repair()` có thể gọi lại với mục đích REPAIR, giới hạn `max_repair` mặc định 1. Sau đó `_to_outcome()` chuyển kết quả thành PolicyOutcome/AgentProposal hoặc lỗi/stop/need context.

Ví dụ output học tập tương ứng schema (dữ liệu minh họa):

```json
{
  "decision": "action", "operation": "click", "candidate": "c3",
  "intent": "Tạo việc mới", "confidence": 0.85,
  "rationale": "Nút Thêm việc phù hợp với mục tiêu"
}
```

Trong code thật, `decision=stop` chuyển `ProposalKind.STOP`; `need_more_context` chuyển `NEED_CONTEXT`. Với action cần target, candidate phải tồn tại. `_to_outcome()` kiểm tra candidate visible/actionability và nếu confidence được cung cấp thì xét `confidence_min`. Code runner còn kiểm tra candidate và điều kiện thực thi. Điểm tự tin của mô hình chỉ là một tín hiệu; lỗi schema, locator, side effect và assertion đều cần cơ chế độc lập. Model không được sử dụng suy luận chủ quan làm verdict.

## 5.6. Jev Cascade Policy [A]

Cascade là chuỗi quyết định theo cấp chi phí/khả năng. Mô hình quyết định nhận state và câu hỏi hẹp trên tập hữu hạn, thay vì phải sinh toàn bộ hành động tự do. `JevCascadePolicy` (`agent/policies/cascade.py`) tạo tập `CascadePair` gồm operation/candidate_id/intent. `enumerate_pairs()` bỏ candidate engine, ẩn, disabled/offscreen và role không có operation phù hợp. `ROLE_OPERATIONS` ánh xạ ví dụ button/link/listitem → click, textbox → fill, combobox → select, checkbox/radio → check.

Tại sao ghép cặp? Nếu hỏi operation và target độc lập, model có thể chọn `fill` và nút “Đăng nhập”, tạo cặp vô lý. Khi cho chọn một pair đã xác định, không gian quyết định được giới hạn có ý nghĩa. Tập criteria thêm sentinel `none/need_more_context` để có đường từ chối. `DecisionRequest` nhận trạng thái mục tiêu, subgoals, URL, candidates, history và câu hỏi `next_action` (Choice) cùng `progress` (Noul). Ở bước điều hướng đầu theo plan có đường xử lý phù hợp, không phải mọi bước đều gọi model Decision.

| Câu hỏi có kiểu | Cách dùng | Ví dụ |
|---|---|---|
| Choice | Chọn một phương án trong criteria và phân phối xác suất. | `p0` fill textbox, `p1` click button, `none` cần thêm dữ liệu. |
| Noul | Tín hiệu có/không theo giá trị trong khoảng 0..1. | Mục tiêu ca đã hoàn thành? |
| Score | Chấm một giá trị trên các mức có legend và confidence. | Xếp mức phù hợp của ứng viên phục hồi. |

JevCascadePolicy nhận answer `progress`, nếu `NoulAnswer.noul >= progress_stop` có thể đề xuất STOP. Sau đó kiểm tra ChoiceAnswer, sentinel, pair có tồn tại và các ngưỡng. Đoạn thật ở `cascade.py`:

```python
probabilities = choice.probabilities
p_max = max(probabilities.values(), default=0.0)
ranked = sorted(probabilities.values(), reverse=True)
margin = ranked[0] - ranked[1] if len(ranked) > 1 else ranked[0] if ranked else 0.0
below_threshold = (
    choice.confidence < self._profile.confidence_min
    or p_max < self._profile.p_max_min
    or margin < self._profile.margin_min
)
```

Margin là khoảng cách giữa hai lựa chọn đầu. Nếu top-1=0,60 và top-2=0,35 thì margin=0,25. Nếu top-1=0,51, top-2=0,49 thì margin=0,02 (lựa chọn mơ hồ). `_escalate()` gọi fallback LLM khi profile cho phép degradation và có fallback, đánh dấu `escalated` và `degraded` theo lý do; nếu không có điều kiện thì trả thất bại `escalation_blocked`. Các nguyên nhân như danh sách candidate bị cắt, không có pair, provider lỗi, thiếu answer, `none`, pair ngoài tập và dưới ngưỡng đều được xử lý. Khi pair hợp lệ đủ ngưỡng, policy dựng AgentProposal để runner/guard kiểm tra và dispatch. LLM fallback có thể sinh đề xuất có lỗi, và degraded có tác động đến gate.

Các mặc định hiện tại trong `agent/policies/profiles.py`:

| Profile mặc định | Confidence min | p_max min | Margin min | Progress STOP | Max steps / stuck |
|---|---:|---:|---:|---:|---|
| LLM | 0,6 | Theo mặc định hợp đồng; policy LLM xét confidence nếu được trả | Theo mặc định hợp đồng | Theo mặc định hợp đồng | 24 / 3 |
| Jev Cascade | 0,6 | 0,5 | 0,2 | 0,9 | 24 / 3 |

Version của các profile mặc định có hậu tố `uncalibrated`. Ngưỡng là rule chấp nhận trong cấu hình tương ứng, chưa phải xác suất đã được hiệu chuẩn chung cho mọi ca. Hồ sơ calibration của chữa locator trong RQ2 là bài toán liên quan nhưng khác policy chọn bước Agent.

**Bài tập miệng:** Choice p2 với confidence=0,75, probabilities p2=0,65, p1=0,25, none=0,1. Margin 0,40 và p_max 0,65 đủ ngưỡng mặc định cascade, nên chọn pair sau các kiểm tra khác. Nếu confidence=0,55 hoặc margin=0,05 thì xem xét fallback theo cấu hình. Nếu progress Noul=0,95, chỉ là đề xuất stop; cuối cùng Verify dựa vào kết quả checkpoint.

## 5.7. Ma trận policy và modality [A]

Theo `contracts/policies.py`, `LLM` chấp nhận Semantic, Hybrid, Vision-first; `JEV_CASCADE` chấp nhận Semantic/Hybrid. `validate_mode_policy_modality()` từ chối cấu hình agent không tương thích. Các chế độ replay đi theo quy tắc riêng. RQ1 chọn ba modality và cùng LLM; cascade là chiều policy khác được dùng trong nghiên cứu khác. Vì vậy kết quả RQ1 không thể dùng để khẳng định cascade tiết kiệm bao nhiêu. Hình ở slide 08 trình bày cả quan sát lai và cascade, hãy tách lời nói thành hai ý và nêu cách kiểm soát biến khi chuyển sang RQ1.

## 5.8. Trace, usage, budget và chi phí [B]

Execution budget giới hạn số bước/call/thời gian/tài nguyên theo cấu hình. Khi vượt giới hạn, hệ thống ghi nguyên nhân thay vì chạy vô hạn. `AgentRunner` giới hạn max_steps và stuck; observation có budget candidate/byte. Trong `platform/runs/composition.py`, `LedgeredGenerative.generate()` và `LedgeredDecision.decide()` bọc adapters để ghi model call; `models/usage.py` có `CallLedger`, `AttemptLedger`, `parse_provider_usage`. Một lượt proposal, repair, decision, retry/escalation có thể sinh nhiều receipt/call. `ModelCallRecord` lưu nhận diện route/model, purpose, outcome, usage, thời gian và provenance theo hợp đồng. `platform/usage/service.py` cung cấp lưu/tổng hợp theo run. Cache hit có ngữ nghĩa khác gọi thật; thiếu usage/cost giữ trạng thái unknown. Giá API lấy theo nguồn giá và điều kiện ghi nhận đã chốt, tổng chi phí mô hình được báo riêng với chi phí hạ tầng và hóa đơn thật.

Trace giúp xem trình tự, lỗi và chứng cứ. Artifact là vật chứng (ảnh, log, dữ liệu đính kèm đã xử lý) được lưu và tra theo quyền/ref. Usage không chỉ đo số lần gửi ảnh. Ví dụ model có thể gửi nhiều lượt văn bản để giải quyết tác vụ khó, dẫn đến tổng chi phí cao ngay cả khi gọi ảnh bằng 0.

# 6. Verify – từ dữ kiện đến kết luận độc lập

## 6.1. Assertion và bằng chứng [A]

Policy chỉ quyết định đề xuất hành động. Để xem yêu cầu nghiệp vụ được thỏa hay không, `RunCoordinator` yêu cầu các hooks thu thập dữ kiện browser vào facts (target trạng thái, số lượng, URL, network entries, download, screenshot...). `verify/evaluators/` chứa các evaluator cụ thể cho element, entity, URL, network, download và visual. Verify chỉ dùng Contracts và dữ kiện đầu vào, không có quyền điều khiển browser từ policy hay gọi mô hình để tự chấm lời của agent. `platform/runs/facts.py` và `_CoordinatorHooks.evaluate_checkpoint()` trong `runs/coordinator.py` cung cấp đường kết nối dữ kiện và ghi kết quả assertion.

Đọc `verify/evaluators/entities.py`, phần `COUNT_EQUALS`:

```python
count = facts.count(target)
if assertion.comparator == Comparator.COUNT_EQUALS:
    expected, error = dynamic_value(assertion.expected, facts)
    if error is not None:
        return capability(error)
    if isinstance(expected, bool) or not isinstance(expected, int):
        return capability()
    return from_bool(count == expected, observed=f"count={count}")
```

Trong code còn kiểm tra scope thực thể, target và các comparator khác. Với `item_exists_once`, expected=1. Nếu facts xác định đúng scope tên việc và count=1, assertion đạt. Nếu count=2, assertion không đạt về nghiệp vụ. Nếu mất bằng chứng/quy tắc không áp dụng hoặc không đủ capability, cần ghi lý do; không đánh đồng lỗi xác minh với ứng dụng sai.

## 6.2. Completion proof [A]

`verify/completion.py` tạo `CompletionPlan.from_case(case)`, lưu danh sách required nodes, required assertions, mối liên hệ checkpoint và điều kiện nhánh; `ExecutionProof` từ các node đã thăm, branch decisions và checkpoint receipts. `evaluate_completion(plan, proof)` kiểm chứng đã đi qua phần bắt buộc và có bằng chứng; branch được xét theo phạm vi áp dụng. Ví dụ ca Taskboard yêu cầu node `add_item`, `result` và `item_exists_once`. Một mô hình báo "đã tạo" nhưng không có checkpoint receipt hoặc chưa thực thi node bắt buộc sẽ thiếu proof cần thiết. Với branch/loop, chỉ xét điều kiện áp dụng theo bằng chứng đường đã đi; không tự loại assertion khó để chuyển thành pass.

## 6.3. Verdict [A]

`verify/verdict.py:25` định nghĩa `reduce_verdict(run_id, attempts, required_assertions=...)` tạo `RunResult`. `AttemptEvidence` chứa execution status, assertions, completion, applicability, revision readiness và annotations khác. Code xét final status, quét attempt có proof phù hợp, ưu tiên assertion bắt buộc có bằng chứng chứng minh lỗi nghiệp vụ, kiểm tra assertion thiếu/lỗi/thất bại thiếu chứng cứ và completion. Các terminal lỗi/hủy và revision chưa ready được xử lý theo quy tắc kết luận. Mã chỉ tạo verdict `PASSED` khi đủ điều kiện bắt buộc, trạng thái và proof hợp lệ; một lý do cụ thể được lưu cho `FAILED` hoặc `INCONCLUSIVE`.

| Tình huống minh họa | Verdict theo nguyên tắc |
|---|---|
| Điều kiện bắt buộc được chứng minh fail, ví dụ count=2 có evidence | Failed (có business failure evidence). |
| Hết step budget, chưa có completion proof hoặc assertion thiết yếu | Inconclusive. |
| Required assertions phù hợp đều đạt, proof đầy đủ, revision ready và thực thi hợp lệ | Passed. |
| Execution đang chạy chưa terminal | Chưa có verdict cuối (`None`). |

## 6.4. Gate [A]

Gate là bước xét kết quả có đủ điều kiện sử dụng theo hồ sơ kiểm thử. `GateContext` ở `verify/gate.py` có `completed`, `revision_ready`, `evidence_ok`, `healed`, `healing_guards_ok`, `degraded`, `provisional`. `GateDecision` chứa result, reasons, accepted và business_failure.

| `evaluate_gate` tại dòng 40 | Kết quả/lý do |
|---|---|
| Verdict None | Error – verdict active. |
| Verdict Failed | Refused – business_failure. |
| Verdict Inconclusive | Refused – verdict inconclusive. |
| Passed nhưng chưa complete/revision chưa ready/thiếu evidence | Refused, liệt kê lý do. |
| Degraded hoặc provisional | Refused theo gate hiện tại. |
| Có healing và strict | Refused (`healed_not_allowed_in_strict`). |
| Healing dưới `allow_healing` nhưng thiếu guard proof | Refused (`healing_guards_missing`). |
| Passed và toàn bộ điều kiện hợp lệ | Gate Passed, accepted=True. |

Trích logic quan trọng của `evaluate_gate()`:

```python
if context.degraded:
    reasons.append("degraded_not_allowed")
if context.provisional:
    reasons.append("provisional_not_allowed")
if context.healed:
    if profile == STRICT:
        reasons.append("healed_not_allowed_in_strict")
    elif not context.healing_guards_ok:
        reasons.append("healing_guards_missing")
if reasons:
    return GateDecision(result=GateResult.REFUSED, reasons=tuple(reasons))
return GateDecision(result=GateResult.PASSED, accepted=True)
```

Ví dụ RQ3 agent cascade có 22/45 lượt verdict đạt nhưng 0/45 qua gate vì degraded trong mẫu, báo cáo mục 4.3.3. Việc từ chối gate nói đến tiêu chí chấp nhận theo hồ sơ, còn verdict và oracle trả lời các câu hỏi khác. Đây là minh chứng vì sao tách kết quả thành nhiều trường. Khi thầy hỏi “Pass mà gate fail có mâu thuẫn không?”, hãy mô tả một run đã có kết quả nghiệp vụ tốt nhưng quá trình bị suy giảm/thiếu điều kiện gate.

## 6.5. Oracle nghiên cứu và false pass [A]

Oracle là bộ chấm kết quả độc lập từ ground truth của môi trường benchmark. Trong Taskboard, oracle có thể đối chiếu dữ liệu phía ứng dụng và danh tính thực thể đã biết. Agent/healer không được truy ground truth private. Product assertion kiểm tra điều kiện từ bằng chứng đã mô tả trong ca. Oracle đánh giá mục tiêu nghiệp vụ thực tế trong nghiên cứu. Nếu verdict sản phẩm pass trong khi oracle chưa thành công, ghi false pass theo dữ liệu đủ chấm và định nghĩa của nghiên cứu. `platform/evaluation/service.py`, `scoring` và benchmark private/oracle harness là điểm kiểm tra. RQ1 dùng `oracle_task_success` làm endpoint chính để hạn chế tự đánh giá của agent và phát hiện sai lệch sản phẩm.

![Hình 3.22 của báo cáo, trang 44. Kết quả lượt kiểm thử tạo việc.](hinh/hinh_3_22.png){width=16cm}

Khi nhìn hình minh chứng, chỉ vào assertion có expected 1, observed `count=1`, đọc trạng thái thực thi, verdict và gate riêng. Hình này là minh chứng UI cho ca `live_case` trong môi trường kiểm thử; nguồn RQ1 là bộ 180 slot đã lưu trong bundle.

## 6.6. Kiểm thử UC-02 có thể trình bày [B]

| Test file | Điều cần chứng minh |
|---|---|
| `tests/api/test_runs.py` | Submit trả 202 và đọc trạng thái trước worker; gửi cùng key tạo kết quả idempotent. |
| `tests/platform/test_idempotency.py` | Kiểm tra khóa và trường hợp trùng/xung đột theo service. |
| `tests/agent/test_agent_runner.py`, `test_jev_cascade.py` | Vòng chạy, policy và tổ hợp modality. |
| `tests/agent/test_hybrid_escalation.py`, `test_modality_leaks.py` | Escalation có điều kiện, tách payload. |
| `tests/verify/test_truth_table.py`, `test_checkpoint.py`, `test_evidence_errors.py` | Trường hợp verdict/gate/chứng cứ. |
| `tests/faults/test_lease_loss.py`, `test_cancel_barrier.py`, `test_crash_after_effect.py` | Lỗi lease, control barrier và side effect đã xảy ra. |
| `tests/integration/test_chat_to_run.py` | Chat gửi adhoc qua engine/Verify. |
| `tools/ui_harness/scenario_live.py`, `scenario_v2_full.py` | Kiểm tra hành vi UI qua đường sử dụng thực. |

Unit tests, integration tests và E2E phục vụ kiểm chứng implementation. Fake model và fixture cho phép chủ động kiểm điều kiện lỗi/lặp lại với chi phí kiểm thử thấp; nghiên cứu dùng cấu hình live riêng và ghi chi phí. Không đồng nhất số test tự động pass với tỷ lệ oracle của AI. Báo cáo kế hoạch rà soát 14/12 ghi các gate đã chạy ở mốc tương ứng (Pytest 1.072 đạt, 2 skipped; acceptance fake 36/36; UI E2E 7/7). Đây là số liệu kiểm tra theo mốc, không tuyên bố lần ôn tài liệu hiện tại đã chạy lại toàn bộ.

# 7. UC-04 – cấu hình AI và quản lý tác tử

## 7.1. Provider, Driver, Connection và Binding [A]

Một provider là nhà cung cấp dịch vụ mô hình hoặc một mục catalog tương ứng. Một model là model ID của dịch vụ đó, ví dụ model cho vai trò generative. Driver là implementation giao thức HTTP/wire. Connection là cấu hình cụ thể của workspace, có thông tin endpoint, role, model và tham chiếu credential. Binding là lựa chọn kết nối/mô hình dùng cho từng vai trò mặc định trong workspace. Như vậy có thể thay model/provider mà engine vẫn gọi cùng interface. ADR 0004 mô tả việc tách catalog, wire driver và workspace connection để tránh lặp adapter hoặc gắn cứng mọi route vào engine.

| Thành phần | Ví dụ học tập |
|---|---|
| Provider catalog | OpenCode Go, Google Gemini, OpenAI-compatible, Anthropic-compatible, Ollama... |
| Model | `deepseek-v4.1-flash` hoặc `gemini-decision-1` trong nghiên cứu đã chốt. |
| Wire driver | `openai_chat`, `google_gemini`, `anthropic_messages`, `systemone`. |
| Connection | Kết nối riêng workspace W, chọn endpoint/model và credential reference. |
| Binding | Workspace W chọn LLM theo connection A, Decision theo connection B. |

Mã `contracts/providers.py`: `ProviderDefinition` (catalog metadata), `ProviderConnectionSpec` (connection response), `WorkspaceModelBinding` (LLM/Decision refs), `ProviderRole`, `WireProtocol`, `AuthScheme`, `DecisionMode`. `models/catalog.py` giữ catalog và lookup (`get_provider`, `list_providers`); `models/factory.py` xây implementation từ driver/config. `models/drivers/` chứa các driver HTTPX; có driver Google Decisions cho model native decision phù hợp. Danh sách provider được định nghĩa từ catalog hiện hành, gồm các route cũ và các lựa chọn mới. Nghiên cứu dùng manifest pin route/model/mode riêng, nên không bị thay đổi tùy thiết lập BYOK của người dùng.

`GenerativeModelPort.generate(request)` cung cấp phản hồi sinh. `DecisionModelPort.decide(request)` cung cấp answers có kiểu. `RunCoordinator`/policy dùng các ports, decoder/HTTP adapter nhập dữ liệu qua contract. Khi thêm OpenAI-compatible provider dùng chung wire thích hợp, có thể khai báo catalog/connection hoặc dùng custom, thay đổi nhỏ ở ranh giới Models/Platform. Nếu có giao thức mới, bổ sung driver và test conformance.

![Hình 3.21a của báo cáo, trang 42. Cài đặt nhà cung cấp và mô hình mặc định.](hinh/hinh_3_21a.png){width=16cm}

## 7.2. BYOK, API và ProviderService [A/B]

BYOK (Bring Your Own Key) cho phép người dùng cung cấp API key của mình cho provider phù hợp. Khi cấu hình, UI gửi connection request đến `platform/api/providers.py` hàm `create_provider_connection()`, service `create_connection()` (dòng 161) kiểm tra provider, roles, driver, auth, URL, chuẩn hóa danh sách model và tạo connection ID/ref. `CredentialService.create_envelope()` bảo vệ bí mật; ProviderRepository lưu metadata connection; trả `ProviderConnectionSpec`. Probe kiểm tra kết nối, model discovery/capabilities tùy provider; HTTP 200 từ provider có thể chỉ chứng minh nhận request, các capability như image/structured output cần test conformance cụ thể. Endpoint catalog trả lựa chọn, lifecycle có rotate/revoke. Kết nối đang khả dụng và binding đang chọn là hai trạng thái riêng.

Trong service có đoạn thực tế sau (lược dictionary insert):

```python
connection_id = uuid4()
credential_ref = f"provider:{connection_id}"
...
async with self._factory() as session, session.begin():
    await set_scope(session, principal_id=principal_id, workspace_id=workspace_id)
    await self._credentials.create_envelope(
        session, workspace_id=workspace_id,
        credential_ref=credential_ref, plaintext=secret_plaintext, actor=actor,
    )
    ...
    return _row_to_connection(row)
```

Khi chọn model, `update_workspace_model_bindings()` ở `api/providers.py` gọi `ProviderService.set_bindings()` (dòng 487). Hàm đọc connection theo workspace, kiểm tra tồn tại, trạng thái bị disable và role LLM/Decision phù hợp. Nếu model chưa điền, dùng default model của connection; lưu binding và trả `WorkspaceModelBinding` gồm 2 tham chiếu độc lập. `set_bindings` có validation role/connection rõ ràng; khả năng sử dụng model cụ thể còn gắn với discovery/probe và phản hồi provider. Ví dụ connection chỉ hỗ trợ decision sẽ bị từ chối nếu chọn làm LLM. Không diễn giải rằng bước lưu đã chứng minh model có thể thực hiện mọi khả năng.

**API key** dùng cho xác thực provider, cần giữ bí mật. `key_hint` chỉ là thông tin rút gọn/che để người dùng nhận diện. `credential_ref` định danh nơi hệ thống lấy bí mật. `ProviderConnectionSpec` chứa metadata công khai theo quyền, không có trường giá trị API key plaintext. Quay vòng key (rotate) tạo phiên bản credential và vô hiệu grant cũ; revoke thu hồi khả năng sử dụng. Mọi cấu hình thuộc workspace, kết hợp RBAC và RLS. Các tests `tests/api/test_providers.py`, `tests/platform/test_providers.py`, `tests/security/test_provider_byok_security.py` kiểm tra lifecycle, role, key và SSRF.

## 7.3. ProviderResolver và lựa chọn mô hình [A]

Khi runtime cần mô hình, `ProviderResolver` ở `platform/providers/resolver.py` có `resolve_llm()` và `resolve_decision()`, `resolve_pair()`. Với `resolve_llm`, nếu có connection/model override thì sử dụng tham chiếu được truyền. Nếu chưa chỉ định, có service và workspace/principal thì lấy binding của workspace. Nếu tìm được connection, giải credential qua `ProviderService.resolve_connection_secret()`, kiểm tra role, xác định model override hoặc default, gọi factory `create_generative_from_connection()`. Nếu không có connection workspace thì fallback các cấu hình môi trường theo đường phù hợp (`_resolve_llm_from_env`). Decision làm tương tự, xác định decision_mode và dùng `create_decision_from_connection()`. Mô hình có thể cung cấp cùng interface từ nhiều driver.

Profile/session có thể cung cấp lựa chọn ưu tiên tại đường runtime chat (profile có preferred LLM connection/model), người dùng cần kiểm tra cấu hình phiên và workspace. Phân giải mô hình ở run được composition theo spec, môi trường và dependency tương ứng. Truy vết model yêu cầu/thực sự và receipt giúp tái hiện dữ liệu sử dụng. Manifest nghiên cứu khóa cặp route/model/mode hợp lệ, thay đổi workspace không được làm nhiễu gói thực nghiệm.

Đọc `models/factory.py` để thấy factory nhận `driver`, `base_url`, model, credential, connection_id, ledger, retry và cấu hình liên quan, trả `GenerativeModelPort` hoặc `DecisionModelPort`. Engine cần biết contract thay vì hiểu từng HTTP header. Nếu provider bị lỗi rate limit, adapter/retry có giới hạn và ledger ghi attempt. Nếu model đổi schema hoặc vượt capability, có lỗi được phân loại. Các SDK/giao thức HTTP chi tiết ở mức C, nhưng vị trí adapter và vì sao tách driver thuộc mức A.

## 7.4. Native decision và StructuredDecisionAdapter [A]

`native_systemone` biểu thị đường decision có kiểu do provider/driver native hỗ trợ. Ví dụ họ System One của Jev, route Google Decisions native dành cho model `gemini-decision-1` theo resolver hiện hành. `structured_llm` dùng LLM sinh cấu trúc để chuẩn hóa câu hỏi decision. Hai mode có thể trả cùng contract nội bộ nhưng provenance/cách tạo kết quả khác nhau, nên không trộn profile calibration hoặc số liệu khi đánh giá. Tên Jev Cascade là policy, không buộc mọi Decision adapter phải thực sự gọi Jev ở mọi lần chạy. Trong bundle RQ1 dùng LLM thuần, cặp route khai trong manifest có Decision model để khóa bối cảnh nghiên cứu chung.

`models/structured_decision.py` có `compile_decision_schema(request)`, lặp qua `ChoiceQuestion`, `NoulQuestion`, `ScoreQuestion`, tạo JSON Schema cho từng `question_id`. Choice có enum chỉ các keys của criteria, probabilities phải đủ đúng keys, no extra properties. Noul giới hạn 0..1. Score có khoảng mức hợp lệ theo số criteria/legend, confidence và xác suất khi được cung cấp. Adapter gọi generative model theo schema, validate rồi tạo answers tương ứng. `_parse_choice()` kiểm tra lựa chọn thuộc criteria; `_parse_noul()` xác nhận số trong 0..1; `_parse_score()` kiểm tra khoảng score/legend. `normalize_probabilities()` đọc số hữu hạn không âm, tổng dương rồi chia cho tổng để chuẩn hóa; dữ liệu ngoài schema sẽ được phản ánh thành lỗi thay vì chấp nhận ngẫu nhiên.

Ví dụ giá trị minh họa p0=0,7, p1=0,2, none=0,1 có tổng=1. Nếu thiếu key p1 hoặc `selected="p99"` ngoài enum thì adapter từ chối. Giá trị không hợp lệ/âm hoặc tổng bằng 0 phải bị loại. Fail closed nghĩa hệ thống hạn chế hành động khi thiếu dữ liệu đáng tin cậy; sau khi trả lỗi, policy xét fallback/stop theo cấu hình. Đây là ranh giới giữa schema validity và correctness nghiệp vụ.

## 7.5. Envelope encryption và bảo vệ endpoint [B]

Tao giải thích sâu vừa đủ để trả lời hội đồng: khóa API phải có thể khôi phục bởi backend khi cần xác thực với provider, vì vậy dùng mã hóa có khả năng giải mã theo quyền. Hash dùng kiểm tra một chiều trong các trường hợp khác, như mật khẩu đăng nhập hoặc digest; nó không thay chức năng lấy lại API key. AgentQA sử dụng AES-GCM từ thư viện `cryptography`. GCM cung cấp mã hóa xác thực, phát hiện sửa đổi ciphertext/AAD.

Envelope encryption tạo data key ngẫu nhiên để mã hóa secret; master key bảo vệ data key. Trong `platform/security/credentials.py:106`, `EnvelopeService`:

```python
aad = self.aad(workspace_id, credential_id, version)
data_key = self._data_key_source()
wrap_nonce = self._nonce_source()
value_nonce = self._nonce_source()
master = self._keyring.key(self._keyring.current_version)
wrapped_data_key = AESGCM(master).encrypt(wrap_nonce, data_key, aad)
ciphertext = AESGCM(data_key).encrypt(value_nonce, payload, aad)
```

Nonce dùng cho từng thao tác mã hóa. AAD kết hợp workspace_id, credential_id và version (`f"{workspace_id}:{credential_id}:{version}"`), gắn ciphertext với ngữ cảnh bản ghi. Envelope lưu wrapped_data_key, ciphertext, nonce, phiên bản master key, AAD. Master key được quản lý bên ngoài bản ghi DB. Khi mở, dùng master key giải data key, rồi data key giải bí mật; nếu authentication tag không khớp → `EnvelopeError`. `CredentialService` quản lý tham chiếu/version/grant, ProviderService chỉ lưu `credential_ref`/`key_hint` cho connection. Secret phải được lọc trước log/trace/prompt/API response; canary tests kiểm tra rò rỉ trên các sink. Chi tiết toán AES-GCM học ở mức C, thiết kế envelope và lý do dùng cần hiểu B.

Với custom provider, MCP hoặc URL do người dùng nhập, nguy cơ SSRF là backend bị dẫn đến URL mạng nội bộ/metadata nhạy cảm. `platform/providers/probe.py:validate_provider_base_url()` áp kiểm tra URL/IP/DNS và egress theo cấu hình; tests kiểm chặn DNS rebinding/metadata. Ollama/local có chính sách riêng để cho phép kết nối local khi phù hợp. RLS + RBAC giới hạn dữ liệu workspace, guard mạng quản lý endpoint, secret service quản lý bí mật; đây là các lớp bảo vệ khác nhau.

## 7.6. Chat runtime và Agent Profile [A]

Chat runtime là công cụ trợ lý kiểm thử ở cấp workspace. Nó có transcript, lựa chọn profile/model, instructions, skills, tool registry, approvals, context/compaction và MCP. `ChatOrchestrator` trong `platform/chat/service.py` tiếp nhận user message, tạo context, gọi model, xử lý đề nghị tool, kiểm quyền, tạo approval nếu cần, gọi runtime tool và trả kết quả vào lịch sử/stream. Khi tool gửi lượt chạy, quay về `RunService` và engine. Hệ thống lưu chat session/messages/tool approvals, tool result có cấu trúc. Chat runtime với quyền công cụ và engine AgentRunner thực thi ca là hai vòng lặp phục vụ hai cấp công việc; khi chat khởi chạy test, nhiệm vụ cụ thể được giao engine.

| Profile built-in (`platform/chat/profiles.py`) | Vai trò |
|---|---|
| Build – QA Engineer | Phân tích, đề xuất ca và gửi chạy theo quyền. |
| Plan – QA Planner | Chỉ đọc; hạn chế write/execute/external ở tầng code. |
| Triage – Bug Investigator | Điều tra lỗi/run, artifact và healing candidates; giới hạn allowed_tools. |
| Author – Test Author | Soạn và cập nhật ca qua proposal, có quy tắc quyền phù hợp. |

Agent profile là cấu hình tập hợp prompt, base mode, allowed tools, default skills, permission overrides, model ưu tiên. Agent Profile khác Engine PolicyProfile (ngưỡng confidence/max_steps/cascade). Profile build không có nghĩa tự động sửa/chạy mọi thứ; permission evaluator và phê duyệt vẫn được áp dụng. Workspace có thể tạo profile riêng; repo lưu `AgentProfileSpec` và danh sách hợp nhất với built-in.

![Hình 3.21b của báo cáo, trang 43. Hồ sơ tác tử và danh sách kỹ năng.](hinh/hinh_3_21b.png){width=16cm}

## 7.7. PermissionEvaluator [A]

`src/agentqa/platform/chat/permissions.py:72` định nghĩa `PermissionEvaluator.evaluate()`. Tool có tên, nguồn built-in/MCP, risk level READ/WRITE/EXECUTE/EXTERNAL. PermissionEffect là ALLOW, ASK, DENY. Workspace có rule, profile và session có override. Quy trình:

1. Nếu base_mode là Plan và risk không READ → hard DENY. Điều kiện này ở trước mọi override.
2. Nếu built-in tool bị loại bởi danh sách `profile_allowed_tools` có hiệu lực → DENY.
3. Tìm quy tắc theo thứ tự session → profile → workspace. Trong mỗi scope ưu tiên tên chính xác, rồi wildcard cụ thể, sau đó nhóm risk hoặc `*` theo lookup. MCP có namespaced key.
4. Nếu chưa match, MCP mặc định ASK; built-in READ ALLOW, WRITE/EXECUTE/EXTERNAL ASK (fallback ASK).

Trích từ method (lược đối tượng return):

```python
if base_mode is AgentBaseMode.PLAN and risk_level is not ToolRiskLevel.READ:
    return PermissionDecision(effect=PermissionEffect.DENY, ...)
...
for scope_name, rules in (
    ("session", session_overrides),
    ("profile", profile_overrides),
    ("workspace", workspace_rules),
):
    hit = _lookup_rule(rules, candidates, tool_name)
    if hit is not None:
        key, effect = hit
        return PermissionDecision(effect=effect, ...)
```

Permission evaluator chạy ở backend trước khi tool được thực thi. `ChatOrchestrator` (`chat/service.py`, khoảng dòng 857) gọi evaluator; nhánh DENY trả thông tin từ chối, ASK tạo approval qua repository (khoảng 927) rồi xử lý khi người dùng quyết định; ALLOW thực hiện qua ChatToolRuntime. Quyền phiên áp dụng cho đúng tool/context; các endpoint và workspace vẫn kiểm tra quyền RBAC. Nhiều tool write còn theo cơ chế diff proposal để người dùng duyệt nội dung trước khi apply.

Ví dụ: mày đặt workspace `start_*: allow`, profile QA Planner là Plan. Tool `start_case_run` là execute nên vẫn DENY ở bước 1. Trong Build, nếu session rule `start_case_run: ask` và workspace `start_*: allow`, session được xét trước và tạo yêu cầu xác nhận. Khi user đồng ý, hệ thống mới tiến tới đường chạy theo nghiệp vụ. Built-in đọc dữ liệu mặc định ALLOW trong điều kiện quyền phù hợp.

![Hình 3.21c của báo cáo, trang 43. Quyền thực hiện thao tác công cụ.](hinh/hinh_3_21c.png){width=16cm}

## 7.8. Skills, Instructions, Context, MCP và Commands [B]

**Instructions:** chỉ dẫn workspace/profile về nhiệm vụ, quy trình hoặc yêu cầu trình bày. Backend ghép vào context. Đây là dữ liệu hướng dẫn model. Quyền công cụ còn được thực thi ở PermissionEvaluator và các guard khác.

**Skills:** các QA playbook tái sử dụng; built-in `smoke-audit`, `bug-triage`, `healing-review`, `case-authoring`, `regression-compare`. Có parser YAML frontmatter của `SKILL.md` và body markdown, `allowed_tools`. `platform/chat/skills.py` có `parse_skill_markdown()`, `build_skill_index()`, merge skills. `AgentRuntimeRepository` tạo/đọc/cập nhật custom skills theo workspace. ContextAssembler đưa index tóm tắt, tải phần đầy đủ khi được chọn/`load_skill`/`@skill`. Cách progressive loading tránh đưa toàn bộ mọi kỹ năng vào prompt ở từng lượt. Tool do skill gợi ý vẫn phải phù hợp profile/quyền.

**Context engine:** `platform/chat/context.py:ContextAssembler.assemble` phối hợp bốn nhóm dữ liệu: profile/instructions, index skill và skill đã tải, pins/mentions/attachments, lịch sử (kể cả summary compacted). `ContextWindowMeter` ước tính tokens theo từng nhóm, tổng usage_pct và threshold. File attach được chuyển thành excerpt/ref/ảnh theo khả năng model. Khi đến ngưỡng cấu hình (mặc định được thiết kế khoảng 80%) có cơ chế auto compaction. `CompactionService` ở `chat/compaction.py` giữ run IDs, verdicts, diffs và pins, tóm tắt phần lịch sử đủ điều kiện, theo `compacted_up_to_seq`; có thể dùng model và ghi call. Chi tiết toán token ước lượng và prompt là mức C. Mục đích và giữ bằng chứng quan trọng là mức B.

**Tool output spill:** `chat/output_spill.py` định nghĩa mặc định `8*1024` bytes, preview 2400 ký tự. Khi tool output lớn, `ToolOutputSpiller.process` serialize payload, theo cấu hình lưu bản đầy đủ qua ArtifactService nếu có, trả preview và artifact ref để đọc tiếp bằng `read_artifact_excerpt`. Ngưỡng này là cấu hình tool-output v2, khác budget candidate semantic và khác context window. Nghĩa của spill là giữ tham chiếu đầy đủ thay vì dồn log lớn vào mỗi request model.

**MCP (Model Context Protocol):** giao thức kết nối công cụ bên ngoài để runtime có thể khám phá và gọi tool có cấu trúc. `platform/chat/mcp.py:McpClientService` quản lý server theo workspace, kiểm URL/egress, giải token đã bảo vệ, `_rpc_call`, `sync_server()` (`tools/list`), `invoke_tool()` (`tools/call`); tool được đặt tên `mcp.<server>.<tool>` và đi qua quyền. V2 tập trung remote HTTP/Streamable HTTP/SSE; ADR 0004 chọn phạm vi này. MCP là công nghệ tham khảo, các ranh giới bảo mật/quyền triển khai trong AgentQA cần hiểu.

**Custom Slash Commands:** lệnh như `/plan`, `/build`, `/compact`, `/run`, `/case`, `/compare`, `/skill` dùng để chuyển mode hoặc mở rộng prompt/điều phối. `chat/commands.py:CommandExpander` phân tích args, template và xử lý lệnh. Workspace custom commands là cấu hình macro có tham số; lệnh hệ thống có định nghĩa riêng. Một macro gọi tool vẫn qua quyền. Phân biệt command hội thoại với command browser có receipt.

**Repo và API:** `src/agentqa/platform/api/agent_runtime.py`: `update_agent_settings`, `create_agent_skill`, `create_agent_profile`; `platform/chat/repository.py`: `upsert_settings`, `create_skill`, `create_profile`, quản lý MCP/commands/approvals. Các UI `apps/web/src/features/agent-config/SkillsManager.tsx`, `ProfilesManager.tsx`, `PermissionsMatrix.tsx`, `InstructionsEditor.tsx`, `McpServersManager.tsx`, `CommandsManager.tsx`. Migration `0015_provider_connections.py` và `0016_agent_runtime_and_chat.py` tạo bảng tương ứng, cùng RLS. Backend dùng repository/service để ghi dữ liệu; frontend chỉ gọi API.

## 7.9. Kiểm thử UC-04 [B]

| File | Mục đích học |
|---|---|
| `tests/api/test_providers.py` | Connect → probe/binding/rotate/revoke, RBAC chặn viewer mutate. |
| `tests/security/test_provider_byok_security.py` | AES-GCM, key rotation, canary và kiểm URL/rebinding. |
| `tests/models/test_drivers.py`, `test_structured_decision.py` | Adapter các giao thức và validate kết quả có kiểu. |
| `tests/experiments/test_decision_mode_guard.py` | Ràng buộc provenance/mode trong thực nghiệm. |
| `tests/platform/test_skills_profiles_permissions.py` | Parse/export skill, profile và ưu tiên quyền, Plan hard block. |
| `tests/platform/test_context_compaction.py` | Context/compaction, giữ facts quan trọng. |
| `tests/platform/test_mcp_and_commands.py`, `tests/security/test_mcp_ssrf.py` | MCP/config/commands và URL guard. |
| `tests/database/test_chat_rls.py`, `tests/api/test_agent_runtime.py` | Phạm vi dữ liệu và API quản lý cấu hình. |

**Tự luyện:** mở `ProviderService.create_connection`, xác định nơi tạo credential_ref và gọi CredentialService; tìm `set_bindings` và thử giải thích cách cấm chọn role không phù hợp. Mở `PermissionEvaluator.evaluate` và tự tính kết quả từ ba scope với Plan/Build. Mở `_parse_choice` và chỉ nhánh lỗi cho model chọn ngoài criteria.

# 8. Ôn biểu đồ UML và báo cáo

## 8.1. Kiến thức đọc UML từ đầu [A]

Use case diagram mô tả tác nhân bên ngoài và chức năng nhìn từ người sử dụng. Một UC là mục tiêu nghiệp vụ có tiền điều kiện, kịch bản chính, ngoại lệ và hậu điều kiện. Class diagram mô tả cấu trúc tĩnh: tên lớp, thuộc tính, phương thức, kiểu và quan hệ. Sequence diagram mô tả tương tác theo thời gian (từ trên xuống), giữa actors và lifelines, với thông điệp gọi và trả về.

| Ký hiệu | Cách giải thích khi bị hỏi |
|---|---|
| `<<boundary>>` | Lớp biên tương tác UI/API hoặc người sử dụng. Ví dụ RunLaunchView, ProvidersPage. |
| `<<control>>` | Điều phối/kiểm soát nghiệp vụ. Ví dụ RunService, RunWorker, ProviderService. |
| `<<entity>>` | Dữ liệu dùng qua các lớp, ví dụ SubmitRequest, ExecutionSpec, RunSnapshot. Entity UML có thể là DTO/value object, không bắt buộc tương ứng trực tiếp bảng SQL. |
| `<<enumeration>>` | Kiểu gồm tập giá trị hữu hạn, ví dụ Verdict, ProviderRole, DecisionMode. |
| `+` và `-` | Thuộc tính/phương thức public và private theo ký hiệu UML. Python dùng quy ước tiền tố underscore cho implementation nội bộ. |
| `method(p:T): R` | `method` nhận p kiểu T, trả R. `?`/None biểu thị có thể vắng mặt. |
| Association (nét liền có/không hướng) | Quan hệ tham chiếu giữa đối tượng, có thể kèm role, bội số. |
| Dependency (mũi tên nét đứt) | Bên dùng phụ thuộc vào bên được dùng qua lời gọi/kiểu dữ liệu, không cần giữ tham chiếu bền vững như quan hệ thuộc tính. |
| Generalization (tam giác rỗng) | Kế thừa/chuyên biệt hóa từ lớp con đến lớp cha. |
| Aggregation/composition | Quan hệ toàn thể–thành phần; composition (hình thoi đặc) hàm ý vòng đời thành phần gắn với toàn thể, chỉ dùng khi có căn cứ. |
| `1`, `0..1`, `0..*`, `0..2` | Số đối tượng có thể liên hệ tại đầu quan hệ: đúng 1, tùy chọn 0 hoặc 1, nhiều kể cả 0, tối đa 2. Đọc đầu đích của liên kết khi xuất phát từ lớp kia. |
| Lifeline | Đối tượng/vai trò tham gia theo thời gian, hình đầu và đường kẻ dọc. |
| Activation bar | Khoảng đang xử lý một lời gọi. Mũi tên nét liền là thông điệp gọi, nét đứt dùng cho trả về. Self-call là lời gọi nội bộ. |
| `loop` | Tương tác lặp, ví dụ worker thăm dò. |
| `alt` | Các nhánh thay thế nhau theo điều kiện, ví dụ claim không có job hoặc có job hợp lệ. |
| `opt` | Tương tác tùy điều kiện, ví dụ dùng Agent policy. |

ERD ở Hình 3.4 biểu diễn bảng và khóa, khác mục đích class diagram. Các tên lớp như `RunApi`, `ProviderApi`, `AgentRuntimeApi`, `VerifyGate`, `AgentExecution`, `Lifespan` là nhóm chức năng thiết kế; code tổ chức bằng module/hàm hoặc component React theo thực tế. Khi hội đồng yêu cầu tìm phương thức, mở module chức năng tương ứng và nêu tên chính xác. Các DTO/return type trong UML giúp đọc hợp đồng, có thể biểu diễn rút gọn so với kiểu thực tế.

## 8.2. Hình 3.7 – biểu đồ lớp UC-02 [A]

![Hình 3.7 của báo cáo cập nhật UML, trang 28. Biểu đồ lớp UC-02.](hinh/hinh_3_7.png){width=16cm}

Đọc biểu đồ theo ba đường, từ nhóm lớp biên dưới bên trái lên RunService, đường xử lý nền ở giữa/phải rồi đường Agent/Verify phía trên. Bảng này giải thích các lớp/kiểu quan trọng để có thể chỉ vào bất kỳ vùng chính của hình.

| Nhóm lớp/kiểu trong hình | Trách nhiệm và truy vết |
|---|---|
| RunLaunchView, SubmitRunRequest, SubmitRunResponse | Biên gửi ca và DTO HTTP. `CaseEditorPage.tsx:startReadyRun`, `api/runs.py`. |
| RunApi, SubmitRequest, SubmitOutcome | API kiểm quyền, chuẩn hóa request; service trả mã, digest, trạng thái tiếp nhận. |
| RunService, RunSnapshot, JobRecord, EventService, AppendedEvent | Lưu run/snapshot/job và sự kiện. `runs/service.py`, `contracts/runs.py`, `storage/tables.py`, `events/service.py`. |
| Lifespan, EmbeddedLocalWorker | Khởi động vòng xử lý nền trong chế độ local. `api/application.py`, `runs/embedded_worker.py`. |
| RunWorker, JobQueue, ClaimResult, WorkerSummary | Nhận job, load spec, điều phối, ghi kết quả, release. `runs/worker.py`, `queue/leases.py`. |
| RemoteCoordinator, SupervisorServer, SupervisorRuntime | Đường gọi cách ly tiến trình browser/runtime. `runs/worker_daemon.py`, `supervisor/server.py`, `runtime.py`. |
| RunCoordinator, ExecutionSpec, ExecutionOutcome | Ghép các thành phần, nhận spec và trả kết quả. `runs/coordinator.py`. |
| AgentExecution, AgentModels, CoordinatorHooksPort, CaseContent, TaintRegistry | Ghép model và hooks cho engine, lấy dữ kiện/dispatch, dữ liệu case và bảo vệ dữ liệu. `runs/composition.py`, Contracts và taint handling. |
| AgentRunner, AgentRunOutcome, RunBundle | Vòng lặp agent, dữ liệu các bước rồi đổi sang cấu trúc bundle chung. `agent/planning/runner.py`, `runs/composition.py`. |
| VerifyGate, GateContext, Verdict, GateDecision | Xét điều kiện gate từ verdict và context. `verify/gate.py`, `contracts/runs.py`. |
| RunDetailPage, RunReadModel, RunDetailResponse | Biên đọc kết quả qua API, dùng `run_detail(workspace_id, principal_id, run_id)`. |

Các quan hệ nên nhớ: `RunWorker` có thuộc tính `queue` và `coordinator`; đích 1 cho từng worker ở cấu hình đã dựng, một dependency có thể phục vụ nhiều worker. `SupervisorServer` giữ `_runtime` và `_coordinator` tùy cấu hình; `RunCoordinator` giữ `runtime` và `_active_spec` có bội số 0..1 (spec đang hoạt động). `RunService` giữ `_events` (một EventService theo instance). Các mũi tên nét đứt tới SubmitRequest/Outcome, ClaimResult, AgentRunOutcome, GateDecision biểu thị dùng kiểu dữ liệu hoặc trả kết quả. Hãy nối đúng mũi tên với thuộc tính hoặc chữ ký constructor/phương thức khi được hỏi. Ví dụ `RunWorker.run_once(): WorkerSummary?` phù hợp khi claim None thì trả None. `JobQueue.claim(worker_id, lease_seconds=30, ...): ClaimResult?`; `release(lease_id, job_state)` dùng lease thay vì run_id vì giải phóng quyền giữ việc cụ thể.

## 8.3. Hình 3.8 – biểu đồ tuần tự UC-02, 45 bước [A]

![Hình 3.8 của báo cáo cập nhật UML, trang 29. Biểu đồ tuần tự UC-02. Có thể phóng to hình để đọc số bước.](hinh/hinh_3_8.png){width=16cm}

| Bước trong ảnh gốc | Thông điệp/diễn biến | Cách giải thích |
|---|---|---|
| 1–2 | Lifespan → EmbeddedLocalWorker `start()`; `_loop()` tự chạy. | Khởi động worker nền khi API lifespan bắt đầu ở chế độ nhúng. |
| 3–4 | Người kiểm thử chọn chạy ca đã chốt; RunLaunchView `startReadyRun()`. | UI lấy lựa chọn ca/môi trường, gọi client. |
| 5–7 | `submit_run(req, ws, body)`; RunApi gửi ca; RunService `submit(request)`. | req là HTTP request, ws là workspace UUID, body là DTO; service thực hiện giao dịch. |
| 8–10 | `SubmitOutcome`; HTTP 202 + `SubmitRunResponse`; hiển thị mã lượt. | Mới tiếp nhận, mã được sử dụng để tra cứu sau. |
| 11–15 | Vòng `poll_once()` → `run_once()` → xin job → `claim(worker_id)` → `ClaimResult hoặc None`. | Loop thăm dò độc lập; job/lease là kết quả cấp quyền thực thi. |
| 16 | Nhánh alt không nhận việc, `None`. | Kết thúc lần thăm dò, vòng sau có thể tìm tiếp; không tạo ExecutionSpec thiếu job. |
| 17–18 | `_load(execution_id)`; RemoteCoordinator `execute(spec)`. | Load snapshot/revision/môi trường; truyền spec có đủ thông tin. |
| 19–21 | `run_execution` → SupervisorServer `_dispatch(payload)` → RunCoordinator `execute(spec)`. | `run_execution` là loại thông điệp; server định tuyến tới nghiệp vụ thực thi qua ranh giới tiến trình. |
| 22–24 | opt Agent policy: `run_agent_bundle(coord,spec,hooks,case,models,taint)`; gọi AgentRunner `run()`. | AgentExecution là nhóm hàm ghép model và hooks, runner thực hiện vòng lặp. |
| 25–27 | `AgentRunOutcome` → `bundle_from_agent(outcome)` → `RunBundle`. | Chuẩn hóa dữ liệu để coordinator xử lý Verify chung. Nhánh replay đi qua ReplayRunner theo policy trong code. |
| 28–30 | Yêu cầu đánh giá; `evaluate_gate(profile, verdict, ctx)` → `GateDecision`. | Coordinator trước đó đã thu assertion/completion và `reduce_verdict`. Hình rút gọn bước kiểm chứng để thể hiện gate. |
| 31–33 | `ExecutionOutcome` → dữ liệu kết quả → `ExecutionOutcome` trở về worker. | Trả qua supervisor/remote, gồm status và kết quả nghiệp vụ. |
| 34–38 | `_finalize(spec,outcome)` → trả quyền → `release(lease_id,state)` → xác nhận → `WorkerSummary`. | Ghi kết quả rồi kết thúc job; lease được giải phóng theo trạng thái thực thi. |
| 39–42 | Người kiểm thử mở RunDetailPage → `get_run_detail(req,ws,run_id)` → RunReadModel `run_detail(ws,uid,run_id)`. | Lượt đọc độc lập, uid là principal dùng kiểm quyền/phạm vi. |
| 43–45 | Chi tiết đã lưu → `RunDetailResponse` → hiển thị assertion, verdict, gate. | UI đọc bằng chứng và các trường kết quả, không chấm lại bằng thuật toán riêng. |

Nếu thầy hỏi ở đâu bắt đầu thực thi, chỉ nhóm 17–27, còn bước 5–10 là tiếp nhận. Nếu hỏi tại sao thứ tự thời gian hình có HTTP response trước poll, giải thích worker nền không phụ thuộc phản hồi trên browser; hình trình bày kịch bản thông thường. Bước 22 có `opt` cho Agent; RunCoordinator thực tế còn nhánh Replay. Nếu thầy chỉ `evaluate_gate` và hỏi verdict từ đâu, mở `reduce_verdict` trong code (chương 6). Trường hợp load exception/quarantine và cancel không vẽ hết do sơ đồ là kịch bản chuẩn cùng một số nhánh liên quan; nêu code xử lý. Nếu đọc `/result` quá sớm API 409; `/detail` có thể đọc dữ liệu tiến độ.

## 8.4. Hình 3.11 – biểu đồ lớp UC-04 [A]

![Hình 3.11 của báo cáo cập nhật UML, trang 33. Biểu đồ lớp UC-04.](hinh/hinh_3_11.png){width=16cm}

| Lớp/kiểu | Trách nhiệm và code |
|---|---|
| ProvidersPage | Biên quản lý connection/binding, gọi API. `features/providers/ProvidersPage.tsx`, `ConnectProviderDialog.tsx`. |
| ProviderApi | `create_provider_connection`, `update_workspace_model_bindings`; quyền và DTO. `platform/api/providers.py`. |
| ProviderConnectionCreateRequest, WorkspaceModelBindingUpdateRequest | Dữ liệu truyền khi tạo connection/đổi model. `api/providers.py`. |
| ProviderService | `create_connection`, `set_bindings`; kiểm tra, ghi connection/binding. `platform/providers/service.py`. |
| CredentialService, CredentialVersion | Tạo và lưu credential mã hóa theo ref/version. `platform/security/credentials.py`. |
| ProviderConnectionSpec, WorkspaceModelBinding | Metadata connection, LLM/Decision connection/model theo workspace. `contracts/providers.py`. |
| ProviderRole, WireProtocol, DecisionMode, AuthScheme | Các enum chuẩn hóa vai trò, driver, chế độ decision, xác thực. `contracts/providers.py`. |
| SkillsManager, ProfilesManager, PermissionsMatrix | Các biên quản lý skill/profile/rule; `features/agent-config/`. |
| AgentRuntimeApi | `create_agent_skill`, `create_agent_profile`, `update_agent_settings`; `platform/api/agent_runtime.py`. |
| SkillCreateRequest, ProfileCreateRequest, AgentSettingsUpdateRequest | DTO yêu cầu ghi cấu hình. Tìm trong `api/agent_runtime.py`. |
| AgentRuntimeRepository | `create_skill`, `create_profile`, `upsert_settings`, CRUD theo workspace. `platform/chat/repository.py`. |
| SkillSpec, AgentProfileSpec, WorkspaceAgentSettings, AgentBaseMode, SkillSource | Dữ liệu và enum cấu hình runtime, `contracts/agent_runtime.py`. |

Quan hệ quan trọng: `ProviderService._credentials: CredentialService` có đích 1, do service cần dependency để bảo vệ bí mật. `WorkspaceModelBinding` tham chiếu tối đa hai connection cho hai role (0..2 ở đích, có thể cùng một connection nếu hỗ trợ vai trò); binding có thể chưa chọn model. UML mô hình các tham chiếu của nhóm kết nối, code dùng hai trường UUID riêng. AgentProfileSpec có `preferred_llm_connection_id` tùy chọn. Các ProviderRole/DecisionMode/WireProtocol/AuthScheme là kiểu dùng trong request/spec, không phải tác tử gọi dịch vụ qua mạng. Các biên gọi API, API chuyển nghiệp vụ quản lý skill/profile/settings vào repository. PermissionEvaluator thực thi quyền ở runtime khi tool được gọi, ngoài kịch bản ghi cấu hình của hình.

## 8.5. Hình 3.12 – biểu đồ tuần tự UC-04, 42 bước [A]

![Hình 3.12 của báo cáo cập nhật UML, trang 34. Biểu đồ tuần tự UC-04. Có thể phóng to hình để đọc số bước.](hinh/hinh_3_12.png){width=16cm}

| Bước | Thao tác/thông điệp trong ảnh gốc | Giải thích |
|---|---|---|
| 1–3 | Thêm kết nối, `saveConnection(form)`, `create_provider_connection(req,ws,body)`. | UI thu input, API kiểm quyền và dữ liệu. |
| 4–6 | `create_connection(ws,uid,actor,provider,label,key,driver,roles,url,auth,header,meta,models,model,mode)`; gọi bảo vệ key; `create_envelope(session,ws,ref,secret,actor)`. | Service nhận workspace/principal/actor, chọn driver/roles, validate endpoint/model, tạo tham chiếu. CredentialService lưu envelope trong transaction. |
| 7–10 | `CredentialVersion`; `ProviderConnectionSpec`; thông tin kết nối công khai; UI hiển thị. | Trả ref/version và metadata, không trả plaintext API key. |
| 11–13 | Chọn model theo vai trò, `saveBindings(form)`, `update_workspace_model_bindings(req,ws,body)`. | Người dùng lựa LLM/Decision riêng. |
| 14–18 | Lưu liên kết; `set_bindings(ws,uid,llmId,llmModel,decisionId,decisionModel)`; `WorkspaceModelBinding`; hiển thị. | Xét connection trong workspace và role/trạng thái, lưu binding, trả hai lựa chọn. |
| 19–21 | Tạo kỹ năng; `createAgentSkill(ws,body)`; `create_agent_skill(req,ws,body)`. | UI SkillsManager gửi DTO. |
| 22–26 | Lưu kỹ năng; `create_skill(ws,uid,slug,name,desc,tools,body,enabled,source)`; `SkillSpec`; kỹ năng đã lưu; refresh danh sách. | Repository lưu skill có định danh, mô tả, nội dung và cấu hình công cụ. |
| 27–29 | Tạo hồ sơ; `createAgentProfile(ws,body)`; `create_agent_profile(req,ws,body)`. | UI ProfilesManager gửi thông tin profile. |
| 30–34 | Lưu hồ sơ; `create_profile(ws,uid,slug,name,desc,mode,prompt,tools,skills,rules,conn,model)`; `AgentProfileSpec`; hiển thị hồ sơ. | Lưu mode, instructions, allowed_tools, skills, rules override và preferred connection/model theo contract. |
| 35–37 | Lưu rule quyền tool, `updateAgentSettings(ws,body)`, `update_agent_settings(req,ws,body)`. | PermissionsMatrix cập nhật workspace settings. |
| 38–42 | Ghi rule; `upsert_settings(ws,uid,instructions,profile,slug,rules,threshold)`; `WorkspaceAgentSettings`; xác nhận lưu. | Upsert tạo/cập nhật cấu hình, UI nhận bản đã lưu. Khi runtime gọi tool, PermissionEvaluator xét rule. |

Trong hình, `req` là đối tượng Request, `ws` workspace UUID, `uid` principal UUID, `actor` người thao tác, `session` là AsyncSession của database, `ref` là credential reference, `secret` đi vào API trong yêu cầu được bảo vệ và đến service mã hóa; giá trị này không xuất hiện trong report/response. `body` là DTO truyền theo endpoint. Tên `ProvidersPage.saveConnection` đại diện logic UI kết nối (có thể nằm trong dialog/component/hàm). Case thực hiện kết nối bằng API key. Các hình ảnh nguyên bản có nhiều lớp nên khi luyện, phóng to hình và tập chỉ đúng nhóm từ trái qua phải. Đọc các tham số rút gọn trong bảng A.2 trang 67.

**Bài luyện:** Hãy tự nói toàn bộ hình 3.12 thành 5 đoạn: tạo connection, binding, skill, profile, permissions. Sau đó giải thích các nhánh lỗi: thiếu quyền, URL sai, connection không tồn tại/vô hiệu/không hỗ trợ role, tool bị deny. Với câu hỏi "tạo permission ở đâu, thực thi permission ở đâu?", nói phần ghi ở repository còn đánh giá nằm trong `PermissionEvaluator`/ChatOrchestrator ở thời điểm gọi công cụ.

## 8.6. Bản đồ mở code khi thầy hỏi từ UML

| Hình/bước | Đường dẫn từ `src/agentqa/` | Hàm cần mở |
|---|---|---|
| 3.8 bước 1–2/11 | `platform/runs/embedded_worker.py` | `start`, `_loop`, `poll_once` |
| 3.8 bước 5–8 | `platform/api/runs.py`, `platform/runs/service.py` | `submit_run`, `submit`, `_submit_transaction` |
| 3.8 bước 12–17 | `platform/queue/leases.py`, `platform/runs/worker.py` | `claim`, `run_once`, `_load` |
| 3.8 bước 18–21 | `platform/runs/worker_daemon.py`, `platform/supervisor/server.py`, `platform/runs/coordinator.py` | `execute`, `_dispatch`, `execute` |
| 3.8 bước 22–27 | `platform/runs/composition.py`, `agent/planning/runner.py` | `run_agent_bundle`, `run`, `bundle_from_agent` |
| 3.8 bước 28–30 | `verify/gate.py`, `verify/verdict.py`, `verify/completion.py` | `evaluate_gate`, `reduce_verdict`, `evaluate_completion` |
| 3.8 bước 34–38 | `platform/runs/worker.py`, `platform/queue/leases.py` | `_finalize`, `release` |
| 3.8 bước 40–44 | `platform/api/runs.py`, `platform/runs/read_models.py` | `get_run_detail`, `run_detail` |
| 3.12 bước 3–8 | `platform/api/providers.py`, `platform/providers/service.py`, `platform/security/credentials.py` | `create_provider_connection`, `create_connection`, `create_envelope` |
| 3.12 bước 13–16 | `platform/api/providers.py`, `platform/providers/service.py` | `update_workspace_model_bindings`, `set_bindings` |
| 3.12 bước 21–24/29–32 | `platform/api/agent_runtime.py`, `platform/chat/repository.py` | `create_agent_skill`, `create_skill`, `create_agent_profile`, `create_profile` |
| 3.12 bước 37–40 | `platform/api/agent_runtime.py`, `platform/chat/repository.py` | `update_agent_settings`, `upsert_settings` |

Để tránh học nhầm bản cũ, hãy dùng Hình 3.8 có 45 bước và Hình 3.12 có 42 bước trong báo cáo cập nhật UML. Các file kịch bản cũ trong OUTPUT có các phiên bản đơn giản hơn. Khi mở file trên máy, tìm tên hàm thay cho việc phụ thuộc tuyệt đối số dòng.

# 9. RQ1 – phương pháp nghiên cứu, số liệu, tính toán và phản biện

## 9.1. Ba câu hỏi nghiên cứu [A]

| RQ | Câu hỏi và phạm vi | Bộ slot cuối |
|---|---|---:|
| **RQ1 (Phúc)** | Hybrid tiết kiệm ảnh/token/chi phí/thời gian thế nào so với Vision-first khi duy trì mức hoàn thành? Semantic là nhánh bổ trợ. | **180** |
| RQ2 (Nghĩa) | Phát hiện/phục hồi locator đúng thế nào khi giao diện biến đổi có kiểm soát, xử lý phục hồi sai/false pass. | 272 |
| RQ3 (Minh) | Độ ổn định, thời gian/chi phí và kết quả giữa static, agent LLM/cascade và replay strict/healing. | 225 |

Tổng 677 slot thực nghiệm live, không tính test đơn vị/E2E và calibration là slot RQ. Nguồn Chương 4, Bảng 4.1, `docs/research-questions.md`. RQ2 dùng 17 tổ hợp ca–biến thể × 4 lặp × 4 nhánh. RQ3 dùng 9 ca × 5 lặp × 5 nhánh. RQ2 và RQ3 cần nắm mục tiêu, điểm giao Verify/gate, hạn chế; mức học sâu của Phúc là RQ1.

## 9.2. Câu hỏi, giả thuyết và thiết kế thực nghiệm [A]

RQ1 hỏi liệu quan sát lai có giảm tài nguyên khi so với ưu tiên ảnh, trong phạm vi chấp nhận về kết quả nghiệp vụ. Biến độc lập là **chế độ quan sát** (Hybrid, Vision-first, Semantic). Các biến phụ thuộc: oracle_task_success, product_pass_rate, execution_wall_time_seconds, input_tokens, calls, cost_usd, dùng ảnh/escalation. Các biến cần kiểm soát gồm cùng policy LLM, bộ ca, mục tiêu và dữ liệu, quyền/khả năng hành động, môi trường/fixture, cách chấm oracle và strict gate. Dùng cùng model LLM giúp tách hiệu ứng từ cách trình bày observation thay vì hiệu ứng chọn model. Randomization theo block giảm tác động thứ tự; lặp giúp quan sát biến động model. Research lock và reset/cô lập môi trường bảo vệ phép so sánh. Provider cache được ghi nhận, cache local bypass, môi trường và cache provider vẫn có ảnh hưởng.

**Population, sample, case, arm, slot:** population là tập trường hợp ta quan tâm. Mẫu nghiên cứu giới hạn trong 12 ca từ ba benchmark. Arm là nhánh một cấu hình. Slot là tổ hợp đã định danh: ca, biến thể/dữ liệu tương ứng, nhánh và lần lặp. Một slot trả kết quả đã ghi, thành công hoặc chưa thành công. 12 ca × 5 repetitions × 3 arm = 180 slot. Mỗi arm 60 slot; mỗi app 4 ca × 5 lặp = 20 slot/arm. Nhánh lai so ưu tiên ảnh là so sánh chính, đặt biên không kém hơn -5 điểm phần trăm trước khi đo. Hai phép so sánh có Semantic mang tính thăm dò. Chỉ số chính để xét biên là oracle_task_success.

## 9.3. Manifest thực tế [A]

Mở `benchmarks/experiments/rq1-final.yaml`. Một số đoạn nguyên văn:

```yaml
experiment_id: rq1-hybrid-vs-vision-final
version: "2.0"
research_question: rq1
arms:
  - arm_id: agent_llm_hybrid
    mode: agent
    policy: llm
    observation: hybrid
    gate_profile: strict
  - arm_id: agent_llm_vision_first
    mode: agent
    policy: llm
    observation: vision_first
    gate_profile: strict
  - arm_id: agent_llm_semantic
    mode: agent
    policy: llm
    observation: semantic
    gate_profile: strict
randomisation:
  block_seed: 20261213
  order: randomised
samples:
  unit: case_family
  confidence: 0.95
  non_inferiority_margin: 0.05
  repetitions: 5
```

Manifest còn chứa budgets `max_calls=6000`, `max_cost_usd=40.0`; route pin LLM `opencode_go:deepseek-v4.1-flash` và Decision `google_gemini_decision:gemini-decision-1` với `decision_mode: native_systemone`. RQ1 ba arm thực thi theo LLM. `cache.bypass_local: true`, `record_provider_cache: true`; bootstrap seed 20261213, 10.000 replicates và multiple_comparison Holm cho các phép thăm dò. Provider conformance đã ghi nhận capability route trong hồ sơ nghiên cứu. BYOK là khả năng sản phẩm; manifest dùng tuyến pin riêng để so sánh. Seed cho pipeline/ghép cặp và phân tích không bảo đảm model bên ngoài đưa cùng câu trả lời.

| Taskboard – 4 ca | Shopflow – 4 ca | Canvasdesk – 4 ca |
|---|---|---|
| create_item | search_filter | hotspot_select |
| duplicate_label_rejected | stock_rejected | unlabeled_hotspot_visual |
| toggle_item | category_stock_combo | theme_visual |
| relabel_item | multi_item_cart_remove | scroll_reveal |

Danh mục benchmark đầy đủ gồm 24 ca, 16 mutation operators thuộc 4 nhóm. RQ1 chỉ lấy tập 12 ca trên ứng dụng gốc theo bản kê; RQ2 lấy tổ hợp biến thể phù hợp. Các ca được chọn bao phủ dạng biểu mẫu, danh sách, giỏ hàng, trạng thái tải và mục tiêu trực quan. Việc lựa chọn ba ứng dụng do đồ án kiểm soát giúp biết fixture và ground truth; mẫu này chưa đại diện cho mọi website thật.

## 9.4. Luồng thực nghiệm và chấm độc lập [A/B]

`src/agentqa/platform/experiments/manifests.py` định nghĩa/kiểm tra manifest (RQ1 yêu cầu policy LLM và hai mode chính). `compiler.py:build_slots(manifest)` sinh các slot theo cấu hình ca, arm và lặp, thứ tự theo randomisation. `runner.py:ExperimentService.execute()` điều phối slot qua port; `live.py:LiveSlotRunner` chuẩn bị case/environment/model và gọi harness, gắn research lock và cách reset. `platform/evaluation/service.py:EvaluationService` cùng scorer lấy dữ liệu từ oracle độc lập để đánh giá. Kết quả từng slot được lưu trong bundle, `experiments/analysis.py` tổng hợp metric và ghép cặp. `exports.py:recompute()` đọc gói, tính lại và đối chiếu trường/codes/digest.

Một slot như `taskboard_create_item`, repetition=2, arm=hybrid có cùng mục tiêu và điều kiện so với slot repetition=2 bên vision-first. Hai kết quả nhị phân oracle 1/0 tạo thành một cặp. Gộp các lần lặp trong mỗi ca giúp phản ánh chúng cùng thuộc một dạng nhiệm vụ, có thể phụ thuộc nhau. Với 12 nhóm ca, có 60 cặp nhưng 12 cụm. Không gộp ngẫu nhiên các slot khác ca và không dùng 180 như 180 cặp độc lập.

Tại sao oracle độc lập? Ví dụ product đánh giá sai nếu assertion đủ yếu hoặc đếm nhầm entity. Oracle từ benchmark kiểm tra mục tiêu nghiệp vụ/đích thực sự trên môi trường được kiểm soát. Oracle private không đưa đáp án vào prompt. Trong gói RQ1 oracle coverage=100% mỗi arm; dữ liệu không có unscorable, blocked hoặc errors theo bảng tổng hợp slot. `completed=60` nghĩa đã có kết quả đủ ghi theo pipeline, khác `known_true` của oracle. Kết quả không đạt giữ nguyên trong mẫu số. Khi thiếu dữ liệu, hệ thống có semantics known false, known true, unscorable/unknown và coverage; cần nêu rõ mẫu số theo metric.

## 9.5. Bảng số liệu RQ1 phải thuộc [A]

Nguồn bảng: Bảng 4.4 và 4.5, trang 52–54 của báo cáo; bundle `do_an_agentqa/WORK/research_evidence_final/rq1-final/metrics.json` và `slots.jsonl`.

![Hình 4.1 của báo cáo, trang 52. Số lượt đạt và số lượt gọi có ảnh trong RQ1.](hinh/hinh_4_1.png){width=16cm}

| Chỉ số | Hybrid | Vision-first | Semantic |
|---|---:|---:|---:|
| Slot | 60 | 60 | 60 |
| Oracle thành công | 26/60 (43,3%) | 21/60 (35,0%) | 28/60 (46,7%) |
| Sản phẩm đạt | 26/60 | 22/60 | 28/60 |
| False pass | 0 | 1 | 1 |
| Tổng lượt gọi model | 543 | 552 | 606 |
| **Lượt gọi có ảnh** | **43** | **295** | **0** |
| Số slot có ít nhất một lần gọi ảnh | 18/60 | 60/60 | 0/60 |
| Input token tổng | 1.097.703 | 1.119.478 | 1.232.331 |
| Output token tổng | 110.939 | 127.551 | 140.215 |
| Thời gian TB mỗi lượt (s) | 36,06 | 42,43 | 42,36 |
| Trung vị thời gian (s) | 36,23 | 39,08 | 39,81 |
| P95 thời gian (s) | 61,31 | 77,95 | 70,27 |
| Chi phí mô hình tổng (USD/60 slot) | 0,4184 | 0,4426 | 0,4870 |

Khi đọc biểu đồ, một trục/nhóm cột thể hiện số lần gọi có ảnh; nhóm kia thể hiện số lượt oracle/sản phẩm đạt. 43 và 295 là **lượt gọi model có ảnh**, không phải 43 và 295 slot. `image_escalation_rate` là metric riêng dựa trên số observation/trigger trong dữ liệu bundle; nếu nói “tỷ trọng gọi có ảnh trong tổng call” thì dùng 43/543 và 295/552. 18/60 là tỷ lệ slot hybrid từng gọi ảnh ít nhất một lần. Cần ghi đúng mẫu số khi chuyển giữa các cách đọc.

### Các phép tính chính (Hybrid so với Vision-first)

| Đại lượng | Cách tính | Kết quả |
|---|---|---|
| Giảm số lần gọi có ảnh | (295 − 43)/295 × 100% | 85,4%, giảm 252 lần |
| Tỷ trọng call có ảnh | 43/543 và 295/552 | 7,9% và 53,4% |
| Chênh oracle success | 26/60 − 21/60 | +8,3 điểm phần trăm |
| Giảm input tokens | (1.119.478 − 1.097.703)/1.119.478 | ≈1,9% |
| Giảm thời gian trung bình | 42,43 − 36,06 | 6,37 giây, ≈15,0% |
| Giảm chi phí mô hình ghi nhận | 0,4426 − 0,4184 | 0,0242 USD trên 60 slot, ≈5,5% |

**Điểm phần trăm:** 43,3% − 35,0% = 8,3 điểm phần trăm. Nếu tính mức tăng tương đối sẽ dùng mẫu số 35,0%; báo cáo dùng chênh lệch tuyệt đối theo biên không kém hơn. Số lần gọi ảnh giảm mạnh nhưng số call tổng chỉ giảm 9 và input token giảm ít hơn nhiều. Số ảnh là cơ chế quan sát; chi phí còn chịu ảnh hưởng số call, token đầu/ra, cache, bảng giá. Tất cả nhánh quan sát thấy provider cache. Trong bundle `cost_basis` là `pinned_list_price`; giá trị chi phí mô hình ghi nhận theo bảng giá đã chốt, không tuyên bố hóa đơn thực tế hay tổng chi phí vận hành. So sánh time/cost theo mức mô tả và độ bất định phù hợp.

## 9.6. Ghép cặp, bootstrap và kiểm định không kém hơn [A/B]

Học từ số 0: nếu hai phương pháp chạy cùng ca/lần lặp, có cặp A/B. Với mỗi cặp, oracle success=1 nếu hoàn thành, 0 nếu chưa. Chênh cặp `d = Hybrid − Vision-first` nhận 1, 0 hoặc -1. Ghép theo ca thay vì so hai danh sách bất kỳ giúp đối chiếu trên nhiệm vụ tương ứng. Vì năm lần lặp của một ca dùng cùng loại tác vụ và điều kiện liên quan, chúng tạo thành một cụm ca; cluster bootstrap lấy mẫu theo cụm thay cho giả định mọi repetition độc lập.

Bảng cặp từ trang 53 (60 cặp):

| Oracle kết quả cặp | Số cặp | Đóng góp d |
|---|---:|---:|
| Cả hai đạt | 17 | 0 |
| Cả hai chưa đạt | 30 | 0 |
| Chỉ Hybrid đạt | 9 | +9 |
| Chỉ Vision-first đạt | 4 | −4 |
| Tổng | 60 | +5 |

Chênh trung bình ở mẫu là 5/60 = 0,0833. `experiments/analysis.py` xây keys ghép `(case, variant, data_row, repetition)` của hai arm và strata theo cụm `case|variant`. `platform/statistics/paired.py:paired_bootstrap()` tạo list cluster means bằng trung bình d trong một cụm, tính trung bình các cụm, tạo mẫu bootstrap 10.000 lần bằng NumPy lấy lại các cụm có hoàn lại từ 12 cụm, tính mean cho từng lượt, lấy quantile 2,5% và 97,5% (KTC 95%). Có thêm p-value từ sign-flip trên cluster means; với k<=12, code duyệt `2^k` cách đổi dấu. Đây là code dùng phương pháp thống kê có nguồn gốc bên ngoài; mày cần hiểu cách áp dụng, mẫu và diễn giải, cú pháp NumPy chi tiết ở mức C.

Trích từ `paired.py` (phần tính toán chính):

```python
cluster_means = np.asarray([_mean_delta(strata[name]) for name in names], dtype=float)
observed = float(np.mean(cluster_means))
indices = rng.integers(0, len(names), size=(replicates, len(names)))
draws = np.mean(cluster_means[indices], axis=1)
lower = float(np.quantile(draws, (1.0 - confidence) / 2.0))
upper = float(np.quantile(draws, 1.0 - (1.0 - confidence) / 2.0))
```

Một khoảng tin cậy 95% biểu diễn độ bất định do cách lấy mẫu theo quy trình thống kê (lặp quy trình thí nghiệm/phân tích, kỳ vọng khoảng bao phủ tham số thật theo mức nominal). Không diễn giải 95% là phần trăm số ca sẽ đạt hoặc xác suất mẫu hiện tại đúng. Với 12 cụm, khoảng vẫn khá rộng.

### Không kém hơn (non-inferiority) [A]

Đồ án chốt trước biên Δ=0,05. Cần biết mức oracle của Hybrid có suy giảm quá 5 điểm phần trăm so với Vision-first hay không. Hướng nghiên cứu chấp nhận phương pháp mới nếu cận dưới của hiệu Hybrid − Vision-first không thấp hơn -0,05. So sánh chính trong `experiments/analysis.py`:

```python
comparison["non_inferior"] = None if result.lower is None else result.lower >= -margin
```

Kết quả [−0,03333, +0,20], tức **[−3,3; +20,0] điểm phần trăm**, 60 cặp, 12 cụm, p-value hai phía 0,3125. Vì −3,3 > −5, biên không kém hơn theo protocol được đáp ứng trong mẫu. Khoảng chứa 0, do đó bằng chứng không đủ để khẳng định Hybrid vượt trội về oracle completion. Số 26/60 vs 21/60 cho thấy hiệu dương quan sát được; không được đọc riêng điểm ước lượng để tuyên bố superiority.

```text
       Biên -5       Cận dưới -3,3    0       Ước lượng +8,3       Cận trên +20,0
----------|---------------[-----------|-------------*-------------------]------>
                         Khoảng tin cậy 95%
```

Sơ đồ trên minh họa logic so sánh biên; khoảng cách ký tự chỉ để dễ nhìn, số liệu là giá trị thực trong bundle. Biên 5 điểm phần trăm là quyết định thiết kế trước phép đo để đánh giá việc trao đổi tài nguyên với mức hoàn thành; phụ thuộc yêu cầu của bộ ca/mục đích sử dụng. Không phải một chuẩn universal. Nếu hội đồng hỏi nguồn ngưỡng, nêu nó được pin trong manifest và kết luận phụ thuộc biên. Với yêu cầu nghiệp vụ rủi ro cao hơn có thể cần biên chặt hơn và mẫu lớn hơn.

Holm là phương pháp điều chỉnh nhiều phép so sánh để hạn chế lỗi loại I trong nhóm phép thăm dò. So sánh Hybrid–Semantic có ước lượng -3,3 điểm phần trăm, KTC [-15; +8,3], Holm p≈0,7969; Vision-first–Semantic -11,7 điểm, KTC [-26,7; +5], Holm p≈0,5313 (bundle). Cả hai mang tính thăm dò, không là kiểm định chính của biên. Với time, dữ liệu ghép cặp Hybrid − Vision-first ước lượng -6,37 giây KTC bootstrap [-12,24; -0,02], p-value sign-flip 0,0767, báo cáo thận trọng vì khác phương pháp và kết quả sát biên. Chi phí không đủ support cho KTC ghép cặp theo gói; trình bày tổng mô tả 0,4184/0,4426 USD.

## 9.7. Kết quả theo ứng dụng và phản biện trung thực [A]

| Oracle thành công trên 20 slot/app/arm | Hybrid | Vision-first | Semantic |
|---|---:|---:|---:|
| Taskboard | 9/20 | 7/20 | 10/20 |
| Shopflow | 0/20 | 0/20 | 2/20 |
| Canvasdesk | 17/20 | 14/20 | 16/20 |

Một câu hội đồng rất có thể hỏi: Semantic có 28/60 cao hơn Hybrid 26/60, vậy Hybrid có đáng dùng? Trả lời rằng bộ ca chứa nhiều biểu mẫu đủ nghĩa, nên semantic là đối chứng có giá trị; tổng số cao nhất thuộc Semantic trong mẫu. Hybrid giảm ảnh và đạt biên không kém hơn so với Vision-first (so sánh chính). Với ca hotspot không nhãn trên Canvasdesk, Vision-first đạt 5/5, Hybrid 4/5, Semantic 2/5; ảnh có ích trong tình huống phụ thuộc vị trí/trực quan. Đồng thời Hybrid cần ít ảnh và có chi phí ghi nhận thấp nhất trong ba nhánh mẫu. Lợi ích phụ thuộc cấu trúc ca, không tuyên bố Hybrid tốt nhất mọi website.

Một câu hỏi khó khác: Shopflow 0/20 Hybrid và Vision-first, vậy tác tử có hiệu quả không? Trả lời số liệu thể hiện giới hạn thực tế trên các nhiệm vụ đa bước/điều kiện của Shopflow; thay đổi observation chưa đủ để giải quyết. Phải xem trace từng ca để kết luận nguyên nhân cụ thể (decision, chờ trạng thái, tham số, verifier...), tránh suy ra nguyên nhân từ tổng số. RQ1 đánh giá hiệu ứng cách quan sát trên cùng policy, kết luận có phạm vi và thất bại vẫn giữ trong mẫu. Cải tiến tiếp theo mở rộng ca, phân tích lỗi theo bước, kiểm soát timing/cache, nâng chất lượng planning/observation có kiểm chứng. Việc giữ 0/20 trong bảng thể hiện phương pháp đánh giá minh bạch.

## 9.8. Tái lập, hiệu chuẩn và giới hạn [A/B]

Gói RQ1 hiện có manifest, slots JSONL, metrics, metric-definitions, analysis-settings, integrity hash và run-summary trong `do_an_agentqa/WORK/research_evidence_final/rq1-final/`. `run-summary.json` ghi 180 expected/recorded và recompute matches. Tính lại dưới cùng dữ liệu và phương pháp cho bảng/metric có thể kiểm chứng. Chạy offline không gọi AI thật; tại lượt chuẩn bị tài liệu này, đã chạy lệnh sau từ root và nhận `Recompute khớp bundle`, exit 0:

```text
uv run --locked agentqa experiment recompute --bundle do_an_agentqa/WORK/research_evidence_final/rq1-final
```

`recompute()` kiểm tra digest và trường metric/comparison chính theo code, là tái lập phép tính từ slot đã thu, không phải chứng minh tất cả model response sẽ tái diễn giống hệt khi gọi API lại. Chạy lại live cần key, conformance, manifests pin, ngân sách và môi trường. Khi demo bảo vệ, có thể chỉ bản kê/dữ liệu và phép recompute offline để không phụ thuộc API provider.

Calibration phục hồi báo cáo mục 4.2 có ba hồ sơ heuristic/LLM/cascade, 6 họ tình huống, 3 đúng, 3 từ chối, 0 sai từng hồ sơ; cận trên một phía khoảng 0,393. Với zero error trong cỡ mẫu hữu hạn, rủi ro thật có thể vẫn đáng kể. Profile còn provisional, release receipt `full_release=false` do thiếu xác lập production calibration. Đây là giới hạn của bảo đảm an toàn khi đưa ra vận hành rộng, cùng các giới hạn representativeness 3 apps, số cụm 12/17/9, biến động provider/cache/price và công chuẩn bị ca/điều tra lỗi chưa đo đầy đủ. RQ2/RQ3 còn có khác biệt gate/cấu hình ở một số nhánh nên cần xét đúng mục tiêu đối chứng.

**Câu chốt RQ1 nên tập nói:** “Trong 180 slot, với cùng bộ ca và policy LLM, quan sát lai giảm từ 295 xuống 43 lần gọi có ảnh, đạt 26/60 lượt oracle so với 21/60 của ưu tiên ảnh. Hiệu +8,3 điểm phần trăm có khoảng tin cậy 95% [-3,3; +20,0], vượt biên không kém hơn -5 đã chốt. Vì khoảng còn chứa 0, em giới hạn kết luận ở không kém hơn trong mẫu và mức giảm sử dụng ảnh. Chi phí và thời gian là số liệu ghi nhận trên bộ ca và tuyến mô hình này.”

# 10. Lời trình bày và kịch bản demo cá nhân

## 10.1. Mở đầu phần mình

“Em là Hoàng Bảo Phúc. Phần em phụ trách gồm UC-04 về cấu hình nhà cung cấp, mô hình và tác tử; UC-02 về chạy ca và đọc kết luận; và RQ1 đánh giá hiệu quả các chế độ quan sát. Em sẽ minh họa từ cấu hình đến việc gửi ca tạo công việc cho engine, sau đó trình bày kết quả thực nghiệm.”

## 10.2. Lời thoại theo sáu slide của Phúc [A]

Số slide dùng theo số in trên slide 06/22–11/22 (trang PDF 7–12, bìa là trang PDF 1). Đây là lời thoại tập luyện có thể rút gọn tùy thời lượng hội đồng cho phép. Hãy tập nhìn vào từng nội dung slide và nói ý chính bằng lời của mình.

### Slide 06 – Cấu hình mô hình và chính sách (UC-04)

“AgentQA tách hai vai trò mô hình. Mô hình sinh xử lý mục tiêu và sinh đề xuất. Mô hình quyết định nhận câu hỏi có kiểu trên tập phương án xác định. Việc chọn nhà cung cấp, kết nối và model cho từng vai trò được quản lý theo workspace, hỗ trợ BYOK. Khóa truy cập được lưu dạng mã hóa envelope; giao diện chỉ đọc thông tin kết nối đã lọc. Ngoài việc chọn mô hình, kỹ sư còn thiết lập hồ sơ tác tử, kỹ năng và quyền của công cụ. Plan chặn ghi và chạy tại backend, còn Build vẫn xét allow, ask, deny.”

Nếu bị hỏi tiếp: nói catalog/driver/connection/binding, PermissionEvaluator và thứ tự Plan → scope.

### Slide 07 – Từ yêu cầu chạy đến kết luận (UC-02)

“Người dùng chọn revision và môi trường, RunService kiểm tra dữ liệu và tạo snapshot cùng job trong PostgreSQL. API cấp mã lượt qua HTTP 202. RunWorker nhận job qua JobQueue và lease, nạp ExecutionSpec rồi gửi RunCoordinator. Engine thực hiện ca bằng Agent hoặc Replay theo chính sách. Verify kiểm tra assertion, bằng chứng hoàn thành, verdict và gate. Sau khi ghi kết quả và giải phóng lease, người dùng có thể đọc chi tiết theo mã lượt.”

Nếu bị hỏi: giải thích snapshot, idempotency, xử lý khi claim None và tại sao dùng Verify độc lập. Hình 3.8 thể hiện worker nền, remote supervisor và đường đọc chi tiết.

### Slide 08 – Quan sát lai và quyết định theo cascade

“Quan sát lai ưu tiên dữ liệu ngữ nghĩa. Khi đích phụ thuộc trực quan, ứng viên mơ hồ hoặc cần thêm ngữ cảnh, hệ thống xem xét bổ sung ảnh có đánh dấu phần tử. Trên dữ liệu quan sát, policy LLM sinh đề xuất; policy cascade có thể dùng mô hình quyết định với cặp hành động–đối tượng, sau đó xét ngưỡng và chuyển sang LLM khi cần. Hệ thống kiểm tra đề xuất trước thao tác và Verify độc lập sau đó. Trong RQ1 em giữ policy LLM ở cả ba nhánh để riêng cách quan sát là biến so sánh.”

Nếu bị hỏi: chỉ điều kiện trigger trong `HybridPolicy`, ma trận policy/modalities, confidence/p_max/margin của cascade.

### Slide 09 – Thiết kế RQ1

“RQ1 dùng 12 ca thuộc Taskboard, Shopflow và Canvasdesk, lặp năm lần trên từng nhánh quan sát lai, ưu tiên ảnh và ngữ nghĩa. Tổng cộng 180 slot, 60 mỗi nhánh. Cùng LLM, ca, điều kiện thực nghiệm và oracle độc lập. Các lượt được ghép theo ca và lần lặp, giữ cụm ca khi phân tích; biên không kém hơn của so sánh chính được chốt trước là 5 điểm phần trăm.”

Nếu bị hỏi: mẫu số, lý do cùng policy, 12 cụm, cách reset và seed/cache.

### Slide 10 – RQ1 ít lượt gọi có ảnh

“Hybrid gửi 43 lần gọi có ảnh so với 295 của Vision-first, giảm khoảng 85,4%. Oracle hoàn thành lần lượt 26/60 và 21/60. Chênh lệch +8,3 điểm phần trăm với KTC 95% từ −3,3 đến +20,0, cận dưới vượt biên −5. Theo thiết kế nghiên cứu, quan sát lai đạt tiêu chí không kém hơn trong mẫu. Khoảng chứa 0 nên chưa đủ bằng chứng kết luận vượt trội. Số liệu thời gian và chi phí có mức giảm ghi nhận khoảng 15% và 5,5%, và cần xét tác động cache cũng như bộ ca.”

Nếu bị hỏi Semantic: 28/60 là kết quả cao nhất theo oracle trong mẫu, nhưng viễn cảnh không nhãn trực quan cho thấy ảnh hữu ích; Hybrid nhằm sử dụng ảnh có điều kiện. Không bỏ qua kết quả 0/20 ở Shopflow.

### Slide 11 – Demo gửi ca cho worker

“Từ ca tạo công việc đã có điều kiện kiểm tra xuất hiện đúng một lần, em chọn bản sửa đổi đã chốt và môi trường, gửi lệnh chạy. Tại thời điểm này mã lượt xuất hiện, chứng tỏ yêu cầu đã được ghi nhận vào luồng điều phối. Worker nhận job độc lập với request HTTP. Em mở màn hình theo dõi bằng mã lượt và bàn giao cho phần quan sát vật chứng, nơi hệ thống ghi nhận assertion và kết luận.”

Chốt bàn giao Đậu Ngọc Nghĩa ở slide 12. Nếu kết quả đã hoàn thành nhanh khi mở màn hình: đọc trạng thái thực tế (running hoặc terminal) và mã lượt, vẫn giải thích HTTP tiếp nhận và worker chạy nền. Không mô tả màn hình “queued” khi nó đã đổi trạng thái.

## 10.3. Demo thực hành trước ngày bảo vệ [B]

1. Chuẩn bị workspace/ứng dụng demo Taskboard theo hướng dẫn local, môi trường thử, case có revision hợp lệ. Kiểm tra provider đã sẵn sàng hoặc chọn chế độ demo fixture/fake theo đúng cấu hình và ghi rõ khi trình bày minh chứng fake.
2. Mở Providers và đọc vai trò LLM/Decision. Nếu cần minh họa BYOK, dùng kết nối sẵn có hoặc dữ liệu demo an toàn, tránh hiển thị secret. Cho thấy binding, profile và rules.
3. Tại case editor, chỉ mục tiêu, action, assertion và revision. Chọn môi trường rồi gửi chạy. Nêu run_id và status. Qua RunDetail/LiveRun để xem output, không click tiếp quản trên research run.
4. Khi kết thúc, chỉ expected/observed, assertion status, verdict/gate và lý do. Nếu assertion không đạt, giải thích đúng dữ liệu hiển thị, không sửa expected để cho đẹp.
5. Nếu hội đồng muốn đối chiếu thực nghiệm, mở manifest/bundle và chạy lệnh offline recompute hoặc cho xem receipt, giữ cách phân biệt số test UI/fake với slot live.

Phương án xử lý khi môi trường demo lỗi: đọc lỗi và mức (provider, browser, fixture, assertion), kiểm tra trạng thái run đã tạo, tránh bấm gửi liên tục. Có thể sử dụng ảnh minh chứng thực tế trong báo cáo và bundle đã lưu để trình bày kiến trúc/kết quả trong lúc giải thích nguyên nhân. Đây là minh chứng đã thu ở phiên khác, cần nói rõ thời điểm/loại chạy nếu hội đồng hỏi. Khi ứng dụng chạy thật, lưu ý chi phí AI và không mở khóa nghiên cứu để sửa kết quả.

# 11. Ngân hàng câu hỏi phản biện và cách trả lời

Mỗi câu dưới đây có câu trả lời tập nói ngắn (khoảng 15–40 giây) và bám nguồn trong chương trước. Khi thầy đào sâu, mở file/hình hoặc dẫn ví dụ cụ thể. Hãy luyện theo thứ tự câu A trước, sau đó nhóm B và một vài câu C liên quan.

## 11.1. Tổng quan, kiến thức nền, kiến trúc

**Q01 [A] – AgentQA là gì?**

Đáp: AgentQA là nền tảng kiểm thử web tự động sử dụng AI agent để hỗ trợ chuyển yêu cầu thành ca, quan sát và thực thi trên trình duyệt, phát lại và phục hồi định vị theo chính sách, đồng thời lưu kết luận có bằng chứng. Phần em phụ trách là thực thi UC-02, cấu hình UC-04 và đánh giá quan sát lai RQ1.

**Q02 [A] – Tại sao cần kiểm thử hồi quy?**

Đáp: Sau khi thay đổi ứng dụng, chức năng cũ có thể hỏng hoặc giao diện thay đổi khiến script không tìm được phần tử. Hồi quy chạy lại cùng yêu cầu và dữ liệu để phát hiện hồi quy nghiệp vụ, đồng thời hỗ trợ phân biệt lỗi locator và lỗi thực sự của sản phẩm.

**Q03 [A] – AgentQA khác một script Playwright bình thường ở điểm nào?**

Đáp: Script chạy các bước đã lập trình. AgentQA có case DSL, quan sát, policy đề xuất hành động từng bước và engine chung, hỗ trợ replay/healing. Verify giữ điều kiện kiểm chứng độc lập và platform lưu snapshot, receipt, trace, số liệu so sánh. Playwright là công cụ thực hiện trình duyệt dùng trong hệ thống.

**Q04 [A] – Nhóm có tự huấn luyện AI không?**

Đáp: Nhóm tích hợp mô hình qua API với các vai trò sinh và quyết định. Đóng góp của đồ án nằm ở thiết kế nền tảng, hợp đồng dữ liệu, cơ chế quan sát/điều phối/kiểm chứng và thực nghiệm; quá trình đo thay đổi cấu hình quan sát/policy trên bộ ca cố định, không phát triển bộ trọng số LLM mới.

**Q05 [A] – LLM, policy và agent liên quan thế nào?**

Đáp: LLM là mô hình nhận input sinh output. Policy xây input, chọn cách gọi mô hình, parse/kiểm tra đề xuất. AgentRunner tổ chức vòng quan sát–policy–dispatch–checkpoint. Một action chỉ được thực hiện qua các guard và engine, còn Verify tạo kết luận từ bằng chứng.

**Q06 [A] – Vì sao chia 5 lớp?**

Đáp: Contracts thống nhất kiểu/port; Models chịu giao thức provider; Agent thực thi; Verify độc lập kiểm chứng; Platform điều phối API, DB, worker và nghiên cứu. Cách ghép qua Ports giảm phụ thuộc và cho phép thay model hoặc test fake. `lint-imports` giữ ranh giới mức mã nguồn.

**Q07 [A] – Verify phụ thuộc Agent hoặc model không?**

Đáp: Verify phụ thuộc Contracts, nhận dữ kiện và proof theo hợp đồng do Platform phối hợp thu từ browser/Agent. Verify không gọi policy để chấm chính lời đề xuất; các evaluator tính dựa trên assertion. Đây là quyết định ADR 0002 và luật biên import trong kiến trúc.

**Q08 [A] – Vì sao modular monolith cùng worker riêng?**

Đáp: Module trách nhiệm rõ giúp bảo trì, còn PostgreSQL giữ trạng thái ca/lượt/job/event bằng transaction bền vững. Browser/model là I/O dài nên worker/supervisor xử lý ngoài request, có thể mở rộng và cô lập lỗi. Tách mỗi module thành dịch vụ độc lập khi chưa cần sẽ làm giao dịch và phối hợp dữ liệu phức tạp hơn.

**Q09 [B] – Frontend quyết định Pass/Fail thế nào?**

Đáp: Web React gọi API và trình bày dữ liệu kết quả đã lưu như assertion, verdict và gate. Các quy tắc chấm nằm trong Verify được gọi bởi coordinator. Web và CLI dùng chung API/engine nên kết quả có thể truy vết về cùng dữ liệu.

**Q10 [B] – Tại sao PostgreSQL, transaction và foreign key?**

Đáp: PostgreSQL lưu revision, run, job/event, hỗ trợ transaction, row locking, RLS và JSONB. Transaction giúp tạo lượt và công việc nhất quán. Foreign key gắn run/execution/attempt quan hệ được định nghĩa, hỗ trợ truy vết và integrity.

**Q11 [B] – Workspace và RLS là gì?**

Đáp: Workspace là phạm vi tài nguyên, cấu hình, người dùng và quyền. RBAC kiểm tra người dùng được thực hiện hành động nào; RLS giới hạn hàng dữ liệu trong DB theo scope. Credential/artifact và endpoint cần kiểm quyền đúng workspace, tránh người dùng thấy dữ liệu khác.

**Q12 [B] – SSE và WebSocket khác nhau thế nào?**

Đáp: SSE là luồng event từ server đến client, hợp với run_seq và tiếp tục sau reconnect. WebSocket là kênh hai chiều, dùng cho khung hình/metadata và điều khiển browser theo quyền. API REST xử lý thao tác gửi/đọc dữ liệu nghiệp vụ.

## 11.2. UC-02 – API, điều phối, dữ liệu và UML

**Q13 [A] – Em giải thích một lượt chạy từ lúc bấm nút.**

Đáp: UI gọi RunApi; RunService tạo snapshot, job và trả HTTP 202. Worker claim job/lease, load ExecutionSpec, gửi qua coordinator/supervisor. Coordinator thực thi Agent/Replay, Verify tạo kết luận, worker finalize và release. RunReadModel đọc kết quả theo run_id. Xem Hình 3.8.

**Q14 [A] – Tại sao API trả 202 thay vì kết quả cuối?**

Đáp: Chạy browser và model có thể kéo dài. 202 biểu thị tiếp nhận, mã lượt để tra cứu. Worker độc lập xử lý durable job, UI theo dõi qua state/event/result. Đọc `/result` khi chưa terminal trả 409; trạng thái tiếp nhận khác verdict.

**Q15 [A] – RunSnapshot chứa gì và tác dụng gì khi sửa ca?**

Đáp: Snapshot lưu các revision đã phân giải và digest, môi trường/fixture, policy, observation, budget, gate/cache config. Worker đọc bản đầu vào đã chốt thay cho draft đang sửa. Đối với provenance model thực nghiệm dùng manifest và model call receipt tương ứng.

**Q16 [A] – Hai request giống nhau do mất mạng, điều gì xảy ra?**

Đáp: Với cùng key idempotency và cùng request digest trong phạm vi workspace/principal/operation, service đọc response đã lưu và trả cùng run_id. Cùng key nhưng khác nội dung sẽ xung đột. Nhánh `_ConcurrentReplay` xử lý yêu cầu gửi đồng thời.

**Q17 [A] – Job khác run như thế nào?**

Đáp: Run là lượt người dùng theo dõi, có thể gồm nhiều execution. Job là đơn vị công việc trong queue cho worker. Attempt là lần thực thi của execution. Lease_id là quyền giữ job có hạn để điều phối. Các định danh liên kết nhau nhưng phục vụ vai trò riêng.

**Q18 [A] – Hai worker nhận cùng một job thì sao?**

Đáp: `JobQueue.claim` chọn job đang queued, khóa run/execution/job bằng row lock `SKIP LOCKED`, kiểm tài nguyên rồi đổi state và tạo lease trong transaction. Worker khác bỏ qua row đã khóa hoặc không đủ state; có thể nhận job khác hoặc trả None.

**Q19 [A] – Claim trả None thì vì sao không báo test fail?**

Đáp: None có thể vì không có việc chờ, việc bị worker khác giữ hoặc chưa đủ tài nguyên. Đây là thông tin điều phối. `RunWorker.run_once()` trả None và vòng nền thăm dò sau. Verdict chỉ tồn tại khi có thực thi và bằng chứng được đánh giá phù hợp.

**Q20 [A] – Lease và fence epoch dùng để làm gì?**

Đáp: Lease cấp quyền giữ việc có thời hạn. Epoch là thế hệ ownership, giúp chặn chủ cũ gửi lệnh sau khi mất quyền. Heartbeat và recovery xử lý mất worker. Lệnh trình duyệt đã phát có thể có tác động, phải dùng command receipts/probe để xử lý unknown.

**Q21 [A] – Tại sao ghi snapshot/job trong transaction?**

Đáp: Cần dữ liệu bền vững và nhất quán để worker load đúng. Nếu lưu nửa chừng, có thể run thiếu job hoặc công việc thiếu đầu vào. Transaction giúp commit các thao tác nội bộ cùng nhau hoặc rollback khi lỗi. Tác động website ngoài DB có ranh giới khác.

**Q22 [A] – `_load(execution_id)` làm gì?**

Đáp: Đọc execution, snapshot, case revision hoặc draft trong snapshot, môi trường/fixture, attempt và parameters. Xây `ExecutionSpec` chứa input cho coordinator. Nếu thiếu môi trường hoặc nội dung cần thiết, báo `ExecutionLoadError`, worker ghi lỗi/quarantine.

**Q23 [A] – `RunCoordinator.execute()` làm gì?**

Đáp: Kiểm cấu hình, chuẩn bị môi trường và browser/model/hooks, chọn AgentRunner hoặc ReplayRunner, lấy RunBundle, lập completion proof, giảm verdict và xét gate, probe/cleanup và trả ExecutionOutcome. Worker dùng outcome để lưu kết quả.

**Q24 [A] – Vì sao RunWorker liên kết RunCoordinator/RemoteCoordinator trong UML?**

Đáp: Worker có thuộc tính coordinator được truyền từ constructor, sử dụng nó qua `execute(spec)`. Trong topology hiện hành worker có thể giữ RemoteCoordinator gọi supervisor. Một worker instance giữ một dependency theo cấu hình, nên có association/bội số 1 ở đầu đích trên hình.

**Q25 [A] – Hình 3.8 khởi động worker khi nào?**

Đáp: Bước 1–2 Lifespan gọi `start()` để mở `_loop` nền trong chế độ local. Request gửi chạy ghi job, còn bước 11–38 là vòng nền nhận việc và thực thi. Worker chạy độc lập thời điểm UI nhận response. Triển khai tiến trình riêng dùng WorkerDaemon.

**Q26 [A] – Tại sao bước 22 của Hình 3.8 có `opt`?**

Đáp: Nhóm `run_agent_bundle` áp dụng khi chọn policy agent. Nếu chọn policy replay thì coordinator gọi ReplayRunner. Cả hai chuẩn hóa đầu ra RunBundle để Verify xử lý chung, hình trình bày nhánh tác tử của UC-02.

**Q27 [A] – Bước 29 evaluate_gate nhận các tham số nào?**

Đáp: Profile là hồ sơ gate (strict/allow_healing), verdict là kết luận đã reduce từ assertion/completion, context chứa revision readiness, completed, evidence, healed/guards, degraded, provisional. Trả GateDecision có result, accepted và reasons.

**Q28 [A] – API đọc kết quả trong biểu đồ cuối làm gì?**

Đáp: RunDetailPage dùng run_id gọi `get_run_detail(req,ws,run_id)`; API xác thực và gọi `RunReadModel.run_detail(ws,uid,run_id)` rồi trả dữ liệu đã lưu. UI hiển thị assertion, verdict, gate và tham chiếu artifact, không tự tái thực thi ca.

**Q29 [B] – Browser context có đảm bảo dữ liệu thử độc lập?**

Đáp: Context cô lập cookie/session/local storage trong browser. Dữ liệu server có thể vẫn chung. AgentQA dùng fixture, namespace/reset và cách chọn môi trường để giảm nhiễu và giữ trạng thái chuẩn. Kết quả cần ghi điều kiện môi trường theo snapshot/manifest.

**Q30 [B] – Click bị timeout, có thử lại ngay không?**

Đáp: Với thao tác có side effect, timeout có thể xảy ra sau khi website đã ghi dữ liệu. Hệ thống phân biệt prepared/admitted/dispatched/settled/unknown theo receipt và ownership. Cần probe hậu điều kiện hoặc sử dụng fixture reset/recovery hợp lệ trước khi lặp để tránh tạo trùng. DB nội bộ không thể hoàn tác request đã tới website.

**Q31 [B] – Người dùng hủy ca khi nó đang chạy thì sao?**

Đáp: Control/cancel có hiệu lực ở backend, chặn lệnh mới theo barrier và lưu trạng thái. Lệnh đang chạy có thể đã gửi tới website, nên ghi receipt/outcome và xử lý độ bất định. Thông báo hủy không hàm ý side effect trước đó được đảo ngược.

**Q32 [B] – Chat có tự chạy browser và tự kết luận không?**

Đáp: Chat giải quyết yêu cầu và gọi tool như `start_case_run` hoặc `start_adhoc_qa_run`. Tool chuyển qua RunService và đường engine/Verify, trả run_card. Kết luận nghiệp vụ dùng verdict đã được kiểm chứng. Quyền tool và quyền workspace được kiểm trước các thao tác.

## 11.3. AgentRunner, Hybrid và LLM/Cascade

**Q33 [A] – AgentRunner thực hiện vòng lặp như thế nào?**

Đáp: Build plan, quan sát qua hooks, policy trả đề xuất, kiểm candidate/operation/value, dựng ActionNode, dispatch với scene version, ghi receipt/history và đánh giá checkpoint. Nếu thiếu ngữ cảnh thì quan sát lại; gặp lỗi lặp hoặc hết budget thì dừng. Coordinator tiếp tục Verify kết luận.

**Q34 [A] – Semantic Observation là toàn bộ DOM à?**

Đáp: Hệ thống đọc scene, chuẩn hóa thành tập candidate ngữ nghĩa có role, name, state, visibility, scope, rồi lọc theo budget/redaction. Payload chứa biểu diễn chọn lọc phù hợp cho model. Cần giữ thông tin grounding và audit để kiểm tra hành động.

**Q35 [A] – Tại sao cần ảnh khi đã có DOM?**

Đáp: DOM/role/name rất hữu ích với phần tử có nhãn, nhưng canvas, hotspot không nhãn hoặc trạng thái trực quan cần thông tin pixel/bố cục. Hybrid bổ sung ảnh khi có trigger để giữ lợi ích thị giác trong khi giảm số lần yêu cầu ảnh ở ca ngữ nghĩa đủ.

**Q36 [A] – Nêu nguyên văn logic trigger Hybrid.**

Đáp: `structured_need_context`, target có visual_ref, target khớp visual candidate hoặc visual item không tên khi chưa có target, và ứng viên mơ hồ trong scope. Nếu không trigger dùng semantic; nếu có, xét khả năng ảnh của tuyến model rồi xây payload kèm ảnh theo quyết định. Xem `HybridPolicy._triggers` và `decide`.

**Q37 [A] – Hai nút cùng tên có luôn bật ảnh không?**

Đáp: `_ambiguous()` lọc theo target role/name, bỏ sentinel rồi xét trùng bộ role, tên chuẩn hóa và entity_key trong scope. Khi hai nút cùng tên nhưng thuộc hai thực thể phân biệt được, entity key có thể làm rõ; trigger phụ thuộc độ mơ hồ thực tế.

**Q38 [A] – Vision-first có dùng DOM không?**

Đáp: Pipeline có thể giữ raw scene/candidate metadata nội bộ để dựng markers và thực thi grounded. Payload gửi model ở vision-first dùng biểu diễn vision/marker và ảnh, kiểm rò semantic payload theo test modality. Cần phân biệt dữ liệu nội bộ với thông tin đưa vào prompt đối chứng.

**Q39 [A] – Set-of-Mark là gì?**

Đáp: Gắn mã marker lên các vùng nhìn thấy trên ảnh, map mã sang ứng viên thực thi. Mô hình trả mã thay cho tọa độ tự do. `VisionObservationBuilder` tạo marks/mapping, `AgentObservation.candidate` giải mã. Guard/scene giúp xác nhận đối tượng trước thao tác. SoM là phương pháp được tham khảo từ nghiên cứu đã công bố.

**Q40 [A] – Vì sao cần scene_version và layout digest?**

Đáp: Trang có thể đổi bố cục sau khi quan sát. Mark/candidate ID gắn với scene trước nên có thể lỗi thời. Hệ thống truyền scene_version khi dispatch; dữ liệu vision có layout digest và khả năng revalidate, hỗ trợ phát hiện thay đổi và tránh thao tác nhầm.

**Q41 [A] – Nếu LLM trả JSON sai hoặc candidate không tồn tại?**

Đáp: LLMPolicy parse structured JSON hoặc text; khi sai parse có thể repair một lần theo budget mặc định. Candidate unknown/not actionable bị guard từ chối. Nếu retryable thì quan sát lại, và stuck/budget giới hạn số lần. Không đưa đề xuất sai thẳng đến browser.

**Q42 [A] – Jev cascade hoạt động thế nào và vì sao ghép operation với target?**

Đáp: Enumerate các cặp operation–candidate hợp lệ theo role/visibility, thêm none, gửi Choice và Noul, kiểm answer, confidence, p_max và margin. Nếu đủ, trả proposal; không đủ thì fallback theo profile hoặc từ chối, có ghi degradation. Ghép cặp tránh chọn thao tác và đối tượng không tương thích.

**Q43 [A] – Choice, Noul, Score khác nhau như thế nào?**

Đáp: Choice chọn trong tập criteria cùng phân phối xác suất. Noul là tín hiệu có/không trong 0..1. Score chấm theo mức/legend cùng confidence. Policy chọn bước dùng Choice next_action và Noul progress; Score hữu ích cho những bài toán đánh giá mức phù hợp. Output vẫn qua guard.

**Q44 [A] – Tại sao có cả confidence và margin?**

Đáp: Confidence là tín hiệu về quyết định; p_max xét xác suất lớn nhất, margin là cách biệt top-1 với top-2. Nếu hai phương án gần nhau thì dấu hiệu phân biệt thấp dù confidence có thể cao. Profile mặc định cascade kiểm confidence≥0,6, p_max≥0,5, margin≥0,2. Các ngưỡng chưa được coi là xác suất hiệu chuẩn chung cho mọi ca.

**Q45 [A] – LLM fallback có giúp bảo đảm đúng hơn không?**

Đáp: Fallback mở thêm khả năng suy xét khi decision model thiếu thông tin hoặc lỗi. Nó vẫn có thể trả đề xuất sai, nên runner/identity guard và Verify giữ vai trò kiểm tra. Cascade ghi escalated/degraded, gate có thể từ chối lượt dù nghiệp vụ hoàn thành.

**Q46 [A] – Vì sao RQ1 dùng cùng LLM cho cả ba nhánh, không đổi policy?**

Đáp: Biến nghiên cứu là modality. Nếu đồng thời đổi LLM/Cascade, chênh kết quả khó quy cho cách quan sát. Manifest khóa ba arm mode agent, policy llm và strict gate, chỉ thay observation. Ma trận hiện tại LLM hỗ trợ cả ba, cascade hỗ trợ semantic/hybrid.

**Q47 [B] – Mô hình có bao giờ được nhận API key hay password trực tiếp không?**

Đáp: Cấu hình mô hình dùng credential ref/sensitive value được service giải theo quyền cho driver xác thực; secret của ca được truyền theo tham chiếu và giải ở tầng thực thi phù hợp. Observation/log/trace phải được redaction/taint kiểm tra. Giá trị bí mật không là dữ liệu cấp model để suy luận. Test canary nhằm kiểm chứng điều này.

**Q48 [B] – Engine có dừng nếu cứ lặp hoặc tiêu tốn quá nhiều token không?**

Đáp: Profile giới hạn max_steps/stuck, quan sát có budget, model calls và resource budgets được cấu hình/ghi nhận ở từng luồng. Nếu không đủ dữ liệu hoặc hết giới hạn, ghi nguyên nhân, dừng/đánh giá theo evidence, không cố báo pass.

## 11.4. Verify, bằng chứng, trace

**Q49 [A] – Phân biệt hành động thành công với ca thành công.**

Đáp: Click thành công chỉ nói lệnh trình duyệt đã xử lý. Assertion kiểm tra tác động nghiệp vụ, ví dụ đếm đúng một việc mới. Completion proof chứng minh những node/checkpoint bắt buộc, verdict tổng hợp điều kiện tương ứng.

**Q50 [A] – Ba tầng verdict, gate và oracle?**

Đáp: Verdict là kết luận kiểm thử từ assertion/proof. Gate xét có chấp nhận kết quả theo hồ sơ hay không. Oracle chấm mục tiêu nghiệp vụ độc lập theo ground truth trong thực nghiệm. Một kết quả có thể oracle thành công nhưng gate refused do degraded hoặc thiếu điều kiện.

**Q51 [A] – Khi nào verdict Inconclusive?**

Đáp: Khi thiếu required assertion, lỗi verification, failure chưa có bằng chứng, thiếu completion proof, trạng thái lỗi/hủy hoặc điều kiện revision không đủ theo bộ reduce. Nếu có bằng chứng xác định required assertion failed, bộ reduce ưu tiên kết quả failure được chứng minh. Xem truth table trong tests/verify.

**Q52 [A] – Tại sao gate từ chối cả kết quả Pass?**

Đáp: Verdict passed xét nghiệp vụ theo chứng cứ sản phẩm. Gate xét thêm completion/revision/evidence, healed, degraded, provisional theo hồ sơ. Strict không chấp nhận healing; allow_healing yêu cầu guard đầy đủ. Degraded/provisional bị từ chối theo code gate hiện tại.

**Q53 [A] – Làm sao ngăn AI tự sửa kỳ vọng để luôn pass?**

Đáp: Ca có revision và assertion kỳ vọng chốt trước, engine sử dụng chúng khi thực thi. Policy chỉ đề xuất action/target; healing giới hạn ở binding/guard và hậu điều kiện. Verify dùng completion và assertion độc lập, không chấp nhận lời nói của model làm evidence.

**Q54 [A] – False pass là gì?**

Đáp: Một lượt sản phẩm chấp nhận nhưng oracle độc lập xác định mục tiêu chưa thành công, trong phạm vi dữ liệu đủ chấm và định nghĩa metric. RQ1 Vision-first có 1 false pass và Semantic có 1; Hybrid không quan sát false pass trong 60 slot. Mẫu hữu hạn cần diễn giải độ bất định.

**Q55 [B] – Trace và artifact khác nhau?**

Đáp: Trace/sự kiện thể hiện dòng thời gian, quyết định, hành động và trạng thái. Artifact là payload/vật chứng như ảnh/log có ref, metadata và quyền truy cập. Kết quả assertion có thể truy đến evidence. Ledger ghi calls/usage cho phân tích chi phí.

**Q56 [B] – Có dùng số lần gọi model làm chi phí được không?**

Đáp: Cần usage đầu vào/đầu ra, cache, model và cơ sở giá. Số call và call có ảnh là các chỉ số hoạt động, không đồng nhất với tiền. Receipt ghi nguồn và dữ liệu; thiếu usage/cost phải giữ unknown. RQ1 báo chi phí ghi nhận theo pinned list price.

## 11.5. UC-04 – BYOK, provider và runtime

**Q57 [A] – Vì sao tách provider, driver, connection, binding?**

Đáp: Provider là catalog metadata; driver triển khai wire protocol; connection lưu thiết lập/credential ref theo workspace; binding chọn connection/model cho role. Tách như vậy engine dùng contract generate/decide, driver chia sẻ giữa các provider, người dùng thay cấu hình mà không phải sửa vòng engine.

**Q58 [A] – Kết nối LLM và Decision có buộc cùng nhà cung cấp không?**

Đáp: WorkspaceModelBinding giữ hai connection ID/model ID độc lập. ProviderService xét đúng vai trò từng kết nối. ProviderResolver xác định override, binding mặc định hoặc env fallback theo ngữ cảnh. Nghiên cứu giữ cặp đã pin riêng trong manifest.

**Q59 [A] – `structured_llm` và `native_systemone` là gì?**

Đáp: Native sử dụng giao thức quyết định trực tiếp với answer có kiểu; structured dùng LLM sinh theo JSON Schema và adapter chuẩn hóa vào DecisionResult. Code kiểm tra selected trong criteria, kiểu và xác suất. Hai mode có provenance khác, cần pin riêng calibration/experiment. RQ1 cuối sử dụng LLM thuần; manifest có Decision `gemini-decision-1` native mode.

**Q60 [A] – Nếu Provider trả choice lạ hoặc xác suất âm thì sao?**

Đáp: Adapter validate response theo question IDs và enum criteria, kiểm giá trị hữu hạn/hợp lệ, chuẩn hóa phân phối khi đủ điều kiện, từ chối giá trị sai. Policy nhận lỗi và xử lý fallback/stop theo cấu hình. Code trong `structured_decision.py`, `_parse_choice` và `normalize_probabilities`.

**Q61 [A] – ProviderResolver phân giải model thế nào?**

Đáp: Nhận connection/model override nếu caller cung cấp; nếu chưa chỉ định connection, tra binding workspace. Lấy secret qua service, kiểm role, xác định model được chọn/default và dùng factory tạo adapter. Nếu không có connection trong ngữ cảnh phù hợp, hỗ trợ fallback env. Manifest pin route/model/mode riêng cho research.

**Q62 [B] – BYOK là gì? Nếu muốn thêm provider mới làm thế nào?**

Đáp: Người dùng cung cấp key riêng vào connection. Với provider tương thích giao thức có sẵn, chọn catalog/custom connection và wire driver tương ứng. Nếu có giao thức mới, thêm driver/contract conformance. API key được mã hóa, role/model và endpoint được kiểm theo đường quản lý provider.

**Q63 [B] – Tại sao mã hóa key bằng AES-GCM mà không chỉ băm?**

Đáp: Backend cần key gốc để xác thực với provider. Envelope dùng data key mã hóa secret, master key mã hóa data key, AAD gắn workspace/credential/version và GCM kiểm tra toàn vẹn. Hash phù hợp kiểm tra một chiều, không khôi phục key. Thư viện `cryptography` cung cấp AES-GCM.

**Q64 [B] – Nếu database bị đọc, key được bảo vệ như thế nào?**

Đáp: Credential record lưu ciphertext, wrapped data key, nonce, phiên bản master và metadata; master key được quản lý riêng. UI trả ref/key hint, giải key phía service theo quyền/kết nối. Cần bảo vệ master key, phân quyền và lọc secret tại tất cả sink, rotate/revoke theo version.

**Q65 [B] – SSRF ở chức năng BYOK/MCP là gì?**

Đáp: Custom URL có thể dụ backend gọi địa chỉ private/metadata hoặc điểm mạng nhạy cảm. Hệ thống kiểm tra URL, DNS/IP, egress và quyền theo mode/provider, test các tình huống địa chỉ nội bộ/rebinding. Local Ollama có chính sách mạng riêng được kiểm soát.

**Q66 [A] – Agent Profile khác AI Model và PolicyProfile?**

Đáp: Agent Profile cấu hình tác tử hội thoại gồm mode, prompt, tools, skill, permission, model ưu tiên. AI Model là mô hình được gọi theo role. PolicyProfile ở engine chứa chiến lược/ngưỡng/vòng lặp. Chọn profile Build không tự đồng nghĩa với gọi cascade hay có toàn bộ quyền.

**Q67 [A] – Plan và Build khác nhau như thế nào?**

Đáp: Plan là chỉ đọc, PermissionEvaluator hard deny tool có risk WRITE/EXECUTE/EXTERNAL. Build dùng quyền tương ứng, READ mặc định allow, write/execute/external ask nếu không có rule phù hợp. Profile có thể giới hạn tools; nhiều proposal cần duyệt nội dung.

**Q68 [A] – Nếu workspace allow nhưng Plan thì sao?**

Đáp: Plan hard block trước khi lookup session/profile/workspace. Tool execute vẫn bị deny. Đây là rule trong code backend, không phụ thuộc model làm theo prompt.

**Q69 [A] – Rule session/profile/workspace mâu thuẫn thì chọn rule nào?**

Đáp: Sau hard rules, evaluator xét session trước, rồi profile, workspace; scope match sẽ trả quyết định. Trong scope ưu tiên tên tool chính xác, wildcard cụ thể, nhóm risk và fallback. Nếu không match MCP mặc định ask, built-in đọc allow, nhóm khác ask.

**Q70 [B] – Skills và Instructions khác nhau?**

Đáp: Instructions là chỉ dẫn workspace/profile, ráp vào context. Skills là playbook reusable có mô tả và body theo `SKILL.md`, lưu trong hệ thống và được tải theo nhu cầu. Danh mục skill gửi ngắn; body tải khi được chọn. Quyền thực thi vẫn kiểm tại tool runtime.

**Q71 [B] – MCP có tác dụng gì và được kiểm quyền ở đâu?**

Đáp: MCP cho phép tích hợp tool bên ngoài bằng discovery/call có cấu trúc. McpClientService kiểm URL/token, `tools/list`, `tools/call`; tên tool được namespaced. ChatOrchestrator/PermissionEvaluator xét quyền trước gọi; mặc định MCP ask nếu chưa có rule.

**Q72 [B] – Vì sao cần context compaction? Tóm gọn có mất chứng cứ không?**

Đáp: Lịch sử và tools dài có thể vượt window, tăng token. ContextAssembler tính meter theo nhóm dữ liệu; CompactionService tóm gọn lịch sử đủ điều kiện khi đạt ngưỡng, bảo toàn run IDs, verdict, diffs và pinned context. Kết quả run vẫn ở dữ liệu bền vững, có thể tra qua ID/ref.

**Q73 [B] – Output spill khác compaction thế nào?**

Đáp: Spill xử lý riêng một tool output lớn, lưu artifact khi có store và trả preview/ref. Compaction tóm gọn phần lịch sử hội thoại để giảm context tích lũy. Cả hai hỗ trợ quản lý ngân sách, có mục đích riêng.

**Q74 [A] – Giải thích quan hệ bội số trong Hình 3.11 (Binding–Connection).**

Đáp: WorkspaceModelBinding chứa tối đa hai tham chiếu connection do hai vai trò LLM/Decision, có thể chưa chọn một hoặc cả hai. Code có hai trường UUID optional và model ID tương ứng. ProviderService giữ `_credentials` một dependency CredentialService cho mỗi service instance.

**Q75 [A] – Hình 3.12 có bước tạo skill và profile làm gì?**

Đáp: SkillsManager gọi API create_agent_skill, repository create_skill lưu SkillSpec. ProfilesManager gọi create_agent_profile, repo lưu profile có base mode/prompt/tools/skills/rules/model ưu tiên. PermissionsMatrix gọi update_agent_settings, repo upsert settings. Đây là các thao tác cấu hình; khi tool chạy, PermissionEvaluator xét luật.

**Q76 [A] – Nếu thầy hỏi sao UML đặt ProviderApi là class mà code toàn hàm?**

Đáp: UML coi ProviderApi là nhóm lớp trách nhiệm điều khiển API, bao gồm các operation cho UC-04 để truy vết lời gọi. Hiện thực Python/FastAPI dùng router và các hàm độc lập cùng module `platform/api/providers.py`. Cùng nguyên tắc áp dụng cho RunApi/VerifyGate/AgentExecution và component React. Có thể mở hàm tương ứng trong code để chứng minh.

## 11.6. RQ1 và phương pháp thực nghiệm

**Q77 [A] – Câu hỏi RQ1 của em là gì?**

Đáp: Hybrid có giảm token, chi phí, thời gian và mức sử dụng ảnh so với Vision-first trong khi giữ mức hoàn thành theo oracle trong biên đã đặt không. Bộ ca và policy LLM giống nhau; Semantic là nhánh bổ trợ.

**Q78 [A] – Tại sao chọn ba nhánh và 180 lượt?**

Đáp: Ba nhánh đại diện dữ liệu ngữ nghĩa, thị giác ưu tiên và kết hợp có điều kiện; 12 ca trên ba ứng dụng, 5 repetitions mỗi arm nên 180 slot. Repetition cho thấy biến động model, so sánh theo cùng ca và lần lặp; cụm ca giúp xử lý sự phụ thuộc. Mẫu còn giới hạn về khái quát.

**Q79 [A] – Biến độc lập và biến phụ thuộc là gì?**

Đáp: Độc lập là cách quan sát. Phụ thuộc gồm oracle success, product pass, call có ảnh, input token, tổng call, thời gian và chi phí. Cùng policy LLM, ca/môi trường, gate, route/cấu hình và oracle được giữ theo manifest; thứ tự randomised, local cache bypass và provider cache báo cáo.

**Q80 [A] – Model sử dụng thật trong RQ1?**

Đáp: Manifest pin LLM `opencode_go:deepseek-v4.1-flash`, cặp Decision `google_gemini_decision:gemini-decision-1`, mode native_systemone. Các arm RQ1 đều policy llm, nên so modality trên cùng LLM. Tên Jev Cascade thuộc chính sách khác trong nền tảng, không phải arm RQ1.

**Q81 [A] – Tại sao không dùng RQ1 kết luận hiệu quả Jev?**

Đáp: RQ1 chỉ đổi observation với cùng LLM. Đánh giá cascade là chiều policy khác, phải so arm phù hợp như RQ3 hoặc thiết kế riêng. Gộp cả modality và policy sẽ làm biến thay đổi đồng thời.

**Q82 [A] – Một lần gọi ảnh và một lượt chạy khác nhau thế nào?**

Đáp: Một lượt chạy gồm nhiều bước/model calls. Hybrid có 43 calls ảnh trong 543 calls tổng, ở 18/60 slot có ít nhất một ảnh. Vision-first có 295 calls ảnh trong 552 calls và 60/60 slot có ảnh. Số 43/295 trong Hình 4.1 là số lần gọi, không phải số slot đạt.

**Q83 [A] – Hybrid giảm bao nhiêu?**

Đáp: So Vision-first, call ảnh từ 295 xuống 43, giảm 252 lần, khoảng 85,4%. Oracle 26/60 so 21/60 (+8,3 điểm phần trăm). Thời gian TB 36,06s so 42,43s (~15% giảm); tổng chi phí mô hình 0,4184 so 0,4426 USD (~5,5% giảm). Input token giảm khoảng 1,9%.

**Q84 [A] – Tại sao ảnh giảm 85% mà tiền chỉ giảm 5,5%?**

Đáp: Tổng calls giảm 9 (543 so 552), token văn bản và số lượt gọi/repair vẫn đáng kể. Chi phí phụ thuộc giá, input/output token và provider cache. Số call ảnh là một chỉ số tài nguyên riêng. Báo cáo ghi pinned-list-price theo bundle, không suy tiền thực thanh toán từ tỷ lệ ảnh.

**Q85 [A] – Non-inferiority là gì?**

Đáp: Kiểm tra phương pháp mới có suy giảm quá biên đã chọn về oracle task success hay không. Hiệu Hybrid − Vision-first có cận dưới KTC 95% -3,3 điểm, vượt biên -5. Theo protocol đã khai, đạt không kém hơn trong mẫu. Đây là cách đánh giá đánh đổi tài nguyên/chất lượng theo biên.

**Q86 [A] – Khoảng tin cậy [-3,3; +20,0] nghĩa gì?**

Đáp: Độ bất định của ước lượng chênh lệch oracle theo bootstrap cụm ca. Nó chứa 0, nên bằng chứng chưa đủ khẳng định superiority; phần dưới vẫn cao hơn -5 nên đáp ứng tiêu chí không kém hơn đã đặt. 95% là mức tin cậy của phương pháp khoảng, không là tỷ lệ ca đạt.

**Q87 [A] – Vì sao không khẳng định Hybrid vượt trội khi 26 > 21?**

Đáp: 26/60 − 21/60 là hiệu quan sát +8,3 điểm. Khoảng tin cậy chứa 0 và p hai phía 0,3125. Số mẫu và độ biến động giới hạn bằng chứng về vượt trội. Phần được chứng minh theo tiêu chí protocol là không kém hơn trong mẫu và giảm mức sử dụng ảnh.

**Q88 [A] – Tại sao 5 điểm phần trăm? Có cơ sở chắc chắn phổ quát không?**

Đáp: Biên 0,05 được ghi trước trong manifest như quyết định thiết kế cho mức suy giảm oracle chấp nhận được khi đổi tài nguyên trong bộ ca này. Kết quả phụ thuộc biên và phạm vi ứng dụng. Nếu bài toán yêu cầu rủi ro rất thấp có thể đặt biên chặt hơn và cần thêm mẫu. Không lựa chọn biên sau khi nhìn vào kết quả.

**Q89 [A] – Ghép cặp như thế nào?**

Đáp: Nối theo ca, biến thể, dòng dữ liệu và repetition giữa hai arm. 60 cặp: 17 cả hai đạt, 30 cả hai chưa đạt, 9 chỉ Hybrid đạt, 4 chỉ Vision-first đạt. Hiệu ròng 5/60. Dữ liệu giữ cụm ca (12 cụm) khi phân tích.

**Q90 [A/B] – Bootstrap hoạt động thế nào? Tại sao theo cụm?**

Đáp: Tính mean chênh lệch trong mỗi cụm ca, lấy mẫu lại các cụm có hoàn lại 10.000 lần với seed pin, tính mean và quantile 2,5/97,5. Repetition trong một ca liên quan nhau, nên giữ cụm giúp phản ánh độ bất định phù hợp. Cú pháp NumPy thực hiện tại `platform/statistics/paired.py`.

**Q91 [B] – P-value 0,3125 và Holm dùng thế nào?**

Đáp: P-value hai phía của sign-flip theo cluster means dùng để xem bằng chứng khác biệt hai phía dưới giả thuyết null. So sánh chính đánh giá theo cận KTC và biên không kém hơn đã khai. Holm điều chỉnh các phép so sánh thăm dò để hạn chế lỗi nhiều kiểm định, ví dụ các phép với Semantic.

**Q92 [A] – Semantic đạt 28/60 cao nhất, tại sao không chọn Semantic luôn?**

Đáp: Nhiều ca đủ thông tin ngữ nghĩa, Semantic cao nhất tổng oracle trong mẫu. Tuy nhiên ở ca hotspot không nhãn Canvasdesk, Vision-first 5/5, Hybrid 4/5, Semantic 2/5; ảnh hữu ích trong ca trực quan. Hybrid tiết kiệm ảnh, chi phí ghi nhận thấp và đạt biên so Vision-first. Lựa chọn modality tùy đặc tính bộ ca.

**Q93 [A] – Shopflow Hybrid 0/20, vậy hệ thống thất bại?**

Đáp: Đây là kết quả bất lợi thật của mẫu. Quan sát thay đổi chưa đủ giải quyết các nhiệm vụ Shopflow trong điều kiện chạy. Để tìm nguyên nhân phải xem trace từng ca; kết luận RQ1 giới hạn trong corpus 12 ca, còn cần tăng độ tin cậy agent và mở rộng nghiên cứu. Không loại những slot thất bại.

**Q94 [A] – Oracle độc lập đánh giá thế nào?**

Đáp: Môi trường benchmark có fixture và ground truth, evaluator riêng đọc dữ liệu mục tiêu để đánh giá hoàn thành. Agent/healer không nhận đáp án oracle trong prompt. Oracle và product verdict có thể khác, phép so sánh ghi cả hai và false pass.

**Q95 [A] – Nếu con người sửa giúp ca giữa nghiên cứu?**

Đáp: Research lock cấm can thiệp tay tại backend trong RQ1–RQ3 để giữ phép so sánh. Run thông thường có cơ chế tiếp quản theo quyền và event `human_intervention`, `tainted_by_human=true`; dấu này phục vụ truy vết. Các thí nghiệm phải giữ điều kiện đã khai và không sửa kết quả sau đó.

**Q96 [B] – Có thực sự tái lập được thực nghiệm?**

Đáp: Manifest, config, slot raw, seed, metrics và integrity được lưu. Recompute offline cho kết quả khớp trong các trường kiểm tra, RQ1 180/180 slot. Chạy live lại là phép đo mới phụ thuộc model/provider/môi trường; seed pipeline không ép mọi output LLM giống nhau.

**Q97 [B] – 1.072 test pass khác tỷ lệ 26/60 như thế nào?**

Đáp: Test tự động phần mềm xác minh implementation theo fixture/fake và điều kiện xác định. RQ1 chạy mô hình live trên benchmark để đo khả năng agent hoàn thành, chi phí và độ biến động. Test suite đạt ở một mốc không tự đảm bảo tất cả tác vụ AI đạt.

**Q98 [B] – Vì sao calibration không sai vẫn provisional?**

Đáp: Mẫu chỉ 6 họ tình huống và mỗi hồ sơ không thấy sai, cận trên một phía vẫn khoảng 39,3%. Điều đó chưa xác nhận rủi ro thấp trên nhiều họ. Trạng thái provisional và gate giữ giới hạn bằng chứng, cần mở rộng họ tình huống trước bảo đảm production.

**Q99 [A] – Giới hạn lớn nhất của RQ1 và hướng tiếp theo?**

Đáp: Corpus gồm 3 ứng dụng, 12 cụm, các lần lặp liên quan, model/provider cache/price và môi trường ảnh hưởng. Cần mở rộng ca trực quan/đa bước, phân tích lỗi theo bước và thu dữ liệu từng cặp/call để kiểm soát chi phí và thời gian tốt hơn. Kết luận hiện tại gắn với model/manifest/mẫu đã đo.

## 11.7. Công việc cá nhân, AI hỗ trợ và nguồn bên ngoài

**Q100 [A] – Phần đóng góp của em cụ thể là gì?**

Đáp mẫu cần điều chỉnh theo quá trình thực tế: “Theo bảng phân công, em phụ trách UC-02 với luồng tiếp nhận, điều phối, engine và đọc kết luận; UC-04 với cấu hình provider, model, hồ sơ tác tử và quyền; và thực nghiệm RQ1. Em trình bày cách các lớp và module phối hợp, các quy tắc quan sát/quyết định, và kết quả đo của RQ1.” Bổ sung những việc riêng mình thực tế đã thực hiện/kiểm tra được.

**Q101 [A] – Em có dùng AI viết code?**

Đáp mẫu nếu đúng: “Em có sử dụng AI hỗ trợ nghiên cứu tài liệu, hiện thực và rà soát code, trong cả các công việc phức tạp. Phạm vi em chịu trách nhiệm là phần được phân công. Em giải thích được kiến trúc, những luồng chính, điều kiện/giới hạn thuật toán và cách kết quả được kiểm chứng.” Sau đó mở code theo câu hỏi cụ thể, nói đúng phần mình đã tham gia hoặc được hỗ trợ.

**Q102 [A] – Những gì là tự nghiên cứu/tích hợp và những gì từ bên ngoài?**

Đáp: Đồ án dùng model dịch vụ, Playwright/FastAPI/React/PostgreSQL, AES-GCM, SoM, cơ chế decision có kiểu, MCP và phương pháp thống kê có sẵn. AgentQA thiết kế hợp đồng, tích hợp các thành phần, điều phối chuyên cho kiểm thử, áp trigger Hybrid, guard, Verify độc lập, lưu evidence và tổ chức thực nghiệm. Khi nói đóng góp cá nhân, dựa trên việc đã làm và chứng cứ thực tế.

**Q103 [B] – Nếu thầy mở hàm thư viện AES, React hoặc NumPy hỏi chi tiết?**

Đáp: Giải thích API của thư viện đang được dùng để giải quyết việc gì, đầu vào/đầu ra và kiểm tra ở AgentQA. Có thể tra implementation nền tảng của thư viện vì nhóm sử dụng công nghệ có sẵn. Ví dụ `AESGCM.encrypt` nhận nonce, plaintext, AAD, trả ciphertext có xác thực; công việc code của AgentQA là envelope, version, scope và bảo vệ key.

**Q104 [A] – Nếu bị hỏi một nhánh code chưa đọc kỹ?**

Đáp: Trình bày trung thực phạm vi hiểu biết, tìm chữ ký hàm, caller và dữ liệu trả về. Ví dụ “Em hiểu trách nhiệm của module này là X; trong luồng UC-02 nó nhận Y và trả Z. Để xác nhận chính xác nhánh lỗi này, em xin mở phương thức tương ứng.” Tập lần theo code thay vì bịa điều kiện/đầu vào/thuật toán.

## 11.8. Câu hỏi thêm từ Chương 1–2 và phương pháp kỹ thuật phần mềm

**Q105 [B] – ReAct có liên hệ gì với AgentQA?**

Đáp: ReAct dùng ý tưởng xen kẽ suy luận và hành động để cập nhật theo phản hồi mới. AgentQA có vòng quan sát–policy–hành động–checkpoint. Đồ án bổ sung hợp đồng có kiểu, guard, ngân sách và Verify đối chiếu độc lập; phần này được giải thích tại Chương 2, mục 2.1.2.

**Q106 [B] – Các benchmark Mind2Web, WebArena và WebVoyager có tác dụng gì với nghiên cứu của nhóm?**

Đáp: Chúng là cơ sở nghiên cứu về tác tử web, môi trường đánh giá và quan sát đa phương thức/grounding. AgentQA chọn benchmark do nhóm kiểm soát với yêu cầu kiểm thử và oracle, nên có thể đánh giá cả mục tiêu nghiệp vụ và false pass. Tỷ lệ của các nghiên cứu khác trên task/metric khác cần diễn giải riêng.

**Q107 [B] – Similo và Robula+ liên quan đến self-healing thế nào?**

Đáp: Robula+ hướng tới XPath bền vững; Similo tổng hợp dấu hiệu tương tự giữa định danh và ứng viên. Đây là hướng tham khảo cho việc dùng nhiều thuộc tính và kiểm đúng entity. AgentQA giữ nguyên kỳ vọng, áp guard/refusal và hậu điều kiện để giảm nguy cơ phục hồi nhầm.

**Q108 [B] – Tại sao không đánh giá dựa trên số ca Pass của sản phẩm?**

Đáp: Pass của sản phẩm có thể khác kết quả nghiệp vụ từ ground truth. Đánh giá còn cần oracle, false pass, chi phí và điều kiện chấp nhận gate. Bảng 1.1/Chương 4 thể hiện yêu cầu chuẩn bị môi trường và tách chất lượng hành động khỏi kết luận.

**Q109 [B] – Phân biệt FR và NFR của UC-02, UC-04.**

Đáp: FR là hành vi cần làm được, như gửi ca cấp run_id, đọc kết quả hoặc lưu provider binding/rule quyền. NFR là thuộc tính chất lượng như an toàn bí mật, cô lập workspace, khả năng truy vết, reliability. Nghiệm thu quan sát được bằng test gửi/đọc thực tế, tình huống lỗi, bảo mật/đồng thời. Bảng 3.1 và docs acceptance mapping truy các yêu cầu tới kiểm thử.

**Q110 [B] – Transformer/attention có phần nào nhóm hiện thực?**

Đáp: Transformer là kiến trúc mô hình ngôn ngữ dùng attention để biểu diễn quan hệ trong chuỗi. AgentQA tích hợp mô hình đã huấn luyện qua API, tập trung thiết kế prompt/observation, contract action, guard và đánh giá. Việc truyền token/ảnh và gọi model là inference ở tầng Models.

# 12. Tờ ôn nhanh và kiểm tra trước ngày bảo vệ

## 12.1. 10 câu phải tự nói được khi gấp tài liệu [A]

1. AgentQA giải bài toán kiểm thử hồi quy nào; kiến trúc 5 lớp gồm gì?
2. Một ca Taskboard có requirement, action, expected, actual, evidence là gì?
3. HTTP 202, run_id, snapshot, job, execution, attempt, lease là gì?
4. Lần từ RunApi → RunService → PostgreSQL → JobQueue → RunWorker → Coordinator → Agent/Replay → Verify → RunReadModel.
5. Vòng AgentRunner từ observe đến policy, guard, dispatch, checkpoint và stop.
6. Bốn nhóm trigger Hybrid; dữ liệu semantic/vision; SoM ánh xạ marker.
7. Choice và Noul trong cascade; confidence, p_max, margin, fallback, degraded.
8. Assertion, completion proof, verdict, gate, oracle khác nhau.
9. Provider/Driver/Connection/Binding, BYOK và PermissionEvaluator Plan → session → profile → workspace → mặc định.
10. RQ1 12×5×3, oracle 26/21/28 trên 60; ảnh 43/295/0; KTC [-3,3; +20,0], biên -5.

## 12.2. Tờ số liệu cần nhớ

| Nội dung | Số cần thuộc |
|---|---|
| Bộ benchmark đầy đủ | 24 ca, 3 ứng dụng, 16 phép đột biến trên 4 nhóm. |
| RQ1/RQ2/RQ3 | 180 / 272 / 225 slot = 677. |
| RQ1 | 12 ca × 5 lần lặp × 3 arms = 180; 60/arm, 12 cụm. |
| Model RQ1 | OpenCode Go DeepSeek V4.1 Flash, policy LLM cả ba; manifest pin Decision Google `gemini-decision-1` native. |
| Oracle Hybrid/Vision/Semantic | 26/60, 21/60, 28/60. |
| Image calls | 43, 295, 0. |
| Total model calls | 543, 552, 606. |
| Thời gian TB | 36,06 / 42,43 / 42,36 giây. |
| Chi phí ghi nhận | 0,4184 / 0,4426 / 0,4870 USD trên mỗi 60 slot. |
| Chênh lệch chính | +8,3 điểm phần trăm, KTC 95% [-3,3; +20,0], biên -5, 12 cụm, 60 cặp. |
| Giảm Hybrid so Vision | 85,4% gọi ảnh; 15% thời gian TB; 5,5% chi phí ghi nhận; 1,9% input token. |
| Calibration | 6 họ trên mỗi hồ sơ, 0 sai quan sát, cận trên 0,393; provisional. |

## 12.3. Bản đồ học toàn bộ A/B và hỗ trợ C

| Phạm vi | Mức | Chương và cách đạt yêu cầu |
|---|---|---|
| Kiến trúc nền, bài toán, API/DB | A/B | 1–2, vẽ lại cấu trúc và mối liên hệ bảng. |
| API gửi ca, giao diện nhận run id | A/B | 3.1–3.3, lần theo startReadyRun và submit_run. |
| Snapshot, idempotency, queue, lease, worker | A | 3.4–3.5, tự nói cách xử lý gửi trùng và claim đồng thời. |
| Trạng thái, hủy, SSE/trace/chi phí | A/B | 3.6, 4.4, 5.8; giải thích control và model receipts. |
| Chat gửi run | B | 3.7, 7.6–7.8; tool dùng chung RunService. |
| Coordinator/AgentRunner/Replay | A/B | 4, chỉ đúng 2 nhánh engine và vòng lặp. |
| Playwright, locator, identity, receipt | B | 4.3–4.5; có ví dụ tránh click lặp và chọn nhầm entity. |
| Semantic/Vision/Hybrid, SoM | A | 5.1–5.4, tự viết lại pseudo-code trigger. |
| LLM/Jev cascade, modality vs policy | A | 5.5–5.7, tính margin với ví dụ, nhánh fallback. |
| Verify/assertions/completion/verdict/gate/oracle | A | 6, giải thích pass/gate refused và false pass. |
| Provider/connection/binding/resolution, adapters | A/B | 7.1–7.4, chỉ các hợp đồng và hàm resolver. |
| BYOK, envelope, SSRF/RBAC/RLS | B | 7.2, 7.5, vẽ DEK/master key và data flow. |
| Profiles, permissions, skills/instructions | A/B | 7.6–7.8, thử các trường hợp DENY/ASK. |
| MCP, context/compaction, spill, commands | B | 7.8, phân biệt chức năng và cách kiểm quyền. |
| Test UC-02/UC-04 | B | 6.6, 7.9, chọn 2–3 tests và giải thích assertion của test. |
| UML các Hình 3.1–3.4/3.7–3.8/3.11–3.12 | A | 8, đọc đúng biểu đồ và mối liên hệ/phương thức. |
| RQ1 full; RQ2, RQ3 tổng quan | A/B | 9, bảng số liệu, non-inferiority và giới hạn. |
| Slide/demo/phản biện | A | 10–11, tập nói không nhìn bài. |
| React/CSS, chi tiết HTTP driver, migration, schema, AES-GCM toán học, NumPy/vẽ biểu đồ | C | 2, 7 và 9, nêu đúng công nghệ/nguồn, đầu vào/đầu ra. |

## 12.4. Nguồn tham khảo đã dùng và định hướng học thêm

Các đường dẫn trong bảng áp dụng cho repo hiện tại. Tài liệu này dựa trên hồ sơ đã lưu và mã thật, không thêm số liệu thực nghiệm. Khi cần đọc công nghệ bên ngoài, tìm tài liệu có trong báo cáo và `docs/architecture.md`/`docs/research/design-evidence.md`, tập trung API/cơ chế đang dùng.

| Chủ đề | Nguồn nội bộ chính | Nguồn công nghệ được ghi trong dự án |
|---|---|---|
| Bài toán, kiến trúc và ranh giới | `README.md`; `docs/product-brief.md`; `docs/architecture.md`; ADR 0001–0002 | FastAPI; PostgreSQL; Pydantic; Playwright; React. |
| Quan sát, grounding, quyết định | `docs/design/execution-and-models.md`; `docs/research/design-evidence.md`; báo cáo Chương 2 | ReAct, Set-of-Mark, TypeSafe Jev và tài liệu provider (báo cáo [9]–[11], [19]). |
| Multi-provider, chat runtime | `docs/adr/0004-multi-provider-byok-chat-and-ui-v2.md`; `docs/specs/workspace-v2-spec.md` | OpenCode packages/core, MCP, HTTPX và API provider. |
| Secret, API và dữ liệu | `docs/design/api-and-security.md`; `docs/design/platform-and-storage.md`; ADR 0001/0004 | cryptography AES-GCM, SQLAlchemy async, Alembic, PostgreSQL và FastAPI. |
| Verify và healing | `docs/design/verification-and-healing.md`; báo cáo mục 2.3 | Phương pháp assertion/locator, nền tự động hóa trình duyệt, công trình phục hồi định vị được trích trong báo cáo. |
| RQ1–RQ3 | `docs/research-questions.md`; `docs/design/experiments-and-evaluation.md`; manifest `benchmarks/experiments/rq1-final.yaml`; report Chương 4 | Tài liệu kiểm định, bootstrap, NumPy; các phương pháp đánh giá web agent trong báo cáo. |
| Báo cáo và slide | `do_an_agentqa/OUTPUT/Bao_cao_do_an_AgentQA_2026.zip` (PDF cập nhật UML); `Slide_bao_ve_AgentQA_PTIT_2026.pdf` | Hình UML xuất từ Visual Paradigm Community Edition. |

Đọc thêm chính các file báo cáo: Bảng 0.1 trang 2, Chương 1 trang 3–11, Chương 2 trang 12–20, Chương 3 trang 21–47 (UC-02 trang 28–30, UC-04 trang 32–34), Chương 4 trang 48–62 (RQ1 trang 52–54), Phụ lục A/B trang 66–68. Các tham số viết tắt trong hình dựa theo Bảng A.2.

## 12.5. Bài tự kiểm tra cuối cùng

- Đóng tài liệu, vẽ 5 lớp và mũi tên dependency. Vẽ luồng gửi ca, giải nghĩa ba định danh run/execution/job và hai kết quả verdict/gate.
- Mở VS Code, lần từ submit_run tới RunWorker, nêu đúng bốn lời gọi `_load`, execute, `_finalize`, release. Chỉ nơi code trả None, nơi chống gửi trùng, nơi bước agent gọi verify.
- Tự lấy ví dụ Taskboard để so observation 3 nhánh, tính margin, mô tả nhánh fallback và từ chối. Viết lại bằng giấy vài dòng pseudo-code Hybrid, không cần nhớ từng ký tự Python.
- Mở Hình 3.7/3.8/3.11/3.12, chỉ đúng boundary/control/entity, đọc bội số, lifeline, loop/alt/opt và mọi cụm thông điệp. Mở đúng file tương ứng.
- Tự tính 85,4%, 8,3 điểm phần trăm, giải thích [-3,3; +20,0] với biên -5; nói kết quả Semantic và Shopflow trung thực. Trả lời Q85–Q93 khi không nhìn bảng số.
- Tự trình bày sáu slide: cấu hình → chạy → quan sát/cascade → phương pháp → kết quả → demo. Sau đó tự trả lời 10 câu ngẫu nhiên từ chương 11 bằng lời mình.

Nếu chưa làm được một bài tự kiểm, quay lại đúng chương tương ứng và đọc code ở normal entry point. Ưu tiên hiểu nguyên nhân thiết kế, dữ liệu và lỗi cụ thể, thay vì học thuộc lời thoại dài.
