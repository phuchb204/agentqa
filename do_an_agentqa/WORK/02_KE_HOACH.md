# 02 — KẾ HOẠCH BẢN TUẦN 8 (`do_an_agentqa_v3`, chốt 13/11/2026)

## 1. Mục lục Ch3 làm lại (ngắn gọn theo slide PTTK)

```
3.1. Thu thập yêu cầu (gọn: mục đích 3 dòng; phạm vi actor-chức năng dạng bảng; 3 chức năng minh họa mô tả nghiệp vụ chi tiết; đối tượng + thuộc tính; quan hệ số lượng)
3.2. Phân tích
  3.2.1. Usecase tổng quan (Hình 3.1) + mô tả mỗi UC 1-2 dòng
  3.2.2. Usecase chi tiết 3 modul minh họa (UC-02 chạy ca, UC-04 cấu hình chính sách, UC-05 sinh biến thể/phục hồi): mỗi modul 1 Hình + quan hệ include/extend
  3.2.3. Kịch bản chuẩn + ngoại lệ cho 3 modul trên (bảng: actor, tiền/hậu điều kiện, bước chuẩn, ngoại lệ)
  3.2.4. Lớp thực thể toàn hệ thống (Hình 3.2, trích danh từ, quan hệ 1-n/n-n + lớp trung gian)
  3.2.5. Lớp phân tích per modul (Hình 3.3–3.5: lớp biên in/out/sub + phương thức gán cho thực thể)
  3.2.6. Trạng thái + giao tiếp/tuần tự phân tích (Hình 3.6–3.8 + kịch bản v2)
3.3. Thiết kế
  3.3.1. Lớp thực thể thiết kế (Hình 3.9: thêm id, kiểu dữ liệu, association→composition)
  3.3.2. CSDL (Hình 3.10 ERD: tbl, PK/FK, loại bỏ dẫn xuất)
  3.3.3. Tĩnh per modul (Hình 3.11–3.13: giao diện + DAO + thực thể)
  3.3.4. Động per modul (Hình 3.14–3.16 hoạt động + Hình 3.17–3.19 tuần tự thiết kế qua DAO + kịch bản v3)
  3.3.5. Triển khai (Hình 3.20 gói model/dao/view + máy)
3.4. Triển khai thực tế (gọn: môi trường, backend, web UI, CLI — giữ screenshots cũ 3.21–3.27)
3.5. Thực nghiệm RQ1–RQ3 (giữ nguyên số/bảng/biểu đồ 3.28–3.30, trình bày kèm CI và hạn chế)
3.6. Kết chương (5 dòng)
```

Các chương khác giữ nguyên từ v2. Bỏ Phụ lục A nếu vượt trang.

## 2. Danh sách BD vẽ lại bằng skill vp-uml-diagrams (20 hình, thay toàn bộ PNG PlantUML cũ trong Ch3)

| Mã mới | Loại VP | Nội dung | Ghi chú |
|---|---|---|---|
| H3.1 | usecase | Tổng quan 7 UC + 5 actor | actor kế thừa Thanhvien/Nhanvien |
| H3.2a/b/c | usecase chi tiết | UC-02, UC-04, UC-05 theo giao diện | include bắt buộc, extend tùy chọn |
| H3.2 | class | Lớp thực thể toàn hệ thống | trích danh từ từ repo |
| H3.3–3.5 | class phân tích | 3 modul minh họa (biên in/out/sub) | quan hệ đồng bộ với H3.2 |
| H3.6 | state | Vòng đời Run | thay h3_10_state_run cũ |
| H3.7–3.8 | communication + sequence | Kịch bản v2 UC-02, UC-05 | mỗi bước là 1 lớp trong BD lớp |
| H3.9 | class thiết kế | Thực thể + id + kiểu + composition |  |
| H3.10 | erd | tbl + PK/FK | bảng tblX, FK xId |
| H3.11–3.13 | class thiết kế modul | giao diện + DAO + thực thể | DAO dạng interface |
| H3.14–3.16 | activity | 3 modul, mỗi hành động = 1 phương thức |  |
| H3.17–3.19 | sequence thiết kế | qua DAO + đóng gói thực thể |  |
| H3.20 | package/deployment | model/dao/view + máy |  |

Render bằng `scripts/vpdraw.py --png --svg`, kiểm linter OVERLAP/EDGE, so với `references/gallery`.

## 3. Ngân sách trang (tối đa 100)

Mở đầu 3 + C1 ~18 + C2 ~20 + C3 ~45 (phân tích 18, thiết kế 15, triển khai+RQ 12) + Kết luận 3 + TLTK 4 = ~93 trang. Nếu Word vượt 100: cắt usecase chi tiết còn 3 modul, gộp lớp phân tích, bỏ Phụ lục A, thu gọn kịch bản thành bảng.

## Bản tuần 9 — 15/11/2026

Kế hoạch chi tiết: 02_KE_HOACH_TUAN_9.md. Chờ duyệt Phase 2; giữ kế hoạch tuần 8 phía trên làm lịch sử.

## Kết quả tuần 9 — 15/11/2026

Đã hoàn thành kế hoạch 02_KE_HOACH_TUAN_9.md. Phát sinh hai view lớp bổ sung để giữ đủ chữ ký và khả năng đọc, tổng 43 UML. Xem KIEM_TRA_TUAN_9.md để nghiệm thu và 01_NGHIEN_CUU_TUAN_9.md để truy vết nguồn.
