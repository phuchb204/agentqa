# ADR 0004 — Kiến trúc Multi-Provider (LLM/Decision + BYOK), Nền tảng Agent Chat đầy đủ, In-App Live Browser và Giao diện v2 theo OpenCode Desktop

- Ngày: 2026-12-12
- Trạng thái: Đề xuất chốt kiến trúc (bản hoàn chỉnh: Multi-Provider/BYOK, Agent Runtime 7 trụ cột, In-App Live Browser, UI v2)
- Phạm vi: Contracts, Models, Agent, Platform (DB, API, Security, Chat/Runtime, Supervisor/Streams), Web UI (`apps/web`), Tài liệu/Research provenance
- Liên quan: [ADR 0001](0001-modules-and-durable-control-plane.md), [ADR 0002](0002-action-receipts-and-independent-evidence.md), [ADR 0003](0003-commandcode-provider-pairs.md), [Spec v2](../specs/workspace-v2-spec.md), [Plan Gói 10](../plans/10-workspace-v2-plan.md)

## Bối cảnh

Phiên bản 0.1.0 của AgentQA (Gói 01–09) đã chốt khung 5 lớp và kiểm chứng độc lập, nhưng tồn tại 5 giới hạn cản trở việc sử dụng thực tế và mở rộng dài hạn:

1. **Provider bị khoá cứng theo enum và env var**: `ProviderRoute` chỉ gồm 4 giá trị ghép thành 2 cặp cố định (`opencode`, `commandcode`) qua biến môi trường `AGENTQA_MODEL_PAIR`. Người dùng không thể kết nối API key từ giao diện, không thể tách rời việc chọn LLM và Decision model, và không thể dùng nhà cung cấp phổ biến (Gemini, OpenAI, DeepSeek, OpenRouter) hay BYOK.
2. **Decision model gắn chặt wire `/systemone`**: `DecisionModelPort` hiện chỉ có adapter cho `/systemone` (OpenCode Zen, Command Code). Khi mở rộng sang Gemini Decision, OpenRouter hoặc BYOK, cần cơ chế adapter chuẩn hoá mà không làm nhiễu số liệu nghiên cứu/calibration của System One gốc.
3. **Thiếu nền tảng Agent tương tác hoàn chỉnh (Chat + Tools + Skills + Context + Permissions + MCP)**: Người dùng phải đi qua nhiều màn hình rời rạc và chưa có cơ chế tái sử dụng quy trình QA (Skills), quản lý ngữ cảnh/compaction, phân quyền tool chi tiết hay nối công cụ ngoài qua MCP như kiến trúc `packages/core` của OpenCode.
4. **Trình duyệt live mới dừng ở mức polling ảnh PNG 2 FPS read-only**: `streams.py` hiện poll `latest_frame` mỗi `0.5s`, không thấy con trỏ/vùng thao tác của agent, không có thanh điều hướng, không tạm dừng/tiếp quản được khi gặp CAPTCHA/2FA hoặc debug trực quan.
5. **Giao diện v1 nặng điều hướng ngang**: Layout top-bar + 8 tab ngang và bảng màu cũ tạo nhiều khối khung lồng nhau, chưa tối ưu cho thao tác dày đặc (chat + live browser inspector + editor) như phong cách tối giản của OpenCode Desktop.

## Quyết định

### 1. Tách 3 khái niệm: Provider Catalog — Wire Driver — Workspace Connection
Thay vì tiếp tục mở rộng một `StrEnum` cứng cho từng route, tách cấu trúc model layer thành 3 tầng bền vững:

- **Wire Driver (`WireProtocol`)**: Chỉ gồm 4 giao thức mạng chuẩn, bất biến (triển khai trên HTTPX async, không kéo SDK hãng để giữ trọn retry/redaction/network-guard/ledger):
  1. `openai_chat` (`/chat/completions` — dùng chung cho OpenCode Go, OpenAI, DeepSeek, OpenRouter, Command Code Chat, và BYOK OpenAI-compatible).
  2. `google_gemini` (Gemini `generateContent` REST API với `x-goog-api-key` — dùng cho Google Gemini LLM và Gemini Decision).
  3. `anthropic_messages` (`/v1/messages` — hỗ trợ cho BYOK Anthropic-compatible).
  4. `systemone` (`/systemone` — dùng cho OpenCode Zen Jev, Command Code System One, Jev Direct, và BYOK System One-compatible).
- **Provider Catalog (Built-in + Custom BYOK)**: Registry khai báo bằng dữ liệu (metadata, default base URL, supported roles `llm`/`decision`, wire driver, auth header, default models, capability flags). Thêm provider mới chỉ cần khai báo spec, không rải điều kiện `if/else` khắp codebase.
- **Workspace Provider Connection (`provider_connections` trong DB)**: Thực thể bền vững gắn với workspace, lưu `provider_id`, `role_capabilities`, `base_url`, `custom_headers`, `credential_ref` (AES-GCM envelope), danh sách model khả dụng và `capabilities_receipt`.

Giữ tương thích ngược 100%: 4 `ProviderRoute` cũ vẫn hoạt động cho manifests, receipts và ledger cũ; kết nối mới ghi đủ `provider_id`, `driver`, `connection_id` và `decision_mode` vào `ModelCallRecord`.

### 2. Decision Model: Phân tách rõ `native_systemone` và `structured_llm`
- Các provider hỗ trợ `/systemone` (`opencode_zen`, `commandcode_systemone`, `jev_direct`, BYOK `systemone`) chạy trực tiếp qua `SystemOneAdapter` với `decision_mode = "native_systemone"`.
- Các provider không có `/systemone` (`google_gemini_decision`, `openrouter_decision`, BYOK `openai_chat`) chạy qua một **`StructuredDecisionAdapter`** duy nhất implement `DecisionModelPort`: biên dịch `ChoiceQuestion`/`NoulQuestion`/`ScoreQuestion` sang JSON Schema nghiêm ngặt, chuẩn hoá phân phối xác suất/score, fail-closed khi output sai schema hoặc ngoài `criteria`, và gắn `decision_mode = "structured_llm"`.
- **Ràng buộc nghiên cứu (RQ1–RQ3 & Calibration)**: Profile calibration và experiment manifest bắt buộc kiểm tra khớp cả `provider_id`, `model`, và `decision_mode`. Không trộn dữ liệu `structured_llm` với `native_systemone`.

### 3. Ghép cặp độc lập (Decoupled Routing)
- Mỗi Workspace lưu `default_llm_binding` (`connection_id`, `model_id`) và `default_decision_binding` (`connection_id`, `model_id`) hoàn toàn độc lập; có thể override theo từng Agent Profile, phiên Chat hoặc Run.
- CLI/local vẫn hỗ trợ tự động tổng hợp connection từ biến môi trường (`.env`) khi DB chưa có cấu hình qua UI.

### 4. Nền tảng Agent Chat 7 trụ cột (học từ `opencode/packages/core`)
Chat được xây dựng thành một **Agent Runtime đầy đủ** trong `agentqa.platform.chat`, dùng chung `GenerativeModelPort`, `CallLedgerPort`, `RunCoordinator`, `AuthoringService`, `VerificationPort`, `ArtifactPort` và RBAC của workspace, gồm 7 trụ cột thống nhất:

1. **Tools + Output Spill**: 3 nhóm QA built-in (Read/Analyze, Interactive Authoring, Live Execution) + tự động cắt gọn output lớn (DOM/log) và đẩy bản đầy đủ vào `ArtifactStore` kèm reference để không làm nổ context.
2. **Skills (QA Playbooks — Progressive Loading)**: Built-in QA skills + Workspace Custom Skills (định dạng `SKILL.md` với YAML frontmatter `name`, `description`, `allowed_tools`, `body`). Chỉ đưa danh mục tóm tắt vào system prompt; tải nội dung chi tiết qua tool `load_skill` hoặc `@skill:<name>` khi cần.
3. **Context Engine & Auto-Compaction**: 4 lớp ngữ cảnh (Workspace Instructions, Pinned/Mentioned Refs `@case/@req/@suite/@run/@source/@skill`, Đính kèm ảnh/log/HAR, và Lịch sử hội thoại có **Context Window Meter** + tự động nén lịch sử `/compact` ở ngưỡng ~80% mà vẫn giữ nguyên run IDs, verdicts, diffs và pinned context).
4. **Agent Profiles**: Mở rộng từ `Plan` / `Build` thành hệ thống profile cấu hình được (built-in: `Build`, `Plan`, `Triage`, `Author` + Custom Profiles của workspace gồm system prompt, tập tool/skill, permission preset và default model).
5. **Permissions Matrix**: Luật phân quyền chi tiết `allow` / `ask` / `deny` theo nhóm tool hoặc tên tool cụ thể (cấp Workspace + override cấp Session, hỗ trợ *"Cho phép 1 lần"* và *"Luôn cho phép trong phiên"*).
6. **MCP Client (External Tools)**: Kết nối MCP servers (Streamable HTTP / SSE) cấp Workspace, bắt buộc đi qua **SSRF/egress guard** và **Permissions Matrix**, giúp AgentQA tích hợp Jira, GitHub Issues, Linear, Swagger/OpenAPI… mà không hardcode.
7. **Custom Slash Commands**: Cho phép Workspace định nghĩa macro prompt có tham số (ví dụ `/smoke <url>`, `/triage <run_id>`) bên cạnh các lệnh hệ thống (`/plan`, `/build`, `/compact`, `/run`, `/clear`).

- **Bất biến ADR-0002 không đổi**: Chat và các Agent Profile không bao giờ tự kết luận Pass/Fail cho ứng dụng mục tiêu; mọi kết luận kiểm thử phát sinh từ chat đều phải đi qua `RunCoordinator` + `Verify` với bằng chứng độc lập.

### 5. In-App Live Browser Viewport (CDP Screencast + Action Overlay + Human Takeover)
Nâng cấp kênh xem trình duyệt hiện có thành một **Live Browser Viewport tương tác hai chiều** ngay trong app, vẫn giữ nguyên kiến trúc cô lập tiến trình Browser Supervisor (ADR-0001):

- **CDP Screencast (`Page.startScreencast`)**: Thay polling PNG 0.5s bằng luồng JPEG/WebP mượt 10–15 FPS có backpressure ack, vẫn chạy qua lớp **pixel masking** cho trường mật khẩu/secret trước khi phát qua WebSocket.
- **Visual Action Overlay**: Truyền đồng bộ metadata (`url`, `title`, `tabs`, `action_overlay` gồm tọa độ con trỏ, bounding box phần tử mục tiêu, loại thao tác và trạng thái healing/assert) để vẽ trực tiếp lớp overlay trên canvas UI.
- **Human Takeover & Element Picker**: Hỗ trợ `Pause` / `Resume` / `Take Control` (chuyển tiếp sự kiện chuột, bàn phím, điều hướng URL qua WebSocket → Supervisor → Playwright/CDP) và **Element Picker** (chấm phần tử trực tiếp trên trình duyệt trong app để trích `TargetDescriptor` đưa vào Chat hoặc Case Editor).
- **Bất biến kiểm chứng & nghiên cứu**: Mọi lượt can thiệp tay ghi sự kiện `human_intervention` vào `RunEvent` (đánh dấu `tainted_by_human = true` trên báo cáo) và bị **khoá read-only** tuyệt đối trong các phiên Research RQ1–RQ3.

### 6. Giao diện v2 theo ngôn ngữ thiết kế OpenCode Desktop
- Giữ nguyên stack `apps/web` (React 19, TypeScript, Vite, TanStack Router/Query, Radix UI, Monaco Editor, CSS Tokens) để bảo toàn toàn bộ typed client, schema parity và test suite.
- Chuyển đổi toàn diện Design System (`tokens.css` + `styles.css`) sang hệ màu trung tính phân lớp của OpenCode v2 (`grey-50..1200`, `bg-base / bg-deep / bg-layer-01..03`, hairline alpha borders, Inter + Mono, đầy đủ Dark/Light/High Contrast) và Shell kiểu OpenCode Desktop:
  - Collapsible Left Sidebar (Workspace switcher, `+ Chat mới`, danh sách phiên Chat, nhóm điều hướng QA gọn, trạng thái Providers & MCP ở đáy).
  - Titlebar `44px` tích hợp Command Palette (`Cmd/Ctrl+K`) và nút bật/tắt **Right Inspector Panel** (tab `Live Browser`, `Context & Skills`, `Evidence / Diff`).
  - Chat là màn hình trung tâm mặc định khi mở workspace; các màn hình QA hiện có được tinh gọn về cùng ngôn ngữ thị giác.

## Các phương án đã cân nhắc

1. **Tiếp tục thêm từng enum vào `ProviderRoute` và ghép cặp cứng trong `MODEL_PAIRS`**: Bùng nổ tổ hợp `M × N`, không hỗ trợ BYOK. → **Loại**.
2. **Dùng SDK riêng của từng hãng (`openai`, `google-genai`, `anthropic`)**: Khó kiểm soát thống nhất retry/network-guard/redaction/ledger. → **Loại; chọn HTTPX async + 4 Wire Drivers**.
3. **Nhồi toàn bộ Skills/History vào system prompt không có progressive loading và compaction**: Tốn token, nhanh chạm giới hạn context ở phiên debug dài. → **Loại; bắt buộc dùng Progressive Loading + Auto-Compaction + Tool Output Spill**.
4. **Hỗ trợ MCP stdio (chạy subprocess tùy ý từ UI)**: Rủi ro bảo mật nghiêm trọng trong shared/multi-tenant mode. → **Loại ở bản v2.0; chỉ hỗ trợ remote MCP (Streamable HTTP / SSE) đi qua SSRF/egress guard và Permissions Matrix**.
5. **Nhúng trực tiếp website mục tiêu bằng `<iframe>` trong web app**: Bị chặn bởi `X-Frame-Options`/`CSP frame-ancestors`, không giữ được cookie/session của Playwright và phá vỡ network egress isolation. → **Loại; chọn CDP Screencast + WebSocket Input Forwarding qua Browser Supervisor**.
6. **Cho Chat gọi Playwright trực tiếp bỏ qua `RunCoordinator`**: Phá vỡ isolation (ADR-0001) và kiểm chứng độc lập (ADR-0002). → **Loại**.

## Hệ quả

- Thay thế **Quyết định D-05** trong `AGENTS.md` và spec v1 (mở rộng chính thức sang multi-provider + BYOK + Agent Runtime + Live Browser Viewport).
- Cần 2 migration DB mới (`0015_provider_connections.py`, `0016_agent_runtime_and_chat.py`) với RLS đầy đủ theo `workspace_id`.
- Cần regen JSON Schemas + OpenAPI + TypeScript typed client (`export_schemas.py` và `generate:client`).
- Bộ UI E2E và Vitest hiện có được cập nhật selector/layout đồng bộ để CI luôn xanh, bổ sung E2E cho Provider Connect, BYOK, Skills/Context/Permissions, Chat Live Run và In-App Live Browser Viewport.

## Phụ lục quyết định Session 1 — model pin và provenance

Từ Session 1, cấu hình mới chính thức dùng OpenCode Go cho cả hai tuyến `deepseek-v4.1-flash` (DeepSeek V4.1 Flash, LLM Agent) và `gemini-decision-2` (Gemini Decision 2, Decision–LLM Cascade). ADR này không thay đổi các receipt và manifest lịch sử. `jev_cascade` vẫn là alias tương thích khi đọc dữ liệu cũ.

Mọi route phải ghi provider, model thực dùng, decision mode, session, usage/token, số gọi, cache, latency, chi phí hoặc missingness, budget, threshold và claim. Model không đúng pin bị từ chối bằng lỗi có cấu trúc. Research lock của RQ1–RQ3 vẫn khóa human intervention. Đây là quyết định cho G0–G2, chưa phải kết luận conformance live hay kết quả đánh giá độc lập.
