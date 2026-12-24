# Runbook — Demo AgentQA end-to-end (P32.2)

## Mở ứng dụng trên Windows

Mở Docker Desktop rồi nhấp đúp `start-demo.cmd` ở thư mục gốc. Cần uv, Node 24 và pnpm 10. Lần đầu có thể cần mạng để cài thư viện, PostgreSQL và Chromium. Giữ cửa sổ lệnh mở. Mỗi lần khởi động, chương trình tạo lại dữ liệu mẫu trong một phiên tạm và tự đăng nhập trên máy này. Hãy tải báo cáo cần giữ trước khi đóng Chromium.

### Trình diễn phục hồi trên Wikipedia tiếng Việt

Phiên mặc định phải có cả `taskboard` và `wikipedia-vietnamese`. Khi hỏi Chat có những dự án nào có thể kiểm thử, đối chiếu hai mã này với danh sách môi trường trong kết quả đọc của Chat. Với khóa OpenCode Go, danh sách ca gồm một ca Taskboard và ba ca Wikipedia. Khi không nạp khóa, chỉ bỏ ca Wikipedia cần AI.

Trước khi tạo phiên, chương trình thử phân giải địa chỉ công khai của Wikipedia tối đa ba lần. Nếu cả ba lần thất bại, chương trình báo lỗi và dừng trước khi tạo dữ liệu. Kiểm tra mạng và chạy lại `start-demo.cmd`, hoặc chủ động dùng `--taskboard` hay `--offline` khi chỉ cần Taskboard. Với phiên cũ chỉ có mã dạng `app-…`, hãy lưu kết quả cần giữ rồi mở phiên mới. Mỗi phiên có dữ liệu riêng.

Khi có khóa OpenCode Go, trình khởi động mở sẵn ca **`wikipedia_faq_ai_recovery`**. Nếu thiếu khóa, chương trình mở ca `wikipedia_faq_recovery` để phục hồi bằng quy tắc. Cả hai dùng môi trường `wikipedia-vietnamese` với chế độ phục hồi (`Replay + Self-Healing (Decision)`) và chờ người dùng bấm **Chạy revision sẵn sàng**. Không cần đăng ký lại website hoặc nhập ca. Mở mã lượt chạy rồi chọn **Xem chi tiết**.

Ca mẫu mở [Trang Chính](https://vi.wikipedia.org/wiki/Wikipedia:Trang_Ch%C3%ADnh), xác nhận có liên kết **FAQ**, bấm liên kết và kiểm tra tiêu đề **Wikipedia:Câu hỏi thường gặp** ở trang đích. Ca chỉ đọc trang công khai, không đăng nhập và không sửa bài. Trình khởi động cho phép đúng máy chủ `vi.wikipedia.org` ở cổng 443 theo các địa chỉ công khai đã phân giải. Địa chỉ gốc có thể chuyển hướng nên môi trường dùng đường dẫn trực tiếp.

**Trình diễn AI trong một phút**

Trong thẻ **Cấu trúc**, chỉ vào tên “Những câu hỏi phổ biến” ở bước `open_faq`. Thẻ **YAML** cho thấy mã sai `#help-questions-old`. Đây là hai chi tiết giả lập trong ca kiểm thử. Sau khi chạy, mở **Xem chi tiết → Phục hồi**. Đối chiếu kết quả của quy tắc với tên mô hình và lựa chọn của AI. Xem **Kiểm chứng** để xác nhận tiêu đề trang đích rồi đối chiếu **Mức dùng và chi phí**. Tên chế độ chạy không đủ để chứng minh đã gọi AI.

**Ba lượt đối chiếu không cần mô hình**

| Lượt | Ca và chế độ | Dấu hiệu cần chỉ ra |
| --- | --- | --- |
| 1 | `wikipedia_faq` · kịch bản cố định (`Replay`) | Liên kết có mặt, tiêu đề đích đúng, cổng kiểm tra chấp nhận. |
| 2 | `wikipedia_faq_recovery` · kịch bản cố định | Liên kết vẫn có mặt nhưng chỉ dẫn bấm dùng mã sai `#faq-old`. Lượt chạy dừng trước khi kiểm tra tiêu đề, chưa đủ bằng chứng để kết luận. |
| 3 | Giữ nguyên ca ở lượt 2, bật phục hồi | Trong **Phục hồi**, chỉ ra mã sai ở mục tiêu ban đầu và liên kết `FAQ` tìm lại được. Trong **Kiểm chứng**, cả `faq_link_visible` và `faq_heading` đều đạt. |

Khi chuyển ca, vào **Ca kiểm thử**, kiểm tra môi trường đang chọn là `wikipedia-vietnamese` và chọn chế độ trong mục **Policy thực thi**. Không áp dụng đề xuất sửa trong lúc so sánh. Lượt 3 minh họa cách phục hồi khi tên đã lưu vẫn đúng.

**Vì sao kết luận đạt nhưng cổng kiểm tra từ chối?** Tiêu đề đích chứng minh thao tác đã dẫn tới đúng trang. Cổng kiểm tra nghiêm ngặt vẫn từ chối lượt có phục hồi (`refused`, `healed`) để người dùng xem lại thay đổi trước khi chấp nhận. Phiên bản ca gốc vẫn giữ nguyên. Không coi việc dừng ở lượt 2 là lỗi của Wikipedia.

Có thể giải thích với hội đồng như sau.

> Em cố ý thêm một mã định vị sai ở đúng bước bấm liên kết, mô phỏng tình huống giao diện thay đổi. Em giữ nguyên tên liên kết, mục tiêu và cách kiểm tra kết quả. Khi bật phục hồi, hệ thống có thể tìm lại liên kết dựa vào loại phần tử và tên. Sau khi bấm, bộ kiểm chứng độc lập kiểm tra tiêu đề trang đích. Em không thay đổi nội dung Wikipedia.

### Chạy lại và lưu bằng chứng

Chạy `.\start-demo.cmd --check-wikipedia` tại thư mục gốc để thực hiện cả ba lượt trên Internet bằng Chromium ẩn, không nạp khóa mô hình. Mỗi lần chạy tạo một thư mục mới trong `artifacts/wikipedia-demo/`. Các cặp tệp ảnh và dữ liệu có tên `01-control`, `02-stale` và `03-healed`. Các tệp này vẫn còn sau khi đóng phiên.

Trong tệp dữ liệu lượt 3, xem `healing[0].original_target`, `actual_target`, `guard_checks` và `dispatch_outcome`. Đối chiếu `detail.snapshot.content_digests` và `environment_revision` ở lượt 2 và 3 để chứng minh cùng phiên bản ca và môi trường. Kiểm tra `detail.executions[0].assertions` để đọc bằng chứng và `detail.usage` để xem số lần gọi mô hình.

Hệ thống chấm điểm các phần tử trước. Nếu đã đủ căn cứ, nó có thể phục hồi bằng quy tắc (`heuristic`) mà không gọi mô hình. Khi đó, không dùng lượt này để kết luận về Gemini, các ngưỡng của mô hình quyết định hay tỷ lệ phục hồi chung. Ba lượt minh họa này tách khỏi thực nghiệm RQ1–RQ3.

### Ca Wikipedia cần mô hình quyết định

Ca `wikipedia_faq_ai_recovery` phải bấm đúng liên kết trên trang thật khi cả tên đã lưu và mã định vị đều sai. Hai kiểm chứng trước và sau bước bấm giữ nguyên. Chỉ phiên bản ca này trong phiên trình diễn được gắn cấu hình yêu cầu mô hình quyết định, bỏ qua bộ nhớ đệm của ứng dụng. Các ca cũ và lượt nghiên cứu giữ cấu hình riêng.

Trình khởi động đăng ký phiên bản, lưu tham chiếu cấu hình trong ảnh chụp lượt chạy, rồi chuyển cấu hình đến bộ phục hồi. Trước khi gọi mô hình, lọc theo loại phần tử và xếp danh sách ngắn bằng độ giống ký tự của tên hoặc chú thích liên kết. Chấm điểm bằng quy tắc trên cùng trang để đối chiếu. Không đưa kết quả kiểm chứng, địa chỉ đích hay đáp án định sẵn vào yêu cầu chọn. Nếu thiếu mô hình, lựa chọn không hợp lệ hoặc không qua kiểm tra an toàn, phải dừng. Chỉ chấp nhận minh chứng khi có lời gọi mới, bản ghi chọn phần tử, thao tác thành công và cả hai kiểm chứng đạt.

Chạy `.\start-demo.cmd --check-wikipedia-ai` để thực hiện ba lượt riêng với Gemini Decision 2 qua OpenCode Go. Có thể thêm số lượt từ 1 đến 6 sau lệnh. Lệnh này có thể tính phí và cần khóa. Khi thiếu khóa, chương trình dừng. Kiểm thử tự động dùng mô hình giả, tách biệt với lệnh này.

Mỗi đợt tạo thư mục `artifacts/wikipedia-demo/<thời điểm>-ai/` chứa ảnh lúc mở ca, ảnh báo cáo và dữ liệu từng lượt. Tệp `summary.json` ghi cả lượt chưa đạt. Kiểm tra `verified` và từng điều kiện trong `checks`. Tệp từng lượt ghi `detail.snapshot.cache_profile` bằng `off`, `detail.usage.settled_calls` bằng 1 khi đã xác nhận đúng một lần gọi. Trong `healing[0].ranking.decision_evidence`, đối chiếu mã ở `answer.choice` với `criteria`. Xem `answer.probabilities` để so sánh với lựa chọn thứ hai. Các trường `rule_outcome`, `rule_reason` và `rule_margin` ghi kết quả của quy tắc trên cùng trang. Hai mức tối thiểu khi phục hồi là 0,55 cho độ tin cậy và 0,15 cho chênh lệch. Giữ nguyên cổng kiểm tra nghiêm ngặt. Không cộng kết quả vào RQ1–RQ3.

Ngày 24/12/2026, lượt thử trước `f1fe11b8` và ba lượt `a3ffc7e2`, `46e0bf51`, `57da36c2` đều chọn FAQ, bấm thành công và đạt hai kiểm chứng. Quy tắc từ chối ở cả bốn lượt do chênh lệch 0,0373. Nhà cung cấp báo 0 USD, tổng ước tính theo bảng giá là 0,0003488 USD. Đây là bốn lần lặp của một tình huống. Nội dung Wikipedia, mã phần tử và điểm có thể thay đổi.

### Các chế độ khác

- `start-demo.cmd --taskboard` chỉ mở Taskboard với ca `taskboard_create_item` và cấu hình mô hình hiện có.
- `start-demo.cmd --offline` mở Taskboard theo kịch bản cố định và bỏ qua khóa. Dùng khi mất mạng hoặc khi Wikipedia thay đổi giao diện. Đây là ca tạo việc cục bộ, không chứng minh khả năng phục hồi trên Wikipedia.
- `start-demo.cmd --check` tự chạy ca Taskboard trong Chromium ẩn, kiểm tra `item_exists_once` có `count=1` và cổng kiểm tra đạt, rồi thoát.
- `start-demo.cmd --app` mở ứng dụng cục bộ ở cổng 8000 với cơ sở dữ liệu `agentqa`. Chế độ này không tự thêm ca hoặc thay kết nối. Dừng bằng Ctrl+C. Dữ liệu có thể mất khi dừng vùng chứa PostgreSQL thử nghiệm.

Thiết kế khởi động dùng lại migration, API, worker nhúng, supervisor, fixture Taskboard và ca mẫu của UI E2E. Chế độ mặc định lấy riêng khóa Go từ `AGENTQA_LLM_API_KEY` trong `.env` cục bộ, chỉ dùng các đích OpenCode Go đã định trước. Hai kết nối của workspace tạm dùng mã hóa envelope với khóa chủ ngẫu nhiên riêng cho phiên. Không đưa khóa vào tham số lệnh. Khi thiếu khóa, Wikipedia vẫn dùng quy tắc phục hồi và Taskboard dùng kịch bản cố định. Khởi động không gọi mô hình. Gửi Chat hoặc chạy ca dùng AI có thể tiêu hao hạn mức.

Worker nhúng tìm workspace theo quyền của từng người dùng đang hoạt động. Khi nhận việc chạy trình duyệt, hàng đợi ghi nhận lần thực thi theo số phiên cấp việc. Khi chạy lại, worker tạo lần thực thi mới để phân biệt với lần trước. Trên Windows, supervisor chuyển truy vấn kết nối mô hình và bộ nhớ đệm sang vòng lặp Selector để psycopg truy cập PostgreSQL trong khi Playwright chạy trên Proactor.

Khi khởi động tiến trình giám sát, chương trình ghép tên tùy chọn và mã điều khiển bằng dấu `=` trong cùng một đối số. Cách này giữ nguyên cả mã ngẫu nhiên bắt đầu bằng dấu gạch ngang. Kiểm tra bằng bộ đọc đối số thật với hai mã thử bắt đầu bằng dấu gạch ngang, sau đó chạy lại cả Taskboard và Wikipedia.

Nghiệm thu bằng cách mở từ thư mục khác, kiểm tra đúng ca, môi trường, chính sách, chạy Replay qua UI, đối chiếu báo cáo và kiểm tra dọn tài nguyên. Kiểm tra kết nối mô hình thật riêng với kiểm thử tự động.

## Chi phí trong báo cáo lượt chạy

Trong **Xem chi tiết → Usage và chi phí**, hiển thị riêng phí API báo và giá trị theo bảng giá. Đơn vị USD, không cộng hai số. Với Go, phí API có thể bằng 0 khi còn hạn mức thuê bao. Giá trị theo bảng giá cho biết giá tương đương của lượng token sử dụng. Số tiền quyết toán cần đối chiếu tại Console. Phí thuê bao tháng nằm ngoài báo cáo từng lượt.

Để so sánh hai chính sách trên Taskboard, mở `start-demo.cmd --taskboard`, chạy **Decision–LLM Cascade** trước và ghi lại mã lượt. Trở về ca Taskboard, chọn **LLM Agent** ở mục **Policy thực thi**, chạy cùng revision và mở báo cáo thứ hai. Đối chiếu kết luận, token và giá trị theo bảng giá trên từng báo cáo. Nếu các bên chỉ cung cấp số liệu cho một phần lượt gọi thì giao diện ghi “một phần”. Hai lần demo riêng lẻ chưa đủ để kết luận chính sách nào tiết kiệm hơn trong thực nghiệm.

Theo [Inference API](https://opencode.ai/docs/console/api/inference/#cost), lấy `usage.cost` làm phí OpenCode báo, trừ khi API đánh dấu `estimated`. Ưu tiên `usage.opencode.list_cost` cho giá trị theo bảng giá. Nếu thiếu, tra đơn giá đã chốt trong CSDL rồi đến [bảng giá Go](https://opencode.ai/inference/go/v1/models) ngày 22/12/2026. Ước tính văn bản tính riêng đầu vào thường, đọc cache và đầu ra, có xét ngưỡng ngữ cảnh và giờ UTC. Chi phí ghi cache, phương tiện và điều chỉnh ngoài bảng cần số nhà cung cấp trả về. Rà lại đơn giá khi nhà cung cấp thay đổi.

Triển khai theo thứ tự giữ số tiền trong Usage, ghi từng căn cứ theo lượt gọi vào cost_entries, tổng hợp riêng từng loại tiền và căn cứ, sau đó hiển thị ở báo cáo. Kiểm tra trường hợp miễn phí, trả phí, thiếu giá, thiếu lượt gọi, cache và ranh giới khuyến mại. Thiếu dữ liệu phải hiện chưa rõ hoặc một phần. Không tính lại dữ liệu nghiên cứu cũ.

## Demo tự động với mô hình giả lập

- Ngày: 2026-10-11
- Trạng thái: Đã chạy thành công (10/10 bước, mode fake, live_calls=0)
- Liên quan: [spec product](../specs/product-spec.md), [plan gói 09](../plans/09-release.md)

## 1. Phạm vi

Demo user flow hoàn chỉnh trên ứng dụng synthetic (taskboard) và tài khoản synthetic:

```text
URL/tài liệu → source/requirement → authoring proposal → source confirmation →
promote case ready → agent run (fake models) → replay → benign mutation/heal →
bug detection → evidence/report → compare
```

## 2. Tài khoản và dữ liệu synthetic

- Owner workspace: `ui-owner-*` (tạo mới mỗi lần demo, mật khẩu test cố định trong harness).
- Ứng dụng mục tiêu: taskboard fixture (`taskboard@1`) với namespace riêng mỗi run.
- Models: **fake** — authoring/policy/engine dùng fake transports (`HarnessAuthoringGo`, PlanDrivenGo/ScriptedJev).
  Không có live call nào tới Go/Zen trong demo; `live_calls=0` trong receipt.

## 3. Chạy demo

```text
uv run --locked python tools/run_demo.py --models fake
```

- `--models` chỉ nhận `fake`. Chế độ live không thuộc runbook này.
- Output: tóm tắt JSON các bước + đường dẫn report trong `artifacts/demo/`.
- Report mới nhất: `artifacts/demo/latest.json` — chứa `mode`, `live_calls`, từng step với ok/detail.

Receipt lần chạy 2026-10-11: `artifacts/demo/20261011T183219Z.json` — 10/10 steps ok,
`mode=fake`, `live_calls=0`. Log: `.opencode/execution/release-20261011/receipts/t9-demo-run.log`.
Lưu ý: demo cần PostgreSQL test profile. Nếu port mặc định 55432 bị giữ, đặt
`AGENTQA_TEST_PGPORT` (ví dụ 15432) cho cả `docker compose` và tool (xem change C2 trong ledger).

## 4. Các bước và bằng chứng

| Bước | Diễn giải | Bằng chứng |
|---|---|---|
| source.document_ingested | Upload tài liệu `demo-source.md` và trích xuất segments | `source_id`, `revision_no`, số segments trong receipt |
| authoring.proposal_generated | Authoring job từ source + requirement `create_item` bằng fake model | `job_id`, `state`, số proposals trong receipt |
| authoring.proposal_applied | Áp proposal vào draft `demo_case` qua `edit_version`/diff | `edit_version`, số dòng diff trong receipt |
| case.promoted_ready | Xác nhận nguồn (`confirm-sources`) và promote revision ready | `revision_id`, `content_digest` trong receipt |
| agent.run_passed | Submit run policy `llm` với fake agent script | `verdict=passed`, `item_count=1` trong receipt |
| replay.run_passed | Replay strict của cùng revision | `verdict`, `gate` trong receipt |
| mutation.healed | Drill fixture (`healing_delete_item`) + phục hồi với `allow_healing` | `verdict=passed`, annotation `healed` trong receipt |
| bug.detected | Ca kỳ vọng 2 bản ghi nhưng app chỉ tạo 1 → business failed | `verdict=failed`, `observed_count=1` trong receipt |
| evidence.report | Tạo báo cáo JSON cho run lỗi | `report_id`, `digest`, HTTP 200 content trong receipt |
| compare.config_diff | So agent run và replay run | `policy` khác nhau, cùng config còn lại trong receipt |

## 5. Ghi chú trung thực

- Mọi bước ghi `mode=fake`. Không tráo fake panels thành model thật trong UI/demo.
- `live_calls=0`: số call thật tới provider. Usage trong ledger fake tokens chỉ dùng cho accounting nội bộ, không phải chi phí thật.
- Demo không thay thế bằng chứng live của P15/P29.

Trong workspace demo, OpenCode Go dùng DeepSeek V4.1 Flash cho Chat và nhánh LLM, Gemini Decision 2 cho nhánh quyết định. Kiểm tra model thực trả về trong nhật ký từng lần gọi. Khi thiếu khóa, Replay chỉ kiểm tra đường chạy kịch bản.
