# PHỤ LỤC A. BẢNG ĐỐI CHIẾU SƠ ĐỒ TUẦN TỰ VÀ BIỂU ĐỒ LỚP

Để bảo đảm tính nhất quán giữa thiết kế tĩnh và thiết kế động, phụ lục này đối chiếu từng sơ đồ tuần tự trong Chương 3 với biểu đồ lớp tương ứng. Mỗi thông điệp trong sơ đồ tuần tự đều tương ứng với một phương thức đã khai báo trong biểu đồ lớp; mỗi đường sống (lifeline) đều tương ứng với một lớp, interface hoặc hệ thống ngoài đã khai báo, với ký hiệu loại `<<class>>`, `<<interface>>` và `<<external system>>`. Tác nhân người dùng được thể hiện riêng và không được xem là lớp.

## A.1. Đối chiếu Hình 3.4 với Hình 3.3

[[TABLE]]
| Thông điệp | Lớp/interface | Phương thức trong BD lớp |
|---|---|---|
| `submit_run(spec)` | RunService | `submit_run(spec) : RunId` |
| `claim_next()` | RunWorker | `claim_next() : Job` |
| `run_case(case, policy, verifier)` | AgentRunner | `run_case(case, policy, verifier) : RunTrace` |
| `observe(mode)` | Observation | `observe(mode) : ObservationSnapshot` |
| `readObservation(mode)` | BrowserReadPort | `readObservation(mode) : ObservationSnapshot` |
| `decide(goal, snapshot, history)` | Policy | `decide(goal, snapshot, history) : PolicyResult` |
| `execute(action)` | Executor | `execute(action) : StepResult` |
| `dispatch(action)` | BrowserActionPort | `dispatch(action) : ActionOutcome` |
| `record_step(step)` (tự gọi) | AgentRunner | `record_step(step)` |
| `evaluate(checkpoint)` | Verifier | `evaluate(checkpoint) : Verdict` |
| `readEvidence()` | BrowserReadPort | `readEvidence() : Evidence` |
| `apply(verdict, healing)` | Gate | `apply(verdict, healing) : GateDecision` |
| `save(trace)` | TraceStore | `save(trace) : Path` |
| `get_state(run_id)` | RunService | `get_state(run_id) : RunState` |
[[/TABLE]]

## A.2. Đối chiếu Hình 3.5 với Hình 3.3

[[TABLE]]
| Thông điệp | Lớp/interface | Phương thức trong BD lớp |
|---|---|---|
| `decide(goal, snapshot, history)` | JevCascadePolicy | `decide(goal, snapshot, history) : PolicyResult` |
| `decide(questions)` | DecisionModelPort | `decide(questions) : DecisionResult` |
| `generate(request)` | GenerativeModelPort | `generate(request) : GeneratedText` |
[[/TABLE]]

## A.3. Đối chiếu Hình 3.6 với Hình 3.3

[[TABLE]]
| Thông điệp | Lớp/interface | Phương thức trong BD lớp |
|---|---|---|
| `evaluate(checkpoint)` | Verifier | `evaluate(checkpoint) : Verdict` |
| `readEvidence()` | BrowserReadPort | `readEvidence() : Evidence` |
| `apply(verdict, healing)` | Gate | `apply(verdict, healing) : GateDecision` |
[[/TABLE]]

## A.4. Đối chiếu Hình 3.8 với Hình 3.3

[[TABLE]]
| Thông điệp | Lớp/interface | Phương thức trong BD lớp |
|---|---|---|
| `execute(manifest)` | ExperimentRunner | `execute(manifest) : Bundle` |
| `generate(app, spec)` | MutationGenerator | `generate(app, spec) : Variant` |
| `deploy(variant)` | BenchmarkApp | `deploy(variant)` |
| `reset()` | BenchmarkApp | `reset() : Fixture` |
| `run_case(case, policy, verifier)` | AgentRunner | `run_case(case, policy, verifier) : RunTrace` |
| `attempt(mismatch)` | Healer | `attempt(mismatch) : HealResult` |
| `refuse(reason)` (tự gọi) | Healer | `refuse(reason) : Refusal` |
| `judge(trace, truth)` | Oracle | `judge(trace, truth) : OracleVerdict` |
| `save(trace)` | TraceStore | `save(trace) : Path` |
[[/TABLE]]

## A.5. Ghi chú

- Các sơ đồ tuần tự Hình 3.4, 3.5, 3.6 và 3.8 mô tả hành vi của bốn chức năng: chạy một ca kiểm thử, quyết định cascade, kiểm chứng và áp cổng quyết định, sinh biến thể và đánh giá phục hồi; các nhánh phức tạp được thể hiện bằng khung `alt/opt`.
- Sơ đồ trạng thái Hình 3.7 mô tả vòng đời của thực thể Run, không mô tả hành vi chức năng.
- Các hệ thống ngoài (trình duyệt Chromium, ứng dụng benchmark, provider mô hình) chỉ tương tác với hệ thống qua các port và interface đã khai báo trong biểu đồ lớp.
