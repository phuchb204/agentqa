# Kết quả eval skill và sửa báo cáo tuần 9 — 16/11/2026

Đã cập nhật trực tiếp skill `C:\Users\HoangPhuc\.config\opencode\skills\vp-uml-diagrams` và thay ảnh vào `D:\WORK\BÁO CÁO\do_an_agentqa_v3\OUTPUT\Bao_cao_tuan_9.docx`. PDF mới có 93 trang. Bản trước khi sửa nằm trong `backup/`.

## Phạm vi đã hoàn tất

- Rà đủ **56 ảnh nhúng**: **43 UML đã thay**, **13 ảnh khác giữ nguyên**, gồm logo, hình trích nguồn, ảnh chụp giao diện và biểu đồ RQ.
- Giữ nguyên văn bản từ MỞ ĐẦU đến hết, 20 bảng, tên/thuộc tính/phương thức, các thông điệp và quan hệ của cả 43 mô hình.
- Theo xác nhận của người dùng: nét phác thảo chỉ chỉ bố cục, không cho phép thêm actor association. Actor ở trái, UC chính ở cột kế tiếp, UC phụ include/extend mở tiếp sang phải.
- Nhận diện chính xác từng ảnh UML trong DOCX bằng kích thước và hash pixel, thay ảnh theo quan hệ OOXML; không dựa vào tên chung chung Picture 1/Picture 2.

## Kết quả đo trên cùng 43 mô hình

| Phép đo | Trước | Sau |
|---|---:|---:|
| Góc bẻ | 230 | 128 |
| Đoạn quay ngược/chữ T | 13 | 0 |
| Connector thẳng | 154 | 190 |
| Giao cắt ngoài junction hợp lệ | 0 | 0 |
| Đoạn trùng ngoài ý muốn | 0 | 0 |
| Chồng chữ | 0 | 0 |

ANCHOR được bổ sung để kiểm điểm cuối với nét thật của class, package, activity, state, use case và communication: actor, terminal tròn, diamond, góc bo và robustness icon. Các renderer này không có endpoint gap được phát hiện trong bộ báo cáo mới. Sequence, ERD và deployment được xem ảnh và giữ các kiểm tra hiện có; không tuyên bố rằng ANCHOR tự động đã phủ cả ba loại này.

Các góc cần để tránh ô hoặc đi vòng nhánh hồi tiếp vẫn được giữ. Không giảm font để làm đẹp số liệu. Bộ mới có **43/43 mô hình giữ nguyên nội dung** và **43/43 JSON bố cục tái tạo đúng SVG** trong môi trường nghiệm thu.

## Đã sửa trong skill

1. Thử cổng thẳng cả khi ô có nhiều nhánh; giữ cổng riêng và xét va chạm, không chỉ xử lý cặp ô độc quyền như bản trước.
2. Rút ngắn stub khi via gần cạnh ô; bỏ lỗi đi quá waypoint rồi quay lại tạo chữ T/vòng nhỏ. Không xóa waypoint để lách lỗi.
3. Bám nét thật của actor/circle/diamond/góc bo/boundary/entity/control; tách nhãn thành vật cản riêng. Điều chỉnh chỗ đặt nhãn nếu nó chặn đầu nối; hành lang kế thừa chung cũng tính cả nhãn.
4. Auto UC chi tiết kiểu include đơn giản dùng ba cột actor / UC chính / UC phụ. Mô hình phức tạp vẫn cần xem và bố trí thủ công theo hướng dẫn, không tự thêm liên kết actor.
5. Đo và báo lỗi TURNBACK/ANCHOR; kiểm tra fit caption sau tối ưu đường để có phương án lùi khi cần. Đầu marker không kéo shaft ngược qua góc gấp nếu chân cuối ngắn.
6. Thêm 9 kiểm thử hành vi và 2 fixture; cập nhật SKILL.md và tài liệu để không còn hướng dẫn bố cục cũ mâu thuẫn với quy tắc đã chốt.

## Kiểm thử và kiểm tra bản giao

- **44/44 kiểm thử hành vi đạt**, **33/33 mẫu render đạt**; giữ ngân sách giao cắt của fixture, không tăng để làm pass.
- **22 hình PTTK hồi quy:** không lỗi cứng, không trùng đường; còn tổng 2 giao cắt riêng lẻ, không tăng so với bản cũ. Không sửa báo cáo PTTK trong phiên này.
- Cấu trúc skill được kiểm tra bằng quick_validate: hợp lệ.
- **Ảnh nhúng khớp từng pixel:** 43 ảnh mới đúng với PNG sau eval, 13 ảnh khác đúng bản gốc. Giữ nguyên 20 bảng và nội dung thân báo cáo.
- Word đã cập nhật TOC/PAGEREF và xuất PDF 93 trang. Đối chiếu **74 tham chiếu trang caption: 0 lệch**; không trang trắng, không ảnh tràn; caption đi cùng trang ảnh.
- Đã xem 10 sheet bao phủ toàn bộ 56 ảnh và 7 sheet của các trang PDF có ảnh; các lỗi người dùng khoanh đã được kiểm lại trên bản render.
- DOCX/PDF/ZIP đã giao tại OUTPUT; bộ nguồn `diagrams/vp_spec_week9` và ảnh `diagrams/week9` đã đồng bộ. Cập nhật cả cache DOCX/PDF review để tránh rebuild nhầm ảnh cũ.

## Bằng chứng và tệp giao

- [HTML trước–sau đủ 56 ảnh](SO_SANH_TRUOC_SAU.html).
- [Số liệu trước](before-metrics.json), [số liệu sau](after-metrics.json), [log kiểm thử](unit-tests.log), [log render](render-tests.log), [hồi quy 22 hình](old22-regression.json).
- [Kiểm tra DOCX/PDF](report/verification.json), [thông tin bản xuất Word](report/word-render.json), [thông tin bản giao](published.json).
- [Skill đã nâng cấp đóng gói](skill-after.zip), [hash và phạm vi nghiệm thu](provenance-after.json).

## Theo từng mô hình

| Mô hình | Góc trước → sau | Quay ngược trước → sau |
|---|---:|---:|
| [h1_1_quy_trinh_kiem_thu](after/h1_1_quy_trinh_kiem_thu.png) | 0 → 0 | 0 → 0 |
| [h1_2_kien_truc_moi](after/h1_2_kien_truc_moi.png) | 14 → 10 | 0 → 0 |
| [h2_2_react](after/h2_2_react.png) | 8 → 4 | 0 → 0 |
| [h2_3_vong_lap_agentqa](after/h2_3_vong_lap_agentqa.png) | 8 → 6 | 0 → 0 |
| [h2_4_cascade_moi](after/h2_4_cascade_moi.png) | 8 → 4 | 0 → 0 |
| [h3_10_state_run](after/h3_10_state_run.png) | 15 → 13 | 0 → 0 |
| [h3_1_usecase](after/h3_1_usecase.png) | 20 → 6 | 6 → 0 |
| [h3_1b_uc02_detail](after/h3_1b_uc02_detail.png) | 8 → 0 | 0 → 0 |
| [h3_1c_uc04_detail](after/h3_1c_uc04_detail.png) | 8 → 0 | 0 → 0 |
| [h3_1d_uc05_detail](after/h3_1d_uc05_detail.png) | 8 → 0 | 0 → 0 |
| [h3_20_state_uc02](after/h3_20_state_uc02.png) | 0 → 0 | 0 → 0 |
| [h3_21_state_uc04](after/h3_21_state_uc04.png) | 0 → 0 | 0 → 0 |
| [h3_22_state_uc05](after/h3_22_state_uc05.png) | 0 → 0 | 0 → 0 |
| [h3_2_architecture](after/h3_2_architecture.png) | 8 → 4 | 0 → 0 |
| [h3_30_comm_uc02](after/h3_30_comm_uc02.png) | 4 → 2 | 0 → 0 |
| [h3_31_comm_uc04](after/h3_31_comm_uc04.png) | 7 → 5 | 0 → 0 |
| [h3_32_comm_uc05](after/h3_32_comm_uc05.png) | 12 → 9 | 0 → 0 |
| [h3_3_class_overall](after/h3_3_class_overall.png) | 12 → 8 | 0 → 0 |
| [h3_50_class_design](after/h3_50_class_design.png) | 12 → 8 | 0 → 0 |
| [h3_51_erd](after/h3_51_erd.png) | 4 → 4 | 0 → 0 |
| [h3_60_classdes_uc02](after/h3_60_classdes_uc02.png) | 0 → 0 | 0 → 0 |
| [h3_61_classdes_uc04](after/h3_61_classdes_uc04.png) | 0 → 0 | 0 → 0 |
| [h3_62_classdes_uc05](after/h3_62_classdes_uc05.png) | 0 → 0 | 0 → 0 |
| [h3_70_seqdes_uc02](after/h3_70_seqdes_uc02.png) | 6 → 6 | 0 → 0 |
| [h3_71_seqdes_uc04](after/h3_71_seqdes_uc04.png) | 4 → 4 | 0 → 0 |
| [h3_72_seqdes_uc05](after/h3_72_seqdes_uc05.png) | 4 → 4 | 0 → 0 |
| [h3_80_deploy](after/h3_80_deploy.png) | 0 → 0 | 0 → 0 |
| [h3_uc01_act](after/h3_uc01_act.png) | 3 → 2 | 1 → 0 |
| [h3_uc01_class](after/h3_uc01_class.png) | 6 → 2 | 0 → 0 |
| [h3_uc02_act](after/h3_uc02_act.png) | 3 → 2 | 1 → 0 |
| [h3_uc02_class](after/h3_uc02_class.png) | 8 → 4 | 0 → 0 |
| [h3_uc02_verify_class](after/h3_uc02_verify_class.png) | 4 → 4 | 0 → 0 |
| [h3_uc03_act](after/h3_uc03_act.png) | 3 → 2 | 1 → 0 |
| [h3_uc03_class](after/h3_uc03_class.png) | 4 → 0 | 0 → 0 |
| [h3_uc04_act](after/h3_uc04_act.png) | 4 → 3 | 1 → 0 |
| [h3_uc04_class](after/h3_uc04_class.png) | 4 → 0 | 0 → 0 |
| [h3_uc05_act](after/h3_uc05_act.png) | 3 → 2 | 1 → 0 |
| [h3_uc05_class](after/h3_uc05_class.png) | 4 → 4 | 0 → 0 |
| [h3_uc05_eval_class](after/h3_uc05_eval_class.png) | 4 → 2 | 0 → 0 |
| [h3_uc06_act](after/h3_uc06_act.png) | 3 → 2 | 1 → 0 |
| [h3_uc06_class](after/h3_uc06_class.png) | 0 → 0 | 0 → 0 |
| [h3_uc07_act](after/h3_uc07_act.png) | 3 → 2 | 1 → 0 |
| [h3_uc07_class](after/h3_uc07_class.png) | 4 → 0 | 0 → 0 |

Đây là kết quả trên các mô hình đã kiểm tra, không phải chứng minh tối ưu hình học cho mọi đồ thị. Thay bố cục không thay đánh giá nghiệp vụ hoặc các kết luận nghiên cứu trong báo cáo.
