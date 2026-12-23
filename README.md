# AgentQA

Nền tảng kiểm thử web bằng AI agent: biến yêu cầu nghiệp vụ thành ca kiểm thử, thực hiện trên trình duyệt thật, chạy hồi quy, phục hồi định vị và cung cấp kết luận truy được về bằng chứng.

Gói 01 (nền runtime, Contracts/DSL, schema và typed client) đến Gói 10 (Workspace v2: Multi-Provider BYOK, Agent Runtime & Chat, Skills/MCP/Instructions/Permissions, Chat-First Web UI v2 và In-App Live Browser Viewport) cùng bản nâng cấp hoàn thiện `1.0.0` (Agent/Verify core, 24 benchmark cases, 16 mutation operators trên 4 nhóm và bộ thực nghiệm live 677 slot RQ1–RQ3 đã recompute đối khớp 100%) đã được triển khai và kiểm chứng trong repo này. Xem chi tiết trong [CHANGELOG](CHANGELOG.md).

## Bắt đầu

1. Đọc [nội quy cho AI](AGENTS.md).
2. Đọc [index tài liệu](docs/README.md).
3. Đọc [định hướng sản phẩm](docs/product-brief.md) và [ba câu hỏi nghiên cứu](docs/research-questions.md).
4. Đọc [cơ sở nghiên cứu](docs/research/design-evidence.md) và [spec sản phẩm](docs/specs/product-spec.md).
5. Đọc [thiết kế hệ thống](docs/architecture.md), các thiết kế chi tiết và [truy vết nghiệm thu](docs/design/acceptance-mapping.md).
6. Đọc [implementation plan](docs/plans/rebuild-plan.md), [kế hoạch Workspace v2](docs/plans/10-workspace-v2-plan.md) và [truy vết nghiệm thu vào plan](docs/plans/acceptance-plan.md).
7. Xem các runbook tái lập: [quickstart](docs/runbooks/quickstart.md), [demo](docs/runbooks/demo.md), [research-reproduction](docs/runbooks/research-reproduction.md), [release-validation](docs/runbooks/release-validation.md).

## Phát triển

Yêu cầu: Python 3.13 (uv quản lý), Node theo `engines >=24` (CI pin Node 24), pnpm 10. Các lệnh gate chính (đã cấu hình trong CI):

```text
uv lock && uv sync --locked
uv run --locked ruff check .
uv run --locked ruff format --check .
uv run --locked lint-imports
uv run --locked pytest -q
uv run --locked python tools/export_schemas.py --check
uv run --locked python tools/check_plan_coverage.py
pnpm --dir apps/web install --frozen-lockfile
pnpm --dir apps/web lint
pnpm --dir apps/web format:check
pnpm --dir apps/web typecheck
pnpm --dir apps/web test
pnpm --dir apps/web build
```

Dependency và lý do chọn nằm trong [docs/dependencies.md](docs/dependencies.md). Test tự động không gọi model thật; mọi egress tới provider bị network guard chặn trong test.

## Các quyết định nền tảng

- Giữ ba câu hỏi nghiên cứu RQ1–RQ3, LLM và Jev cascade.
- Giữ khung năm lớp: Contracts, Models, Agent, Verify, Platform; thiết kế lại các thành phần và hợp đồng bên trong.
- Hỗ trợ tạo ca bằng AI, khám phá ứng dụng, replay và phục hồi có kiểm soát.
- Kiểm chứng độc lập; kỳ vọng kiểm thử giữ nguyên trong từng phiên bản ca.
- Giao diện web, CLI, API và tích hợp CI dùng chung bộ thực thi.
- Ưu tiên chất lượng, mức hoàn thiện, trải nghiệm và độ tin cậy của sản phẩm.

Cấu hình lịch sử RQ1–RQ3 đã chốt và xác minh conformance live: LLM & Vision `deepseek-v4.1-flash` qua `opencode_go` (`text`, `usage`, `cache`, `session`, `structured_output`, `image` đều `verified`) và Decision model `gemini-decision-1` qua `google_gemini_decision` (`native_systemone`, `text`, `structured_output`, `usage` đều `verified`). Ngoài ra nền tảng hỗ trợ đa provider BYOK (`openai_compatible`, `anthropic`, `google_gemini`, `opencode_go`, `opencode_zen`, `ollama`) qua `ProviderRegistry` và `SecretService` mã hóa envelope. Cấu hình mẫu nằm trong [.env.example](.env.example), không chứa API key.

MIT — xem [LICENSE](LICENSE).

## Session 1 — trạng thái cấu hình và bằng chứng

Bản triển khai mới dùng hai chiến lược **LLM Agent** và **Decision–LLM Cascade**. Tuyến mới pin `deepseek-v4.1-flash` (DeepSeek V4.1 Flash) và `gemini-decision-2` (Gemini Decision 2), đều qua OpenCode Go. Định danh `jev_cascade` vẫn được đọc và bảo toàn trong dữ liệu, manifest, receipt và ledger lịch sử. RQ1–RQ3 và Research lock vẫn là hạ tầng lịch sử, Research lock chặn can thiệp tay trên mọi lần chạy RQ1–RQ3. Bản báo cáo và slide mới dùng trục giá trị sử dụng.

Mọi lần gọi API thật trong G1/G2 phải có ngân sách, model thực dùng, token, usage, số gọi, cache, latency, chi phí nhà cung cấp hoặc trạng thái thiếu dữ liệu, mã session, threshold, claim và lệnh tái hiện. Không ghi secret và không suy chi phí thiếu thành zero. Báo cáo giữ form v3 nhưng phải biên tập văn phong, kiểm tra nguồn tham khảo và đối chiếu format PTIT. Slide dùng cặp luồng kiến trúc/xử lý rồi mới đến kết quả.
