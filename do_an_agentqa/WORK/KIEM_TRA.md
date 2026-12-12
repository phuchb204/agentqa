# KIỂM TRA CHÉO BẢN TUẦN 8 (`do_an_agentqa_v3`, 13/11/2026 — bổ sung đủ BD chuẩn PTTK)

## 1. Checklist nghiệm thu

- [x] Đủ BD chuẩn PTTK cho 3 modul chính (UC-02, UC-04, UC-05): UC chi tiết (3.8a/3.12a/3.14a) + trạng thái (3.8b/3.12b/3.14b) + giao tiếp phân tích (3.8c/3.12c/3.14c) + lớp thiết kế có DAO (3.8d/3.12d/3.14d) + tuần tự thiết kế (3.8e/3.12e/3.14e). Toàn bộ render bằng `vpdraw.py`, không lỗi linter (3 UC detail đã fix EDGE bằng tọa độ tay).
- [x] Đủ BD tổng thể: lớp thực thể thiết kế (3.3a: id + kiểu + composition), CSDL (3.3b: tbl + PK/FK, loại dẫn xuất), triển khai (3.2a). Đã xem trực tiếp comm/ERD/sequence UC-02: đúng icon robustness, ERD cam PK/FK, lifeline chuẩn.
- [x] File xuất: 478 đoạn, 55 hình, 19 bảng, 78 heading, 3,75 MB (tăng 18 hình so với bản trước). Ch3: 47 marker FIG.
- [x] Diễn giải theo bước slide, tên lớp/phương thức từ kho as-built, số RQ giữ nguyên.

## 2. Rút gọn nếu vượt 100 trang (quyết định của user)

File hiện ước 95–105 trang (chưa đếm Word chính xác). Nếu mở Word thấy vượt, cắt theo thứ tự:

1. Bỏ 3 trạng thái per modul (3.8b, 3.12b, 3.14b) — giữ 1 trạng thái chung Run (Hình 3.4). Tiết kiệm ~2 trang, ít ảnh hưởng nhất vì hoạt động đã thể hiện luồng.
2. Bỏ 3 giao tiếp (3.8c, 3.12c, 3.14c) — giữ tuần tự thiết kế. Tiết kiệm ~2–3 trang. Lý do: giao tiếp và tuần tự cùng nội dung, tuần tự quan trọng hơn ở pha thiết kế.
3. Bỏ Hình 3.2a triển khai — giữ kiến trúc tổng thể. Tiết kiệm ~0,5 trang.
4. Nếu vẫn vượt: cắt UC-06/UC-07 (Hình 3.15–3.18, 4 hình) vì slide chỉ yêu cầu 3 modul minh họa; hoặc giảm scale screenshots 0.85 → 0.7.

## 3. Ghi chú cũ (bản 18 BD đầu tiên)

- Toàn bộ 18 BD UML Ch3 đầu tiên đã vẽ lại kiểu VP, không còn PNG PlantUML; C1/C2/Mở đầu/Kết luận giữ nguyên; OUTPUT chỉ giữ `Bao_cao_AgentQA_2026.docx` + `Bao_cao_tuan_8.docx`.
- PNG kiểu VP do script sinh, không có file `.vpp`; spec JSON ở `WORK\diagrams\vp_spec\`.

## 4. Rà soát C1–C2 (13/11/2026, theo yêu cầu user)

- Đã thay 5 hình bằng skill `vp-uml-diagrams` (giữ nguyên tên file nên markdown không đổi): H1.1 quy trình E2E (activity), H1.2 kiến trúc giải pháp (package 4 lớp), H2.2 ReAct (activity), H2.3 vòng lặp AgentQA 4 pha (activity), H2.4 fan-out cascade (activity rẽ nhánh). Không lỗi linter; xem trực tiếp H1.1/H2.4 đạt.
- Giữ nguyên 2 hình: H2.1 Transformer, H2.5 Playwright (kiến trúc công nghệ ngoài, skill UML không vẽ được, giữ nguồn gốc).
- Giữ nguyên biểu đồ RQ (cột/phân bố) và screenshots (ảnh chụp thật, không phải UML).
- Xuất lại: 478 đoạn, 55 hình, 19 bảng, 3,75 MB.

## 5. Sửa lỗi dòng "source:" lọt vào Word (14/11/2026)

- Nguyên nhân: khi chèn 18 BD mới vào `03_CHUONG_3.md`, các dòng `source: Nhóm thực hiện` / `scale:` / `[[/FIG]]` dư của block cũ bị bỏ quên ngoài block → script xuất in thành chữ.
- Xử lý: quét lại toàn bộ FIG/TABLE, bỏ mọi dòng `source:`/`scale:`/`[[/FIG]]` nằm ngoài block; kiểm 47/47 block FIG đều có `path` + `caption`.
- Kết quả xuất lại: 465 đoạn (giảm 13 đoạn rác), 55 hình, 19 bảng, 0 dòng bắt đầu bằng `source:`/`scale:` trong file Word. Bản backup markdown trước khi sửa: `%TEMP%\opencode\c3_backup.md`.

## 6. Sửa dấu tiếng Việt trong biểu đồ (14/11/2026)

- Lỗi: mọi spec đều đặt `ascii: true` nên tên ca sử dụng, tác nhân, hoạt động, trạng thái, thông điệp bị mất dấu.
- Quy tắc áp dụng: **giữ không dấu** cho tên lớp/thuộc tính/phương thức/tên bảng/cột (`GDChayCa`, `submitRun()`, `tblTestCase`) đúng code convention ở slide Ch4; **có dấu** cho ngôn ngữ tự nhiên (tên UC, tác nhân, hoạt động, trạng thái, guard, thông điệp, tên máy/gói).
- Đã vẽ lại 28 hình: H1.1, H1.2, H2.2–H2.4, H3.1, 3 UC chi tiết, 4 trạng thái, 7 hoạt động, 3 giao tiếp, 3 tuần tự thiết kế, kiến trúc gói, triển khai. Sửa thêm 2 lỗi phát sinh: nút "Kết thúc" bị lặp trong 7 sơ đồ hoạt động; giao tiếp UC-04 có đường cắt qua PolicyProfile (đặt lại tọa độ).
- Giữ nguyên không dấu: toàn bộ biểu đồ lớp (7 + 1 + 3 lớp thiết kế), ERD.
- Kiểm trực tiếp: H3.1, H3.2 (gói), H3.uc02_act, 3 giao tiếp, triển khai — dấu hiển thị đúng, không lỗi linter.

## Nghiệm thu bản tuần 9 — 15/11/2026

Checklist nghiệm thu mới: KIEM_TRA_TUAN_9.md. Các số liệu/checklist tuần 8 phía trên được giữ làm lịch sử, không mô tả bản tuần 9. Tuần 9: 43 UML, 55 caption hình, 56 ảnh gồm logo, 20 bảng gồm bảng viết tắt, 93 trang PDF thực tế, 74 tham chiếu trang khớp. Không lỗi hoặc cảnh báo renderer; hình và chữ không tràn trang; bản tuần 8 không đổi. Bản Word đã có TOC và PAGEREF cập nhật sẵn.


## 16/11/2026 — sửa toàn bộ hình theo phản hồi trực quan

- Rà đủ 56 ảnh; sửa và thay 43 UML, giữ nguyên 13 ảnh khác. Giữ đúng quan hệ gốc theo xác nhận của người dùng.
- Sửa router ở nhánh phân luồng, stub gần via, điểm bám actor/hình tròn/hình thoi/góc bo và robustness icon; bố trí lại UC chi tiết.
- 44 kiểm thử hành vi và 33 mẫu render đạt; 22 hình hồi quy PTTK không có lỗi cứng hay trùng đoạn ngoài ý muốn.
- Đã so 43 mô hình trước/sau: giữ nguyên nội dung, JSON cố định tái tạo SVG; không có giao cắt hoặc trùng đoạn.
- Đã thay ảnh vào OUTPUT/Bao_cao_tuan_9.docx, cập nhật mục lục/tham chiếu trang bằng Word; PDF 93 trang, 20 bảng, không trang trắng hoặc ảnh tràn; ảnh nhúng khớp từng pixel.
- Đồng bộ Bo_bieu_do_tuan_9.zip, nguồn JSON và ảnh trong diagrams/week9. Backup và HTML trước/sau: WORK/eval_skill_20261116/.
