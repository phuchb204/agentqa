# 22/12 · CẤP TỐC ĐÀO SÂU CODE VÀ UML

**Hoàng Bảo Phúc · AgentQA · Trang 1/4 — UC-02: Worker và dữ liệu [A]**

**Cách học:** Ôn 10 phút bản 21/12. Sau đó mỗi trang ở bản này 35–45 phút. Mở repo theo tên file/hàm, tự giải thích các dòng code và ghi lại câu khó từ buổi phản biện thử để luyện lại.

## 1. Code đường chạy thực tế

`src/agentqa/platform/api/runs.py:submit_run()` kiểm quyền → gọi `RunService.submit()` (`platform/runs/service.py`) → tạo snapshot/job trong transaction → HTTP 202. Không bấm chạy hai lần với hai khóa khác nếu chưa rõ tình trạng. Ở endpoint web `submit_run()` hiện đặt observation Semantic; ba modality RQ1 được chọn từ manifest qua pipeline riêng.

`src/agentqa/platform/runs/worker.py:run_once()` (đoạn trích chính, lược kiểm lỗi và control):

```python
claim = await self.queue.claim(self.worker_id)
if claim is None:
    return None
spec = await self._load(claim.execution_id)
outcome = await self.coordinator.execute(spec)
await self._finalize(spec, outcome)
await self.queue.release(claim.lease_id, ...)
```

`claim` = lấy job có lease; None = không nhận được việc, không tạo verdict. `_load` đọc snapshot, revision, môi trường, attempt, parameters thành `ExecutionSpec`. `execute` đi qua RemoteCoordinator/SupervisorServer. `_finalize` ghi trạng thái/kết quả. `release` giải phóng quyền giữ việc. Lỗi dữ liệu/job → ghi lỗi hoặc quarantine. `JobQueue.claim()` dùng transaction, row lock `FOR UPDATE SKIP LOCKED`, trạng thái queued và kiểm tài nguyên.

| Dữ liệu | Dùng để làm gì |
|---|---|
| runs → executions → attempts | Một lượt có nhiều đơn vị thực thi, mỗi đơn vị có các lần thử. |
| run_snapshots | Đầu vào và digest để truy vết. |
| jobs + worker_leases | Công việc và quyền giữ job có hạn. |
| run_events + receipts + assertion_results | Dấu vết, kết quả lệnh và kết quả kiểm chứng. |

## 2. Đọc Hình 3.7/3.8, báo cáo trang 28–29

45 bước trong phiên bản UML cuối: **1–2** Lifespan mở worker; **3–10** UI gửi ca và nhận 202; **11–16** poll, claim hoặc None; **17–21** load spec, remote/supervisor; **22–27** AgentRunner/RunBundle; **28–38** gate, outcome, finalize/release; **39–45** đọc chi tiết. `loop` là lặp; `alt` là các nhánh; `opt` là điều kiện Agent. Association nét liền cho tham chiếu worker có queue/coordinator (đích 1), dependency nét đứt là dùng phương thức/DTO. Các API trong UML là nhóm hàm cùng trách nhiệm.

**Hỏi khó:** Worker mất mạng sau khi click tạo việc? Command receipt, scene_version, fence epoch và postcondition/probe hỗ trợ xử lý unknown; không tự retry tạo việc vì website có thể đã ghi. Lease/DB bảo vệ ownership nội bộ, không rollback website ngoài.

# 22/12 · Thuật toán Agent và Verify [A]

**Trang 2/4 — Học thuật toán bằng một vòng lặp, một ca Taskboard.**

`agent/planning/runner.py:AgentRunner.run()` có vòng lặp `max_steps`: `observe()` → `policy.propose(observation, plan, history)` → kiểm candidate hợp lệ, value/target → `dispatch(action, scene_version)` → ghi history/step/receipt → `_collect_checkpoints()`. Stop, need context, guard rejection, lỗi lặp, hết budget đều có nhánh riêng. `RunCoordinator.execute()` chọn `run_agent_bundle` hoặc `ReplayRunner`, sau đó `evaluate_completion`, `reduce_verdict`, `evaluate_gate`.

## 3. Hybrid

`agent/observation/hybrid.py:HybridPolicy._triggers()` và `decide()`:

| Trigger thực tế | Ví dụ |
|---|---|
| `STRUCTURED_NEED_CONTEXT` | Policy trước cần ngữ cảnh bổ sung. |
| `VISUAL_REF` | Target có tham chiếu visual. |
| `VISUAL_TARGET` | Canvas, SVG, img phù hợp với mục tiêu/khó có nhãn. |
| `AMBIGUOUS_CANDIDATES` | Trùng role/tên/entity trong scope đã lọc. |

Không trigger → semantic. Có trigger → xét capability ảnh, xây marked screenshot, ghép payload ngữ nghĩa + ảnh khi được phép. `platform/runs/composition.py:observe()` thu ảnh và thực hiện ghép. `vision.py` tạo marker map m* → c*. Candidate khác scene phải kiểm tra lại. Vision-first đưa dữ liệu vision vào model và giữ thông tin grounding bên trong.

## 4. LLM và Cascade

`agent/policies/llm.py:LLMPolicy.propose()` xây input (goal, observation, history, schema), gọi generate, parse JSON, repair có giới hạn khi sai. `cascade.py:JevCascadePolicy.propose()` enumerate cặp action-target, Choice chọn cặp, Noul đo tín hiệu hoàn thành, Score phục vụ đánh giá theo mức. Kiểm ngưỡng mặc định confidence ≥0,6; p_max ≥0,5; margin ≥0,2; progress STOP 0,9. Profile có `max_steps=24`, `stuck_after=3`. Ví dụ p1=0,65, p2=0,25, none=0,1 → margin=0,40. Thiếu căn cứ fallback LLM nếu được phép, ghi degraded/escalated, hoặc từ chối.

## 5. Verify bằng code

`verify/evaluators/entities.py` kiểm `count == expected`; case thật `benchmarks/public/cases/taskboard/login_create_item.yaml` có `item_exists_once`, expected 1, required nodes add_item/result. `verify/completion.py` kiểm proof. `verdict.py:reduce_verdict` phân biệt pass/fail/inconclusive và evidence. `gate.py:evaluate_gate` nhận profile, verdict, context. Strict từ chối healing; degraded/provisional hoặc thiếu bằng chứng có thể bị từ chối dù verdict pass. Oracle dùng ground truth riêng trong nghiên cứu.

**Hỏi tiếp:** Nếu AI báo stop nhưng chưa có assertion? Chỉ là đề xuất dừng; Verify xét proof và assertion bắt buộc. Nếu lỗi hoặc thiếu proof, có thể Inconclusive. Nếu RQ1 đổi cả policy/chế độ quan sát thì khó tách hiệu ứng; do đó cả 3 arm giữ LLM.

# 22/12 · UC-04: Model, quyền và biểu đồ [A/B]

**Trang 3/4 — Tập theo hai luồng lưu cấu hình và dùng cấu hình.**

```text
ProvidersPage → ProviderApi → ProviderService
                             → CredentialService → DB
                                       ↓
WorkspaceModelBinding → ProviderResolver → Driver/Adapter → Model

SkillsManager / ProfilesManager / PermissionsMatrix
                 → AgentRuntimeApi → AgentRuntimeRepository
                      Lúc gọi tool → PermissionEvaluator
```

**Code cần chỉ:** `platform/providers/service.py:create_connection()` tạo connection_id, credential_ref, lưu envelope và metadata. `set_bindings()` tìm connection trong workspace, kiểm trạng thái và role, chọn model/default. `providers/resolver.py:resolve_llm/resolve_decision()` xét connection override → workspace binding → env fallback phù hợp. `models/factory.py` dựng adapter; `structured_decision.py` compile schema Choice/Noul/Score, kiểm selected thuộc criteria, kiểu và normalize probabilities.

`native_systemone` dùng decision có kiểu native; `structured_llm` dùng LLM sinh JSON rồi chuẩn hóa. Cùng interface nhưng khác nguồn quyết định, research pin mode/provider/model. Mô hình và mật mã là công nghệ dùng có sẵn.

## 6. Quyền tool — logic thực tế

`platform/chat/permissions.py:PermissionEvaluator.evaluate()`:

1. Plan + risk khác READ → DENY, kể cả workspace đã allow.
2. Built-in tool bị loại bởi allowed_tools có hiệu lực → DENY.
3. Xét **session → profile → workspace**. Trong scope ưu tiên tên cụ thể/wildcard phù hợp/nhóm risk.
4. Mặc định READ allow, WRITE/EXECUTE/EXTERNAL ask; MCP ask.

ASK tạo approval qua ChatOrchestrator; sau khi duyệt mới gọi tool theo quy tắc. Skill = playbook tải theo nhu cầu, Instructions = chỉ dẫn workspace. Context compaction giữ run ID/verdict/diff/pin; spill đưa output lớn vào artifact ref. MCP tích hợp tool ngoài qua HTTP/SSE và quyền/URL guard; custom slash command là macro prompt theo tham số.

## 7. Hình 3.11/3.12, báo cáo trang 33–34

42 bước: **1–10** tạo connection + mã hóa key; **11–18** lưu model binding; **19–26** tạo skill; **27–34** tạo profile; **35–42** lưu rule quyền. ProviderService có `_credentials` (1 CredentialService); binding có tối đa hai connection ref cho hai role. `create_envelope(session, ws, ref, secret, actor)` trả `CredentialVersion`; `set_bindings` trả `WorkspaceModelBinding`; `create_skill`, `create_profile`, `upsert_settings` trả SkillSpec, AgentProfileSpec, WorkspaceAgentSettings tương ứng.

**Hỏi bảo mật:** API key cần lấy lại khi gọi provider, nên envelope AES-GCM mã hóa key bằng data key; master key mã hóa data key. AAD gắn workspace/id/version; trả key_hint/ref cho UI, rotate tạo version và revoke grant cũ. URL guard bảo vệ SSRF/DNS. AES-GCM dùng thư viện `cryptography`, không tự xây thuật toán mật mã.

# 22/12 · RQ1 và câu hỏi khó [A]

**Trang 4/4 — Tập giải thích logic thống kê, đọc dữ liệu bất lợi.**

Manifest pin LLM `opencode_go:deepseek-v4.1-flash` và Decision `google_gemini_decision:gemini-decision-1` mode native_systemone; RQ1 thực thi cả ba arm cùng LLM, strict gate. Cùng ca, mục tiêu, dữ liệu và oracle, local cache bypass, provider cache ghi nhận. Research lock chặn can thiệp tay.

| Hybrid so Vision-first | Số liệu |
|---|---|
| Oracle (60/arm) | 26 vs 21; chênh +8,3 điểm % |
| Call ảnh / tổng call | 43/543 vs 295/552; giảm call ảnh 85,4% |
| Slot từng dùng ảnh | 18/60 vs 60/60 |
| Input tokens | 1.097.703 vs 1.119.478 (~1,9% giảm) |
| Thời gian/chi phí | 36,06 vs 42,43s; $0,4184 vs $0,4426 |
| Các cặp (H,V) | Cả đạt 17; cả chưa đạt 30; chỉ H 9; chỉ V 4 |

**Ghép cặp:** cùng ca và lần lặp → d=H−V, thu 60 cặp trong 12 cụm ca. Ròng (9−4)/60=+8,3 điểm phần trăm. `platform/statistics/paired.py:paired_bootstrap()` lấy mẫu lại 12 cụm 10.000 lần, tính mean và quantile để lấy KTC 95%. `platform/experiments/analysis.py` xét `lower >= -margin`; -3,3 ≥ -5 nên non-inferior. KTC [-3,3,+20,0] có 0; p hai phía 0,3125; chưa đủ bằng chứng superiority. Bootstrap/NumPy là phương pháp/thư viện tham khảo.

**Hỏi 1: Tại sao số call ảnh giảm mạnh nhưng phí ít?** Tổng call giảm 9, chi phí còn phụ thuộc token input/output, cache, bảng giá. Cost ghi pinned list price; không đồng nhất với hóa đơn thực tế.

**Hỏi 2: RQ1 có dùng Jev cascade không?** Ba arm đều policy LLM để cô lập observation. Cascade là chiều so sánh policy khác. RQ2 272 slot; RQ3 225; tổng 677 slot.

**Hỏi 3: Semantic 28/60 hơn Hybrid?** So sánh với Semantic là thăm dò. Canvasdesk hotspot không nhãn H 4/5, V 5/5, S 2/5. H và V Shopflow 0/20 là giới hạn thực tế. Chênh non-inferiority xét H–V, không tuyên bố Hybrid tốt nhất.

**Hỏi 4: Chứng minh số không bịa như thế nào?** Manifest, slots.jsonl, metrics.json, integrity và recompute offline trong `do_an_agentqa/WORK/research_evidence_final/rq1-final`. Đã tính lại khớp bundle; tái chạy model live là phép đo khác. Calibration 6 họ, 0 sai quan sát nhưng cận 0,393 và provisional.

**Các test nhớ 3 cái:** `tests/api/test_runs.py` (202, idempotency), `tests/agent/test_hybrid_escalation.py` (có/không trigger), `tests/platform/test_skills_profiles_permissions.py` (Plan hard block/ưu tiên quyền). Tests fake tách khỏi 180 slot live. Tối nay luyện vẽ Hình 3.8, 3.12 và trả lời Q85–Q96 trong giáo trình đầy đủ nếu còn thời gian.
