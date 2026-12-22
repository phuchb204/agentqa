# Runbook — Demo AgentQA end-to-end (P32.2)

## Mở ứng dụng trên Windows

Mở Docker Desktop rồi nhấp đúp `start-demo.cmd` ở thư mục gốc. Cần uv, Node 24 và pnpm 10. Lần đầu có thể cần mạng để cài thư viện, PostgreSQL và Chromium. Lần sau chương trình dùng lại bản web đã build nếu nguồn chưa đổi.

- Mặc định mở ca `taskboard_create_item` đã chốt trên Taskboard cục bộ. Bấm **Chạy revision sẵn sàng**, mở mã lượt rồi chọn **Xem chi tiết**. Kiểm tra `item_exists_once`, Expected 1, Observed count=1, verdict và gate thực tế. Trong Chat có thể chọn Build và yêu cầu chạy ca này với chính sách `jev_cascade`. Kiểm tra thẻ duyệt trước khi đồng ý.
- `start-demo.cmd --offline` chọn Replay và bỏ qua khóa. `start-demo.cmd --check` tự chạy Replay qua UI ẩn, kiểm tra kết luận rồi thoát. Hai chế độ này không nạp khóa từ tệp. Không nhập khóa vào phiên offline.
- `start-demo.cmd --app` mở ứng dụng local ở cổng 8000 với database `agentqa` của profile test. Chế độ này dùng cấu hình riêng của workspace, không tự thêm ca hoặc thay kết nối. Dừng bằng Ctrl+C. PostgreSQL test dùng tmpfs, dữ liệu có thể mất khi dừng container.

Phiên demo mặc định và offline dùng database mới cho mỗi lần mở, tự đăng nhập trên loopback và tự dọn database khi đóng cửa sổ Chromium bình thường. Giữ cửa sổ lệnh mở. Nếu cần lưu bằng chứng, tải báo cáo trước khi thoát. Không dừng container để đóng demo.

Nếu mất mạng, hết hạn mức hoặc khóa bị từ chối, lưu báo cáo hiện tại, đóng Chromium rồi chạy `.\start-demo.cmd --offline` trong PowerShell tại thư mục gốc. Giới thiệu rõ đây là Replay theo kịch bản cố định. Nên chạy trước `.\start-demo.cmd --check` khi còn mạng để chuẩn bị các phụ thuộc.

Thiết kế khởi động dùng lại migration, API, worker nhúng, supervisor, fixture Taskboard và ca mẫu của UI E2E. Chế độ mặc định lấy riêng khóa Go từ `AGENTQA_LLM_API_KEY` trong `.env` cục bộ, chỉ dùng các đích OpenCode Go đã định trước. Hai kết nối của workspace tạm dùng mã hóa envelope với khóa chủ ngẫu nhiên riêng cho phiên. Không đưa khóa vào tham số lệnh. Khi thiếu khóa, chương trình báo và mở Replay. Khởi động không gọi mô hình. Gửi Chat hoặc chạy ca dùng AI có thể tiêu hao hạn mức.

Worker nhúng tìm workspace theo quyền của từng người dùng đang hoạt động. Khi nhận việc chạy trình duyệt, hàng đợi ghi nhận lần thực thi theo số phiên cấp việc. Khi chạy lại, worker tạo lần thực thi mới để phân biệt với lần trước. Trên Windows, supervisor chuyển truy vấn kết nối mô hình và bộ nhớ đệm sang vòng lặp Selector để psycopg truy cập PostgreSQL trong khi Playwright chạy trên Proactor.

Nghiệm thu bằng cách mở từ thư mục khác, kiểm tra đúng ca, môi trường, chính sách, chạy Replay qua UI, đối chiếu báo cáo và kiểm tra dọn tài nguyên. Kiểm tra kết nối mô hình thật riêng với kiểm thử tự động.

## Chi phí trong báo cáo lượt chạy

Trong **Xem chi tiết → Usage và chi phí**, hiển thị riêng phí API báo và giá trị theo bảng giá. Đơn vị USD, không cộng hai số. Với Go, phí API có thể bằng 0 khi còn hạn mức thuê bao. Giá trị theo bảng giá cho biết giá tương đương của lượng token sử dụng. Số tiền quyết toán cần đối chiếu tại Console. Phí thuê bao tháng nằm ngoài báo cáo từng lượt.

Để so sánh hai chính sách, chạy **Decision–LLM Cascade** trước và ghi lại mã lượt. Trở về ca Taskboard, chọn **LLM Agent** ở mục **Policy thực thi**, chạy cùng revision và mở báo cáo thứ hai. Đối chiếu kết luận, token và giá trị theo bảng giá trên từng báo cáo. Nếu các bên chỉ cung cấp số liệu cho một phần lượt gọi thì giao diện ghi “một phần”. Hai lần demo riêng lẻ chưa đủ để kết luận chính sách nào tiết kiệm hơn trong thực nghiệm.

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
