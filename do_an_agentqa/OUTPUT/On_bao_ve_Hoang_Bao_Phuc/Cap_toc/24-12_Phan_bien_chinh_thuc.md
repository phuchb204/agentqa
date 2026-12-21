# 24/12 · TỜ CHỐT PHẢN BIỆN CHÍNH THỨC

**Hoàng Bảo Phúc · AgentQA · Trang 1/3 — Thuộc lời nói và số liệu**

**Trước giờ bảo vệ:** 15 phút nói 6 slide, 15 phút đọc lại bảng và kết luận RQ1, 20 phút hỏi đáp ở trang 2–3. Chỉ tra tài liệu đầy đủ khi có câu cụ thể chưa rõ. Nếu buổi thử có câu hỏi mới, chèn câu trả lời ngắn của mình vào phần ghi chú.

## Sáu slide (06–11/22) – lời thuyết trình ngắn

| Slide | Nói đúng trọng tâm |
|---|---|
| 06 UC-04 | “Em quản lý mô hình theo hai vai trò LLM và Decision; kết nối và binding theo workspace. BYOK bảo vệ key dạng envelope. Profile/Plan/Build và quyền Allow, Ask, Deny kiểm soát công cụ.” |
| 07 UC-02 | “Ca đã chốt được gửi vào RunService, snapshot/job lưu trong PostgreSQL. API trả mã lượt. RunWorker lấy job qua lease, RunCoordinator thực thi, Verify chấm assertion và gate.” |
| 08 | “Hybrid ưu tiên ngữ nghĩa và thêm ảnh khi thiếu tín hiệu. Cascade xét cặp hành động–đối tượng có cấu trúc, fallback LLM khi cần. RQ1 giữ cùng policy LLM.” |
| 09 | “12 ca, 5 lần lặp, 3 nhánh, tổng 180 slot; ghép theo ca/lần lặp, oracle độc lập.” |
| 10 | “43 so 295 lần gọi ảnh; oracle 26/60 so 21/60; KTC [-3,3;+20,0] vượt biên -5. Hybrid không kém hơn trong mẫu, chưa đủ chứng cứ kết luận vượt trội.” |
| 11 Demo | Chọn revision/môi trường → gửi chạy → chỉ run_id/status → bàn giao theo dõi vật chứng. |

## Tờ số liệu thuộc lòng

| Chỉ số | Hybrid | Vision-first | Semantic |
|---|---:|---:|---:|
| Oracle đạt/60 | 26 | 21 | 28 |
| Product đạt/60 | 26 | 22 | 28 |
| Image calls | 43 | 295 | 0 |
| Calls tổng | 543 | 552 | 606 |
| TB giây/lượt | 36,06 | 42,43 | 42,36 |
| USD mô hình/60 | 0,4184 | 0,4426 | 0,4870 |

**Chênh chính** +8,3 điểm phần trăm; **KTC 95% [-3,3; +20,0]**, biên −5, **60 cặp/12 cụm**. Giảm ảnh 85,4%, thời gian khoảng 15%, chi phí ghi nhận khoảng 5,5%, input token khoảng 1,9%. Chi phí là pinned list price, có provider cache. Cả ba RQ 180+272+225=677 slot.

# 24/12 · Lõi kỹ thuật và biểu đồ UML

**Trang 2/3 — Tự trả lời ngắn trước khi mở code.**

**Kiến trúc 5 lớp:** Contracts (hợp đồng) → Models (mô hình), Agent (thực thi), Verify (kiểm chứng); Platform ghép các thành phần, API/DB/UI. Verify phụ thuộc Contracts, tách khỏi Agent/Models.

**Hình 3.8, 45 bước:** 1–2 khởi động worker; 3–10 submit/202; 11–16 claim hoặc None; 17–21 load/remote/supervisor; 22–27 AgentRunner/bundle; 28–38 gate/outcome/finalize/release; 39–45 đọc chi tiết. Hình 3.7: RunWorker có queue/coordinator, bội số đích 1. Association tham chiếu đối tượng; dependency dùng hàm/kiểu, loop lặp, alt phân nhánh, opt có điều kiện.

**Hình 3.12, 42 bước:** 1–10 connection/credential; 11–18 binding; 19–26 skill; 27–34 profile; 35–42 permission settings. Hình 3.11: Service có CredentialService, WorkspaceModelBinding có tối đa 2 connection ref theo role. Tên API trong UML là nhóm hàm/router tương ứng.

| Hội đồng hỏi | Trả lời ngắn |
|---|---|
| 202, snapshot, lease, gửi trùng? | 202 nhận yêu cầu; snapshot chốt input. Lease giữ job có hạn, row lock/epoch; idempotency cùng key + digest trả run cũ. |
| Engine chạy ra sao? | Observe → propose → kiểm candidate/value → dispatch theo scene → checkpoint/history → stop/budget → Verify. Replay đi theo node đã lưu. |
| Khi nào Hybrid thêm ảnh? | Need context, target visual_ref, visual target, ambiguous candidates; xét capability ảnh. Mark m* ánh xạ candidate. |
| Cascade chọn thế nào? | Cặp action-target hợp lệ, Choice/Noul, confidence/p_max/margin; fallback hoặc từ chối. Degraded có thể khiến gate refused. |
| Pass mà gate refused? | Verdict đánh assertion/proof; gate thêm tiêu chí evidence/revision/completed/healed/degraded/provisional; oracle chấm nghiệp vụ độc lập. |
| BYOK/multi-provider? | Catalog → driver → connection → binding. Hai role độc lập, resolver lấy ref, xác thực và factory dựng adapter. Key mã hóa envelope, UI key_hint. |
| Plan allow vẫn bị deny? | Plan hard block mọi tool khác READ trước scope session → profile → workspace; default READ allow, nhóm khác/MCP ask. |

**Tên code trọng tâm** (từ `src/agentqa/`): `platform/api/runs.py:submit_run`, `platform/runs/service.py:submit`, `platform/runs/worker.py:run_once`, `platform/runs/coordinator.py:execute`, `agent/planning/runner.py:run`, `agent/observation/hybrid.py:decide`, `agent/policies/cascade.py:propose`, `verify/verdict.py:reduce_verdict`, `verify/gate.py:evaluate_gate`, `platform/providers/service.py:set_bindings`, `platform/chat/permissions.py:evaluate`.

# 24/12 · Phản biện xoáy và xử lý tình huống

**Trang 3/3 — 10 câu trọng điểm cần bình tĩnh trả lời.**

1. **Hybrid chỉ đạt 26/60, đáng dùng không?** Đây là phép so sánh phương pháp trong corpus đã chọn. Hybrid đạt biên không kém hơn Vision-first và giảm ảnh; hạn chế chất lượng agent vẫn cần cải thiện.
2. **Semantic đạt 28/60 cao hơn?** Semantic là nhánh giải thích, cao nhất trong mẫu. Hotspot không nhãn V 5/5, H 4/5, S 2/5; hybrid hữu ích khi có nhu cầu ảnh. Không tuyên bố thắng mọi website.
3. **Shopflow 0/20?** H/V cùng 0/20. Thay quan sát chưa giải quyết tác vụ Shopflow; cần lần trace để xác định decision/timing/verifier. Không loại ca chưa đạt.
4. **Tại sao không nói vượt trội?** KTC có 0; non-inferiority theo biên đã pin -5, cận dưới -3,3. Đây là mức chấp nhận đã đặt cho mẫu, chưa suy rộng phổ quát.
5. **60 cặp hay 180 mẫu độc lập?** RQ1 180 slot = ba nhánh×60. So H–V ghép theo ca và lặp: 17 cả đạt, 30 cả chưa, 9 chỉ H, 4 chỉ V. Bootstrap 12 cụm ca, 10.000 lần.
6. **Ảnh giảm nhiều nhưng tiền giảm ít?** Tổng call H/V 543/552, token và cache khác nhau; cost theo list price. Gọi có ảnh là metric riêng.
7. **Số liệu có tính lại được?** Manifest + slots + metrics + integrity. Lệnh `uv run --locked agentqa experiment recompute --bundle do_an_agentqa/WORK/research_evidence_final/rq1-final` đã khớp. Tái đo live phụ thuộc model/môi trường. Research lock chặn sửa bằng tay.
8. **Đã có Verify thì sao còn oracle?** Product assertion có thể thiếu phạm vi hoặc evidence. Oracle chấm độc lập theo ground truth để phát hiện false pass. Vision/Semantic mỗi nhánh có 1 false pass trong mẫu RQ1.
9. **Nhóm tự phát triển mô hình AI, thuật toán mật mã, SoM?** Mô hình/provider, Playwright, AES-GCM, SoM, ReAct, MCP, bootstrap là công nghệ/phương pháp được tham khảo. AgentQA thiết kế tích hợp, trigger Hybrid, điều phối, guard, Verify, lưu dấu vết và thực nghiệm. Nguồn trong Chương 1–2 của báo cáo.
10. **AI làm phần nào?** Nêu đúng quá trình thật: AI có thể hỗ trợ nghiên cứu, viết code, kiểm thử, UI và phân tích. Mày phải giải thích được UC-02/04, thuật toán và RQ1. Nếu bị hỏi chi tiết thư viện, nêu cách tích hợp/đầu vào–đầu ra; nếu code chưa nhớ, xin mở hàm để xác nhận.

**Demo:** kiểm revision, môi trường và provider trước giờ; bấm chạy một lần, đọc run_id/status, chỉ expected/observed/verdict/gate. Nếu provider lỗi, đọc reason, chỉ minh chứng đã lưu và phép recompute offline; ghi rõ dữ liệu demo/fixture.

**Nhớ trước khi trả lời:** trả lời trực tiếp → lý do → ví dụ/code hoặc số liệu. Bị hỏi sâu thì chỉ đúng hàm/hình. Đừng đọc thuộc văn; luôn phân biệt kết quả tiếp nhận, kết quả thực thi, kết quả kiểm thử và kết quả thực nghiệm.
