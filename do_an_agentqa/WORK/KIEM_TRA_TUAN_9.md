# Kiểm tra nghiệm thu tuần 9

Ngày: 15/11/2026. Kế hoạch đã được người dùng duyệt bằng “ok”.

## 1. Đối chiếu yêu cầu

- [x] Đọc bản tuần 8, hai nhận xét của thầy, nguồn markdown, glossary, tài liệu môn học và skill vp-uml-diagrams cập nhật.
- [x] Mọi phương thức trong biểu đồ lớp có kiểu tham số đầu vào và kiểu kết quả; hàm không nhận tham số giữ ngoặc rỗng, hàm không trả dữ liệu ghi None.
- [x] Các lời gọi trong ba sơ đồ tuần tự có phương thức khai báo ở lớp nhận, đúng số tham số. Có xử lý rõ trước trả về: kiểm tra, gán dữ liệu, lưu và hiển thị; phản hồi ghi giá trị/kiểu dữ liệu cụ thể.
- [x] Sửa và đồng bộ lớp, giao tiếp, hoạt động, tuần tự; phân biệt giả định thiết kế GD/DAO với mã as-built. Các nhánh lỗi hoạt động không đi qua bước lưu thành công.
- [x] Vẽ lại đủ 41 UML cũ và thêm hai view lớp liên quan để giữ chữ đọc được: tổng 43 UML. Giữ JSON, SVG, PNG, quality và resolved layout.
- [x] Rà soát cả quyển: sửa actor lưu trữ, quan hệ dữ liệu, vòng đời, kiến trúc năm mô-đun, bảng CLI, hình UC-07 trùng, danh mục thiếu hình, font tiêu đề theo theme và số trang bị đặt lại khi đổi khổ giấy.
- [x] Sửa RQ1–RQ3, biểu đồ và Kết luận theo dữ liệu gốc. Đếm độc lập đủ 160 slot; số sản phẩm đạt, oracle đúng, lượt gọi và counter phục hồi khớp metrics.json.

## 2. Bằng chứng kiểm tra tự động

| Hạng mục | Kết quả | Bằng chứng |
|---|---|---|
| Strict renderer | 43/43, không lỗi cứng, không cảnh báo, 0 giao cắt và 0 đoạn chồng ngoài ý muốn | diagrams/week9/*.quality.json; audit_week9/verification.json |
| Ảnh đúng phiên bản nguồn | Hash của 43 spec khớp lần render thành công, tránh dùng quality/PNG cũ khi một lần render lỗi | diagrams/week9/*.source.sha256; verify_week9.py |
| Chữ ký và lời gọi | Không thiếu khai báo, không lệch số tham số, không lệch chữ ký giữa các view | verify_week9.py; model_contracts.json |
| Hình trong bản soạn | 55 block FIG khớp đóng/mở, 55 caption duy nhất; đủ 43 UML mới | verification.json |
| DOCX | Mở lại được; 56 ảnh gồm logo, 20 bảng gồm bảng viết tắt; ZIP hợp lệ | python-docx, zipfile; verification.json |
| Field danh mục | 74/74 tham chiếu trang đúng với PDF; mục lục có nội dung cache sẵn | check_fields_week9.py; audit_week9/field_checks.json |
| Phân trang | 93 trang toàn quyển; mở đầu bắt đầu ở trang vật lý 9; phần đánh số Ả Rập 85 trang kể cả tài liệu tham khảo | PyMuPDF; audit_week9/pdf_review.json |
| Giới hạn trang | Nội dung chính đến hết Kết luận là 82 trang; tổng 93 trang kể cả bìa, danh mục và tham khảo, dưới giới hạn 100 | PDF phân trang thực tế |
| Hình và caption | 55/55 caption hình trên trang có hình; không có hình/khối chữ ra ngoài trang; không có trang trắng | review_pages_week9.py; pdf_review.json |
| Định dạng | Times New Roman 13, thân bài giãn dòng 1,3; lề trái/phải/trên/dưới 3/2/2/2 cm; tiêu đề Times New Roman, không còn Calibri do theme | Kiểm style DOCX và font PDF |
| Bảo toàn khi cập nhật field | Nội dung thân và nội dung từng ô bảng không đổi qua LibreOffice | audit_week9/final_body_diff.txt rỗng; finalize_week9.py |
| Bản tuần 8 | SHA256 không đổi: fda5fd8388c2bbfd55c61272ec23287423eb6d4d0debdd127cc8deb8698bf885 | verification.json |
| Gói biểu đồ | ZIP mở được, chứa PNG/SVG/JSON và quality/layout của 43 UML, thêm 3 biểu đồ RQ | OUTPUT/Bo_bieu_do_tuan_9.zip |

## 3. Kiểm tra trực quan

Đã xem toàn quyển qua các contact sheet phân trang; xem PNG toàn cảnh và phóng lớn các biểu đồ lớp, tuần tự, giao tiếp, vòng đời và biểu đồ RQ. Đã sửa bố cục use case và view kiểm chứng để giảm trang ngang và đoạn văn bị tách. Hình, bảng và mục lục được kiểm tra trên bản PDF render từ Word; không chỉ dựa vào việc xuất file thành công.

PDF kiểm tra: WORK/review_week9/Bao_cao_tuan_9.pdf. Dùng số trang đọc trực tiếp từ PDF; DocumentStatistics của LibreOffice có thể giữ cache khác số trang thực tế.

## 4. Nguồn và thuật ngữ

- [x] Ghi nguồn từng thay đổi quan trọng trong 01_NGHIEN_CUU_TUAN_9.md.
- [x] Cập nhật 00_GLOSSARY.md, chữ ký mô hình và changelog.
- [x] Bản soạn, snapshot, dữ liệu chứng minh, hình và kiểm tra đều trong do_an_agentqa_v3/WORK; sản phẩm trong OUTPUT của cùng gói.
- [x] Giữ bản xuất tuần 8 và sản phẩm cũ; không sửa kho AgentQA hoặc mã skill.

## 5. Giới hạn cần biết

- Đã phân trang bằng LibreOffice, chưa kiểm trực tiếp bằng Microsoft Word trên máy khác. Mục lục và PAGEREF đã cập nhật sẵn; nếu Word phân trang khác, dùng Ctrl+A rồi F9 để cập nhật field.
- PNG/SVG theo kiểu Visual Paradigm và JSON chỉnh sửa được; không phải dự án .vpp, phù hợp phương án đã được ghi nhận trong ngữ cảnh gói.
- Không chạy lại thí nghiệm live. RQ1 còn lỗi khóa ghép cặp trong mã nguồn; báo cáo nêu rõ và không dùng thống kê 5 cặp để kết luận tương đương/không kém hơn. Chưa sửa thuật toán ứng dụng vì phạm vi công việc là báo cáo.
- Hiệu chuẩn v8 được truy vết về runbook nội bộ, không phải thí nghiệm mới; production auto-healing vẫn provisional.

## 6. Sản phẩm cuối

- OUTPUT/Bao_cao_tuan_9.docx
- OUTPUT/Bo_bieu_do_tuan_9.zip

Phase 7: đã đối chiếu lại yêu cầu gốc với sản phẩm và ghi rõ các giới hạn trên.
