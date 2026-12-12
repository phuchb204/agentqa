# Kế hoạch sửa báo cáo tuần 9

Ngày: 15/11/2026. Người dùng đã duyệt Phase 2 bằng “ok”. Trạng thái: hoàn thành; xem KIEM_TRA_TUAN_9.md.

## 1. Phạm vi và sản phẩm

Ghi tiếp gói do_an_agentqa_v3. Tạo OUTPUT/Bao_cao_tuan_9.docx; giữ nguyên bản tuần 8 và sản phẩm cũ. Đối chiếu Word với markdown để bảo toàn những chỉnh sửa tay của người dùng.

Giữ khung Mở đầu → Chương 1 → Chương 2 → Chương 3 → Kết luận → Tài liệu tham khảo; giữ bảy UC và phân công thành viên. Sửa câu chữ, thuật ngữ, trích dẫn, tham chiếu và sai lệch có căn cứ trong toàn quyển. Không bổ sung kết quả thực nghiệm mới.

## 2. Sửa mô hình và diễn giải

1. Lập bảng truy vết lớp, phương thức và nguồn. Mỗi hàm tầng điều khiển thể hiện ten(thamSo: Kieu): KieuTraVe; hàm không trả dữ liệu ghi void/None. Không thêm tham số giả cho hàm không nhận tham số.
2. Đồng bộ chữ ký giữa lớp, giao tiếp, tuần tự và hoạt động. Lời gọi chỉ đúng phương thức của lớp nhận và dữ liệu truyền; phản hồi ghi kết quả trả về. Bổ sung lời gọi xử lý hoặc self-call có căn cứ trước khi trả kết quả.
3. UC-02: phân biệt nhận/xếp hàng với thực thi/kiểm chứng/lấy kết quả. UC-04 và UC-05: kiểm đủ đọc, kiểm tra, xử lý, lưu và trả kết quả theo nguồn.
4. Phân biệt mô hình phân tích/thiết kế với mã triển khai. Không mô tả DAO hoặc phương thức khái niệm như thành phần đã có trong repo.
5. Rà soát actor, include/extend, vòng đời, quan hệ lớp, composition và PK/FK; sửa diễn giải tương ứng trong Chương 3.

## 3. Vẽ lại toàn bộ UML

Kiểm kê: 41 spec trong WORK/diagrams/vp_spec/.

| Loại | Số lượng | Phạm vi |
|---|---:|---|
| Class | 12 | Tổng thể, thực thể thiết kế, bảy UC, ba thiết kế qua DAO |
| Activity | 11 | Bốn luồng Chương 1–2, bảy UC |
| State | 4 | Run và UC-02, UC-04, UC-05 |
| Use case | 4 | Tổng quan và ba UC chi tiết |
| Communication | 3 | UC-02, UC-04, UC-05 |
| Sequence | 3 | UC-02, UC-04, UC-05 |
| Package | 2 | Kiến trúc Chương 1 và Chương 3 |
| ERD | 1 | Cơ sở dữ liệu |
| Deployment | 1 | Triển khai |

Dùng skill cập nhật C:/Users/HoangPhuc/.config/opencode/skills/vp-uml-diagrams/SKILL.md. Đã đọc spec-format, layout-quality và style-guide; khi vẽ đối chiếu gallery/example phù hợp.

Xuất PNG, SVG, JSON đã chọn, quality JSON và resolved layout. Chạy strict diagnostics, xem PNG, kiểm khả năng đọc khi chèn Word. Không bỏ quan hệ hoặc che cảnh báo để đạt linter. Nếu cần view tiếp nối để đọc được trên A4, giữ đủ thành phần và nêu quan hệ giữa các view.

Ảnh chụp thật, hình công nghệ trích nguồn và biểu đồ RQ được rà soát riêng. Skill UML không áp dụng cho ảnh chụp hoặc thống kê; nếu dữ liệu/nhãn cần sửa thì dùng nguồn gốc và công cụ phù hợp.

## 4. Rà soát toàn quyển và nguồn

- Đọc đầy đủ Word và markdown; đối chiếu tài liệu môn học, repo AgentQA và bundle nghiên cứu. Chỉ tra nguồn web chính thức khi nguồn trong máy chưa đủ.
- RQ1: kiểm chênh lệch thô 0,28 − 0,24 = 0,04 với thống kê ghép cặp đang ghi 0,2; xác minh tập tính, đơn vị và phát biểu tương đương/non-inferiority trước khi sửa.
- Kiểm mẫu/arm RQ2, oracle/product pass RQ3, bound hiệu chuẩn và kết luận.
- Kiểm thuật ngữ, chính tả, tiêu đề, trích dẫn, số hình/bảng và tham chiếu chéo. Cập nhật glossary/changelog.

## 5. Xuất và nghiệm thu

- Sửa parser bảng CLI chứa dấu | làm mất lựa chọn và lệch cột.
- Sinh danh mục hình/bảng theo caption thật; kiểm mục lục và số trang sau phân trang.
- Xuất riêng Bao_cao_tuan_9.docx; mở lại, render/phân trang bằng công cụ sẵn có và kiểm font, lề, hình, bảng, caption.
- Giữ giới hạn tối đa 100 trang nội dung chính đã ghi trong ngữ cảnh gói; xác minh bằng phân trang thực tế.
- Lưu bằng chứng vào WORK/KIEM_TRA_TUAN_9.md, cập nhật WORK/KIEM_TRA.md; nêu rõ các điểm chưa kiểm chứng và giao cắt còn lại.

## 6. Dữ liệu và giả định

Không tạo số liệu, trích dẫn, phương thức as-built hoặc thông tin bìa mới. Thành phần thuộc mô hình phân tích/thiết kế phải ghi rõ mức mô hình; không tuyên bố tồn tại trong mã khi chưa có nguồn.

Kế hoạch này được lập trước khi triển khai. Kết quả cuối có 43 UML: đủ 41 hình ban đầu và hai view lớp bổ sung để giữ khả năng đọc. Sản phẩm, kiểm tra phân trang và giới hạn được ghi tại KIEM_TRA_TUAN_9.md.
