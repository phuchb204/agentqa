# AGENTS.md — nội quy cho AI coding assistant

## Ngữ cảnh

AgentQA đang được phát triển theo kiến trúc 5 lớp cùng Workspace v2 (Multi-Provider BYOK, Agent Runtime, Skills/MCP/Instructions/Permissions, Chat-First UI và In-App Live Browser Viewport). Trước khi làm việc, đọc `README.md`, `docs/README.md`, `docs/product-brief.md`, `docs/research-questions.md`, `docs/research/design-evidence.md`, `docs/specs/product-spec.md`, `docs/specs/workspace-v2-spec.md`, `docs/architecture.md`, `docs/design/acceptance-mapping.md`, `docs/plans/rebuild-plan.md`, `docs/plans/acceptance-plan.md`, `docs/plans/10-workspace-v2-plan.md` và các ADR liên quan (`0001`–`0004`) được index trong `docs/README.md`.

Tài liệu phân biệt rõ trạng thái yêu cầu, quyết định thiết kế và phần đã triển khai kèm kiểm chứng.

## Quyết định của chủ dự án

- Bắt buộc giữ RQ1–RQ3, LLM và Jev cascade, cùng cơ chế Research lock chặn toàn bộ can thiệp tay trên các lần chạy thực nghiệm RQ1–RQ3.
- Hỗ trợ đa provider BYOK theo `docs/adr/0004-multi-provider-byok-chat-and-ui-v2.md` (`openai_compatible`, `anthropic`, `google_gemini`, `opencode_go`, `opencode_zen`, `ollama`) với `ProviderRegistry` và secret mã hóa envelope trong `SecretService` (không trả plaintext API key về API/UI/trace). Các thực nghiệm RQ1–RQ3 vẫn giữ tuyến baseline đã pin.
- Giữ khung năm lớp Contracts, Models, Agent, Verify, Platform; biên kiến trúc được kiểm soát bởi `lint-imports`.
- Chủ động chọn giải pháp sản phẩm và kỹ thuật tốt nhất theo chất lượng, độ tin cậy, trải nghiệm và khả năng mở rộng.
- Không dùng giới hạn thời gian hoặc nhân lực để thu hẹp thiết kế. Chủ dự án phát triển bằng AI agent.
- Chỉ hỏi khi thiếu thông tin thực tế không thể suy ra hoặc có xung đột yêu cầu; các lựa chọn thiết kế thông thường do AI quyết định và giải thích trong tài liệu.

## Thiết kế và triển khai

- Viết spec sản phẩm, thiết kế hệ thống và implementation plan trước khi viết mã sản phẩm.
- Phân biệt yêu cầu bắt buộc, quyết định thiết kế và giả thuyết cần thực nghiệm.
- Mỗi yêu cầu phải có tiêu chí nghiệm thu quan sát hoặc đo được (`FR/NFR/AC` và `V2-AC-01`..`V2-AC-21`).
- Contracts quản lý dữ liệu dùng chung; Models quản lý adapter mô hình và `ProviderRegistry`; Agent quản lý quan sát, policy, thực thi, replay, phục hồi, Agent Runtime (plan/build, tool registry, compaction, skills/instructions/permissions, MCP); Verify kiểm chứng độc lập; Platform quản lý ca, điều phối, lưu trữ, thực nghiệm, Browser Supervisor (CDP screencast, action overlay, human takeover, element picker) và giao diện Web v2.
- Giữ độc lập giữa ra quyết định và kết luận kiểm thử; mọi can thiệp tay trong phiên Live Browser đều ghi `RunEvent(type="human_intervention")` và đánh dấu `tainted_by_human=true`.
- Không kế thừa contracts v1, giới hạn 8 KB, ngưỡng confidence, danh sách action hoặc dependency cũ như ràng buộc bắt buộc.
- Chọn dependency có lý do, ghi nhận quyết định và cấu hình kiểm tra chất lượng phù hợp.
- Không sửa test hoặc CI để né lỗi. Test tự động dùng fake/stub, không gọi API thật của các nhà cung cấp mô hình. Thí nghiệm gọi API thật phải tách riêng và ghi nhận chi phí.
- Không tạo số liệu thực nghiệm giả hoặc trình bày thiết kế như tính năng đã triển khai.

## Quy ước

- Nội dung tài liệu, UI và prompt tiếng Việt; tên file và định danh tiếng Anh.
- Không comment trong code; dùng tên định danh và cấu trúc rõ nghĩa.
- Tài liệu mô tả dự án; không viết nhật ký cá nhân hoặc phân công thành viên.
- Cập nhật tài liệu liên quan cùng thay đổi hành vi, kiến trúc hoặc quy trình.
- Không commit `.env`, khóa truy cập hoặc dữ liệu nhạy cảm; không ghi bí mật vào prompt, trace, test hoặc tài liệu.
- Khi bắt đầu commit: dùng nhánh `feat|fix|chore|docs/<slug>` và Conventional Commits. Không push thẳng `main`, không tự merge; dùng PR và các kiểm tra đã cấu hình.
- Khi dọn hoặc khởi tạo lại repo, không tự xoá lịch sử Git, tạo commit đầu tiên hoặc gắn remote nếu chưa được yêu cầu.

## Lệnh kiểm tra bắt buộc

Chạy từ repo root; lockfile là nguồn pin phiên bản:

```text
uv run --locked ruff check .
uv run --locked ruff format --check .
uv run --locked lint-imports
uv run --locked pytest -q
uv run --locked python tools/export_schemas.py --check
uv run --locked python tools/check_plan_coverage.py
uv run --locked python tools/run_acceptance.py --models fake
uv run --locked python tools/run_ui_e2e.py
pnpm --dir apps/web generate:client:check
pnpm --dir apps/web lint
pnpm --dir apps/web format:check
pnpm --dir apps/web typecheck
pnpm --dir apps/web test
pnpm --dir apps/web build
```

`tools/export_schemas.py` (write mặc định, `--check` read-only) sinh `schemas/`; `apps/web/scripts/generate-client.ts` (`--check`) sinh typed client + Ajv validators. Test không đọc `.env`, không gọi provider API thật; network guard chặn provider egress.
