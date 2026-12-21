# Soạn ca từ yêu cầu và dừng sau khi kiểm tra kết quả

## Đặc tả sản phẩm

- AC1. Từ mục tiêu, kỳ vọng và tài liệu đã trích xuất, người dùng nhận được đề xuất đúng cấu trúc có nguồn truy nguyên được. Chỉ đề xuất qua kiểm tra mới được áp dụng vào bản nháp. Không tự duyệt hoặc tự chạy.
- AC2. Với ca tuần tự kết thúc bằng một điểm kiểm tra, thực hiện cả bước chờ đã khai báo. Chỉ kết thúc sớm khi các thao tác đã thành công theo thứ tự và kết quả kiểm tra mới nhất đáp ứng các điều kiện bắt buộc với đủ bằng chứng.
- AC3. Lỗi nhà cung cấp, lần chuyển mô hình dự phòng đã xảy ra, thiếu bằng chứng và sai điều kiện vẫn chịu quy tắc kiểm chứng và xét duyệt cũ. Giữ nguyên khóa thực nghiệm và dữ liệu lịch sử.

## Thiết kế

Platform cung cấp mẫu đề xuất phù hợp hợp đồng case/1. Máy chủ tạo tham chiếu từ dữ liệu người dùng và từng đoạn tài liệu, gắn nguồn được chọn trước khi kiểm tra kiểu và biên dịch. Không yêu cầu mô hình tính mã băm. Giữ khả năng đọc đề xuất đầy đủ từ bộ tích hợp cũ.

Agent dùng thứ tự thao tác đã hoàn tất để nhận diện bước chờ không cần chọn phần tử. Bước này vẫn qua bộ thực thi, giới hạn bước, lịch sử và đánh giá điểm kiểm tra. Nếu đủ điều kiện, vòng lặp trả kết quả cho Verify mà không yêu cầu thêm quyết định. Luồng phân nhánh hoặc có vòng lặp tiếp tục dùng chính sách hiện hành. Verify và quy tắc strict không đổi.

## Kế hoạch và nghiệm thu

1. Tái hiện lỗi cấu trúc và ghi nhận vị trí chuyển mô hình với dữ liệu Taskboard tổng hợp.
2. Thêm kiểm thử tự động ngoại tuyến cho ánh xạ nguồn, mẫu đề xuất, bước chờ, kết quả thay đổi sau khi chờ và trường hợp đã chuyển mô hình.
3. Kiểm tra độc lập trên môi trường cục bộ với API thật khi được phép. Đối chiếu mã lượt, số lần tạo việc, kết quả điều kiện, trạng thái suy giảm và lý do duyệt. Không gộp lượt minh họa vào bộ đo nghiên cứu đã chốt.

## Hành vi đã kiểm chứng

Trong mẫu `authoring/propose@2`, tên `input_spec` trỏ tới mục tiêu và kỳ vọng do người dùng nhập. Mỗi đoạn được trích xuất có một mã dạng `doc_1_1` trong phạm vi yêu cầu hiện tại. Máy chủ lấy mã băm tệp, vị trí đoạn và mã băm nội dung từ dữ liệu đã chọn. Đề xuất phải qua cả kiểm tra kiểu và biên dịch trước khi người kiểm thử có thể áp dụng. Trạng thái sẵn sàng của phiên bản chỉ chứng minh ca đã được chốt.

Ở ca tuần tự, bộ thực thi chờ theo khai báo nếu bước tiếp theo là `wait` chỉ đọc và không có phần tử đích. Sau mỗi thao tác, kết quả và biên nhận của điểm kiểm tra cuối phải được cập nhật. Nếu không nhận được dữ liệu mới, kết quả trước bước chờ không đủ để xác nhận hoàn thành. Việc dừng vòng lặp không xóa cờ `degraded` của các bước trước. Verify vẫn quyết định kết luận và áp dụng quy tắc duyệt.

Kiểm tra lại bằng `uv run --locked pytest -q tests/agent/test_agent_runner.py tests/platform/test_authoring.py`. Các kiểm thử này dùng mô hình giả lập. Trong lần kiểm tra riêng qua OpenCode Go, DeepSeek V4.1 Flash 1214 đã tạo đề xuất có nguồn, áp dụng được vào bản nháp và chốt thành phiên bản 1. Với ca Taskboard đã chuẩn bị, Jev 1.16 thực hiện năm quyết định, ứng dụng ghi nhận đúng một lần tạo việc và lượt chạy qua quy tắc strict. Hai kết quả này kiểm chứng hai luồng độc lập.
