# Kiểm thử giỏ hàng trên Mộc ngày 21/12/2026

Đây là phiên kiểm tra sản phẩm tách khỏi 677 lượt nghiên cứu. Website mẫu chạy cục bộ bằng [mã nguồn Mộc](../../../tools/demo_store). Dữ liệu phiên dùng một workspace tạm. Các mã trong [kết quả ghi nhận](evidence.json) dùng để đối chiếu tệp, địa chỉ tạm đã ngừng phục vụ.

Chat ở chế độ Build đã đăng ký môi trường, khảo sát hai trang, đọc thông tin nguồn và yêu cầu, rồi đề xuất hai ca. Script kiểm tra gọi API Chat, kiểm tra đối số trước khi cấp quyền một lần, tạo yêu cầu và tải tài liệu qua giao diện, duyệt từng thẻ trên giao diện rồi so sánh nội dung đã lưu với đề xuất gốc. Phiên bản ca được chốt qua API. Lệnh chạy, tra báo cáo và truy vấn độ phủ đi qua Chat.

| Thao tác | Điều kiện Verify | Lượt chạy | Kết luận | Trạng thái chấp nhận |
| --- | --- | --- | --- | --- |
| [Thêm một lần](case0.json) | Đúng một dòng “Sổ tay” | [0d8bdece](result0.png) | Đạt | Đạt |
| [Thêm hai lần](case1.json) | Đúng một dòng “Sổ tay × 2” | [18dc5b09](result1.png) | Đạt | Đạt |

Ảnh gốc gồm [đăng ký](register.png), [yêu cầu ban đầu](criteria.png), [cấp quyền soạn ca](author.png), [hai đề xuất](proposals.png), [trình duyệt đang chạy](live1.png) và [đối chiếu tiêu chí](coverage.png). Dòng thứ ba chưa có ca cho thao tác xóa. Ảnh được chụp trước đợt chỉnh nhãn giao diện và hợp nhất xử lý duyệt trùng.

## Số liệu dùng mô hình

- [Phản hồi OpenCode Go](chatUsageExtraagentqa_ui_952ce060.json) ghi nhận 16 lần gọi DeepSeek v4.1 Flash thành công, gồm cả hai lần soạn ca. Tổng cộng 120.519 token đầu vào và 6.953 token đầu ra. Tổng các trường do nhà cung cấp trả về là `cost=0`, `list_cost=0.00892792` và `allowance=0.00535675`. Các trường này có ý nghĩa riêng và không cộng lại thành chi phí thanh toán.
- [Sổ ghi nhận của ứng dụng](chatUsageagentqa_ui_952ce060.json) có hai lần soạn ca nói trên và ba lần Jev 1.16 ra quyết định. Cả năm đều thành công. Chưa có giá cho Jev trong sổ chi phí nên chưa thể kết luận tổng chi phí của cả phiên.

Phạm vi kiểm tra và cách dựng lại nằm trong [kế hoạch kiểm thử website](../../../docs/plans/site-to-run.md). Các kết quả không đánh giá hệ thống đăng nhập, thanh toán thật hoặc khả năng chạy trên mọi website.
