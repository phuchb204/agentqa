# Tập demo AgentQA với Jev

Buổi kiểm tra ngày 21/12/2026 dùng dữ liệu tạm trên máy phát triển. Các mã lượt chạy và ảnh trong thư mục này dùng để đối chiếu sau khi workspace đóng. Cần mở đúng dự án và kiểm tra lại kết nối trước khi trình chiếu.

## Kịch bản chính trên Taskboard

1. Kiểm tra Taskboard, worker, trình duyệt và hai kết nối mô hình đang hoạt động. Chọn dự án có ca `taskboard_create_item` đã chốt và môi trường Taskboard có dữ liệu mẫu. Mở Chat ở chế độ Build. Nếu có nhiều môi trường, ghi rõ mã phiên bản cần dùng.
2. Khi dự án có đúng một môi trường, dùng câu đã kiểm tra bên dưới.

> Gọi start_case_run đúng một lần cho ca taskboard_create_item với policy jev_cascade trên môi trường duy nhất của dự án. Dùng dữ liệu mẫu đã cấu hình sẵn cho item_name và tài khoản. Để hệ thống hiện thẻ duyệt. Sau khi chạy, chỉ trả mã lượt chạy.

3. Đối chiếu tên ca, môi trường và chính sách trên [thẻ duyệt](permission0.png). Chọn **Cho phép lần này**. Mở thẻ lượt chạy. Nếu lượt chạy đã kết thúc, mở thẳng [báo cáo](report0.png).
4. Chỉ vào điều kiện `item_exists_once`. Số dòng mong đợi bằng 1 và số dòng quan sát được bằng 1. Kiểm tra riêng kết luận và trạng thái chấp nhận của lượt đang trình chiếu.

**Cách giới thiệu Decision Model.** AgentQA liệt kê những thao tác có thể thực hiện trên các phần tử của trang. Jev chọn một phương án trong tập đó hoặc báo thiếu ngữ cảnh. Khi cấu hình cho phép, hệ thống có thể chuyển bước khó sang LLM. Sau khi trình duyệt thao tác, Verify kiểm tra số dòng thực tế. Nhóm thiết kế và đánh giá cách phối hợp các thành phần này.

Nếu Chat hỏi lại bằng lời, kiểm tra đã có yêu cầu duyệt hoặc mã lượt chạy chưa. Khi chưa có, xác nhận dùng dữ liệu của môi trường và yêu cầu gọi công cụ trong chính cuộc trò chuyện đó. Tránh gửi lại lệnh chạy khi đã có mã. Khi mạng hoặc provider gián đoạn, dùng ảnh gốc và giới thiệu rõ đây là lượt đã chạy trước buổi bảo vệ.

## Kết quả kiểm tra lặp

| Cách kiểm tra | Kết quả | Dữ liệu |
| --- | --- | --- |
| Taskboard tạo việc, gửi phiên bản ca qua API | 3/3 đạt, 9,95 đến 11,87 giây | [Kết quả](runs.json) |
| Mộc thêm một lần, gửi phiên bản ca qua API | 3/3 đạt, 2,83 đến 3,37 giây | [Ca thứ nhất](../Moc_chat_0d8bdece/case0.json) |
| Mộc thêm hai lần, gửi phiên bản ca qua API | 3/3 đạt, 3,44 đến 4,90 giây | [Ca thứ hai](../Moc_chat_0d8bdece/case1.json) |
| Taskboard, nhập câu lệnh trên trong ba phiên Chat và duyệt trên giao diện | 3/3 đạt, mở được báo cáo | [Các phiên và mã lượt chạy](explicit_turns.json) |
| Taskboard, câu yêu cầu xin phép trước khi chạy, không chỉ định dữ liệu mẫu | 0/3 hiện thẻ trong 90 giây. Chưa khởi chạy ca | [Các lần chờ](natural_turns.json) |

Mỗi lượt đã khởi chạy đều có `verdict=passed` và `gate=passed`. Thời gian API tính từ lúc gửi lệnh đến lúc nhận trạng thái cuối, không bao gồm thời gian trò chuyện. Chưa kiểm tra lặp việc sinh ca mới, phục hồi khi giao diện thay đổi hay tài khoản trên máy trình chiếu. Kết quả tập demo không thuộc 677 lượt nghiên cứu.

## Mô hình và chi phí

- [Chín lượt qua API](run_calls.json) có 24 lần Jev 1.16 ra quyết định. [Ba lượt từ Chat](explicit_decisions.json) có thêm 15 lần. Cả 39 lần đều thành công, không có lời gọi LLM dự phòng trong sổ quyết định. Ứng dụng chưa ghi nhận giá Jev.
- DeepSeek v4.1 Flash xử lý hội thoại. [Câu lệnh đã kiểm tra](explicit_chat.json) có 10 phản hồi, tổng `list_cost=0.00427490`. [Cách hỏi xin phép](natural_chat.json) có 8 phản hồi, 6 phản hồi có thông tin giá với tổng `list_cost=0.00442952`. Trường `cost` bằng 0 ở các phản hồi có giá. Chưa đủ dữ liệu để tính tổng tiền của buổi thử.

## Kiểm tra bố cục trang Tổng quan

Ô chọn và nút **Khảo sát website** cùng cao 34 px, thẳng hàng trên cửa sổ [1366 px](layout_1366.png), [1024 px](layout_1024.png) và [768 px](layout_768.png). Tại [390 px](layout_390.png), nút tự xuống hàng. Các ảnh từ 1024 px trở xuống dùng tên giả lập dài để kiểm tra việc thu gọn nhãn.
