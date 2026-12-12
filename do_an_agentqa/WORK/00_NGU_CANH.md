# 00 — NGỮ CẢNH GÓI `do_an_agentqa_v3` (bản tuần 8, sửa theo nhận xét tuần 7)

- **Ngày tạo:** 13/11/2026 (copy nguyên từ `do_an_agentqa_v2`).
- **Lý do gói mới:** thầy nhận xét báo cáo tuần 7 — toàn bộ BD UML trong Ch3 phải vẽ lại bằng VP, không dùng BD sinh bằng tool AI; toàn bộ diễn giải Ch3 viết ngắn gọn theo các bước đã học, không copy theo tool AI. Cấm dùng diễn giải hay BD sinh bởi tool AI.
- **Giới hạn độ dài:** phần chính thức 60 trang nếu 1 người; nhóm 3 người (Phúc B22DCCN626, Minh B22DCCN530, Nghĩa B22DCCN602) thì tối đa 60+20*2 = 100 trang. Bản này nhắm ~90–95 trang để trừ hao phân trang Word.
- **Phương án đã chốt với user (13/11/2026):**
  - Folder `do_an_agentqa_v3`, copy hết WORK cũ (Mở đầu, C1, C2, Kết luận, Glossary, script xuất), chỉ làm lại Ch3 + diagrams.
  - Vẽ bằng skill `vp-uml-diagrams` (script `vpdraw.py` sinh PNG/SVG kiểu VP, không phải app VP thật, không có file .vpp). User chấp nhận dán PNG kiểu VP vào docx. Nội dung tên lớp/phương thức lấy nguyên từ repo as-built, không bịa.
  - Nguồn “các bước đã học”: `D:\WORK\PTTK\TÀI LIỆU MÔN HỌC\BG HP TTTN 2 CNPM 2020 final.pdf` (235 trang, thầy Nguyễn Mạnh Hùng – cô Đỗ Thị Bích Ngọc).
- **Phạm vi Ch3 làm lại:** giữ 7 UC (UC-01..UC-07 theo Bảng 3.3 cũ), giữ screenshots + biểu đồ RQ (không phải UML). Vẽ lại toàn bộ UML: 1 usecase tổng quan + 3 usecase chi tiết (cho 3 modul minh họa đầu-cuối theo đúng mẫu slide) hoặc 7 usecase chi tiết rút gọn, 1 lớp thực thể toàn hệ thống, 3–7 lớp phân tích modul, 3 trạng thái, 3 giao tiếp/tuần tự phân tích, 1 lớp thực thể thiết kế, 1 CSDL, 3 lớp thiết kế, 3 hoạt động, 3 tuần tự thiết kế, 1 gói/triển khai. Danh sách chốt trong `02_KE_HOACH.md`.
- **Nguyên tắc viết:** mỗi UC/modul theo đúng khuôn slide (mục đích → phạm vi → kịch bản chuẩn/ngoại lệ → lớp → trạng thái → giao tiếp/tuần tự → thiết kế tĩnh/động), mỗi mục 3–8 dòng, không copy văn AI dài dòng.

## Tiếp nhận tuần 9 — 15/11/2026

Ghi tiếp trong do_an_agentqa_v3. Nguồn: Bao_cao_tuan_8.docx và hai ảnh nhận xét thầy do user gửi. Sửa đầy đủ tham số vào/ra của hàm control; sửa logic xử lý trước trả kết quả trong mọi tương tác; vẽ lại toàn bộ UML bằng skill vp-uml-diagrams đã eval; rà soát cả báo cáo. Đích: OUTPUT/Bao_cao_tuan_9.docx, không ghi đè tuần 8. Kế hoạch: 02_KE_HOACH_TUAN_9.md, chờ duyệt Phase 2 theo AGENTS.md.

## Nghiệm thu tuần 9 — 15/11/2026

Đã hoàn thành kế hoạch được người dùng duyệt. Sản phẩm: OUTPUT/Bao_cao_tuan_9.docx và OUTPUT/Bo_bieu_do_tuan_9.zip. Đã vẽ lại 43 UML bằng skill cập nhật, sửa hai nhận xét của thầy và rà soát cả báo cáo. Bản PDF kiểm tra có 93 trang; 74 field danh mục đúng trang, không lỗi/cảnh báo bố cục UML. Bản tuần 8 giữ nguyên hash. Checklist và giới hạn đầy đủ: KIEM_TRA_TUAN_9.md; nguồn thay đổi: 01_NGHIEN_CUU_TUAN_9.md.
