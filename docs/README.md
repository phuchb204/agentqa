# Tài liệu nền AgentQA

Đọc theo thứ tự:

| Tài liệu | Vai trò |
|---|---|
| [product-brief.md](product-brief.md) | Bài toán, hướng sản phẩm, trải nghiệm và các quyết định đã chốt |
| [research-questions.md](research-questions.md) | Ba RQ bắt buộc, nguyên tắc đối chứng và dữ liệu cần đo |
| [references.md](references.md) | Nguồn tham khảo để xây spec và phương pháp đánh giá |
| [research/design-evidence.md](research/design-evidence.md) | Dữ kiện đã xác minh, quyết định suy ra và những kiểm tra tích hợp cần thực hiện |
| [specs/product-spec.md](specs/product-spec.md) | Spec sản phẩm v1: 51 yêu cầu chức năng, 12 yêu cầu phi chức năng và 24 tình huống nghiệm thu |
| [specs/workspace-v2-spec.md](specs/workspace-v2-spec.md) | Spec Workspace v2: Multi-Provider BYOK, Agent Runtime & Chat, Skills/MCP/Instructions/Permissions, UI v2, In-App Live Browser Viewport và 21 tiêu chí `V2-AC-01`..`V2-AC-21` |
| [architecture.md](architecture.md) | Topology, công nghệ, năm lớp, dependency rules, deployment và invariants |
| [design/contracts-and-dsl.md](design/contracts-and-dsl.md) | Data models, Case DSL, ports, validation và version/digest |
| [design/execution-and-models.md](design/execution-and-models.md) | Browser supervision, engine/replay, observation, policy và model adapters |
| [design/verification-and-healing.md](design/verification-and-healing.md) | Target identity, recovery, evidence, evaluators, verdict và gate |
| [design/platform-and-storage.md](design/platform-and-storage.md) | Database/queue, locks/leases/events, fixtures, artifacts, scheduling và backup |
| [design/api-and-security.md](design/api-and-security.md) | HTTP/SSE/WS, auth/roles, secret grants, network và CLI/CI |
| [design/web-experience.md](design/web-experience.md) | Navigation, editor/live/compare/experiments và UI states |
| [design/experiments-and-evaluation.md](design/experiments-and-evaluation.md) | Benchmark/mutation/oracle, calibration và pipeline RQ1–RQ3 |
| [design/acceptance-mapping.md](design/acceptance-mapping.md) | Truy vết toàn bộ FR/NFR/AC vào thành phần và phương pháp nghiệm thu |
| [adr/0001-modules-and-durable-control-plane.md](adr/0001-modules-and-durable-control-plane.md) | Quyết định topology, năm lớp và nguồn dữ liệu nhất quán |
| [adr/0002-action-receipts-and-independent-evidence.md](adr/0002-action-receipts-and-independent-evidence.md) | Quyết định journal, unknown effects và kiểm chứng độc lập |
| [adr/0004-multi-provider-byok-chat-and-ui-v2.md](adr/0004-multi-provider-byok-chat-and-ui-v2.md) | Quyết định Multi-Provider BYOK, Agent Runtime, Skills/MCP/Permissions, Chat-First UI và In-App Live Browser Viewport |
| [plans/rebuild-plan.md](plans/rebuild-plan.md) | Master implementation plan: 32 task (Gói 01–09), dependency DAG, G0–G8, commands và done/evidence rules |
| [plans/acceptance-plan.md](plans/acceptance-plan.md) | Truy vết 51 FR, 12 NFR, 24 AC vào task và test boundaries |
| [plans/agent-completion-authoring.md](plans/agent-completion-authoring.md) | Gắn nguồn cho đề xuất ca, xử lý bước chờ và xác định thời điểm kết thúc ca tuần tự |
| [plans/10-workspace-v2-plan.md](plans/10-workspace-v2-plan.md) | Kế hoạch triển khai Gói 10 (Wave 10A–10D, P33–P46) và truy vết `V2-AC-01`..`V2-AC-21` |
| [runbooks/model-conformance.md](runbooks/model-conformance.md) | Runbook conformance hai route model: offline validate và live probe/receipts |
| [dependencies.md](dependencies.md) | Inventory dependency của gói 01, lý do chọn và phiên bản đã pin |

## Gói triển khai

| Gói plan | Phạm vi |
|---|---|
| [01-foundation](plans/01-foundation.md) | Runtime/lockfiles/CI, Contracts/DSL và schema/client generation |
| [02-data-and-trust](plans/02-data-and-trust.md) | PostgreSQL/RLS, identity/secrets, revisions/events/ledger/artifacts |
| [03-first-browser-run](plans/03-first-browser-run.md) | Fixture app, browser sandbox/supervisor, Verify và strict replay qua API |
| [04-models-and-observation](plans/04-models-and-observation.md) | Hai model adapters, observation, agent/cascade và native conformance |
| [05-authoring-and-web](plans/05-authoring-and-web.md) | Sources/proposals/exploration, editor và live/detail/compare |
| [06-healing-and-complete-engine](plans/06-healing-and-complete-engine.md) | Healing/refusal, action/evaluator matrix, cache/diagnostics/reports |
| [07-platform-and-operations](plans/07-platform-and-operations.md) | Suites/lịch, shared controls, CLI/CI và deployment/backup/retention |
| [08-research](plans/08-research.md) | Ba apps/oracle, mutations/scoring, calibration/statistics và RQ UI/export |
| [09-release](plans/09-release.md) | Fault/security/OS/workload nghiệm thu và demo/release tái lập |
| [10-workspace-v2](plans/10-workspace-v2-plan.md) | Multi-Provider BYOK, Agent Runtime & Chat, Skills/MCP/Instructions/Permissions, Chat-First UI v2 và In-App Live Browser Viewport (`P33`–`P46`) |

## Trạng thái triển khai

Spec và bộ thiết kế hệ thống 1.0 là cơ sở cho Gói 01–09 (`P01`–`P32`), đã triển khai đầy đủ và nghiệm thu offline với `tools/run_acceptance.py --models fake` (36/36), `tools/run_fault_matrix.py --models fake` (24/24), `tools/run_workloads.py` (W1–W6), `tools/run_ui_e2e.py` (7/7 kịch bản gồm `v2_full`) và `tools/check_release.py --check`. Bộ thực nghiệm live hoàn chỉnh (Calibration + RQ1 180 slot + RQ2 272 slot + RQ3 225 slot = 677 slot) chạy trên cùng một cặp mô hình đã xác minh conformance (`opencode_go:deepseek-v4.1-flash` và `google_gemini_decision:gemini-decision-1`) nằm tại `artifacts/calibration/final-*.json` và `artifacts/research/{rq1,rq2,rq3}-final/`, đều vượt qua kiểm tra `recompute` offline không sai lệch.

Gói 10 (`P33`–`P46`, theo `docs/specs/workspace-v2-spec.md` và `docs/adr/0004-multi-provider-byok-chat-and-ui-v2.md`) đã triển khai hoàn chỉnh 4 sóng:
- **Wave 10A (`P33`–`P35`)**: Multi-Provider BYOK (`ProviderRegistry`, 6 adapter `openai_compatible`/`anthropic`/`google_gemini`/`opencode_go`/`opencode_zen`/`ollama`), cấu hình kết nối provider mã hóa envelope trong `SecretService`, phân công vai trò (`chat`/`authoring`/`execution_llm`/`execution_jev`/`healing`/`compaction`), kiểm tra kết nối offline/fake và test canary.
- **Wave 10B (`P36`–`P38`)**: Agent Runtime & Chat (`plan` read-only vs `build` mutate-via-proposal, tool registry, context compaction `/compact`, persistence `chat_sessions`/`chat_messages`/`chat_tool_calls`, SSE streaming), cùng hệ sinh thái `workspace_skills` (`@skill`), `workspace_instructions`, `workspace_permissions` (`allow`/`ask`/`deny` + approval flow) và `workspace_mcp_servers` (MCP stdio/HTTP client, SSRF/egress guard, tool discovery).
- **Wave 10C (`P39`–`P43`)**: Giao diện Web v2 dạng 3 cột (Sidebar + Main Chat/Editor + Right Inspector, command palette `Ctrl/Cmd+K`, theme Light/Dark), Chat Workspace với `Plan/Build` switcher, `@skill`/`@case`/`@req` autocomplete, tool timeline, inline Diff Proposal & approval card, trang Settings v2 (Providers & Models, Skills, Instructions, Permissions, MCP Servers).
- **Wave 10D (`P44`–`P46`)**: In-App Live Browser Viewport với CDP `Page.startScreencast` (backpressure ack + pixel masking), đồng bộ `action_overlay` (`targeting/acting/healing/passed/failed`), WebSocket 2 chiều (`pause`/`resume`/`step`/`take_control`/`release_control`, input chuột/phím/URL kiểm tra `Permission.RUN_CONTROL`, Element Picker trả `TargetDescriptor`), ghi nhận `RunEvent(type="human_intervention")` (`tainted_by_human=true`), khóa cứng trên Research runs (`RQ1`–`RQ3`), bộ component `apps/web/src/features/browser/` dùng chung cho Inspector `Live Browser` và `LiveRunPage`, kịch bản UI E2E toàn trình `v2_full` và mở rộng `test_canary_scan.py`.

Tài liệu hoặc code-ready không thay bằng chứng behavior/capability đã được kiểm thực.

## Quy ước tài liệu

- Nội dung tiếng Việt; tên file tiếng Anh, không dấu.
- Phân biệt trạng thái yêu cầu, đề xuất, đã chốt và đã triển khai.
- Spec/thiết kế mới ghi ngày, trạng thái và phạm vi ảnh hưởng.
- Ghi rõ nguồn của kết luận và số liệu; đánh dấu giả thuyết cần kiểm chứng.
- Tài liệu nền này là nguồn yêu cầu cho lần thiết kế mới. Tài liệu phiên bản trước nằm trong bản sao lưu ngoài workspace.

- [Từ website đến kết quả kiểm thử](plans/site-to-run.md)
