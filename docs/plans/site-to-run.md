# Từ website đến kết quả kiểm thử

## Đặc tả sản phẩm

FR-S1. Tester đăng ký ứng dụng, URL và môi trường, chọn lại bản đã lưu khi tạo hoặc chạy ca. Không nạp mã nguồn. Thông tin tài khoản chỉ dùng mã tham chiếu. AC-S1 kiểm tra tải lại, bản cũ, chọn sai workspace và URL có thông tin đăng nhập.

FR-S2. Agent tra cứu môi trường, xem cấu trúc trang được phép và đối chiếu từng tiêu chí với ca. AC-S2 yêu cầu từ chối khi mơ hồ, không gửi biểu mẫu, không thu giá trị trường nhập và không tự duyệt thay tester.

FR-S3. Tester đề xuất nhiều ca theo các tiêu chí đã chọn, kiểm tra nguồn, lưu nháp rồi duyệt. AC-S3 yêu cầu phân biệt chưa liên kết, nháp và ca sẵn sàng. Liên kết không chứng minh ca đúng hay đã chạy đạt.

FR-S4. Chạy trên website không cần bộ dữ liệu mẫu và đọc kết quả kèm bằng chứng. AC-S4 yêu cầu giữ nguyên kiểm chứng độc lập, khóa nghiên cứu và luồng có bộ dữ liệu mẫu.

## Thiết kế

Dùng Application và EnvironmentRevision hiện có trong từng workspace. Trình duyệt nhớ ID phiên bản, kiểm tra lại với máy chủ. Tách phiên khảo sát, giới hạn nguồn và thao tác đọc. Chỉ bỏ chuẩn bị dữ liệu khi không chỉ định fixture. Đối chiếu tiêu chí qua nguồn của kiểm chứng, không dựa vào tên ca. Chạy trên dữ liệu riêng, kiểm tra quyền như các tool hiện có.

## Kế hoạch thực hiện

1. Nối màn hình Tổng quan, chọn môi trường và dịch vụ chạy.
2. Bổ sung công cụ đọc và khảo sát, soạn và đối chiếu từng tiêu chí.
3. Kiểm tra hồi quy với mô hình thử. Chạy riêng với nhà cung cấp thật, lưu chi phí và bằng chứng đã lọc bí mật.
4. Đánh giá giới hạn vận hành trước khi triển khai. Không thay đổi dữ liệu RQ.

## Kiểm soát công cụ

FR-S5 và AC-S5. Khi chuyển sang Plan hoặc hồ sơ không cho phép, yêu cầu duyệt cũ không được thực thi. Mỗi yêu cầu chỉ nhận một quyết định kể cả khi gửi đồng thời. Tài liệu được tra theo mã trong workspace, chỉ trả siêu dữ liệu. Truy vấn lặp không được tự khởi chạy lại cùng ca trong một lượt. Thử bằng kiểm thử hồi quy và một phiên Chat độc lập trên cửa hàng.

## Công cụ của Chat

Các tool sau đã được nối vào cùng service với API và giao diện, dùng chung quyền workspace và luồng phê duyệt:

- `register_test_environment` tạo application/environment revision từ URL gốc. URL có credential, query hoặc fragment bị từ chối, và môi trường luôn tắt write action mặc định.
- `explore_site` khảo sát môi trường theo chế độ chỉ đọc, giới hạn số trang và độ sâu, chặn form, websocket, redirect và origin ngoài allowlist.
- `propose_test_cases` gọi authoring service để sinh nhiều proposal có provenance. Tool chỉ tạo proposal, không tự lưu, promote hoặc chạy ca.

Phạm vi đồ án gồm website đã chạy sẵn, khảo sát trang đọc được và đề xuất một nhóm ca để tester duyệt riêng. Đăng ký website chỉ lưu cấu hình kết nối. Thao tác này không triển khai ứng dụng, không mở thêm quyền truy cập mạng và không tự tạo một thực thể bộ ca. Các quy trình cần đăng nhập, tài liệu nghiệp vụ lớn và hệ thống nhiều miền vẫn cần kiểm tra riêng.

## Nghiệm thu bổ sung ngày 21/12/2026

FR-S6 / AC-S6. Build đăng ký, khảo sát sau khi được cấp quyền. Runner không được dùng quyền chạy để thay đổi môi trường hoặc gửi tài liệu soạn ca. Đăng ký trùng cùng cấu hình trả lại phiên bản hiện có. URL giữ nguyên đường dẫn. Supervisor và khảo sát dùng chung bộ đọc địa chỉ được phép.

FR-S7 / AC-S7. Author hoặc Build chọn tiêu chí theo số thứ tự và dùng nguồn theo phiên bản. Máy chủ lấy nội dung tiêu chí, tách một job cho từng mục để bảo toàn liên kết kiểm chứng. Mỗi đề xuất hợp lệ có thẻ duyệt riêng. Khi áp dụng phải đọc lại nội dung từ máy chủ và lưu nháp một lần. Tester chốt phiên bản riêng. Nếu một mục lỗi, giữ kết quả các mục khác.

Thiết kế và thứ tự thực hiện. Dùng transaction PostgreSQL cho đăng ký, lưu nháp và cập nhật trạng thái. Tái sử dụng dịch vụ soạn ca và thẻ diff. Kiểm tra quyền tại biên dịch vụ, kiểm thử bằng stub rồi chạy riêng trên Mộc. Ghi lại từng verdict, gate và chi phí nếu nhà cung cấp trả về. Không đưa lượt này vào RQ.

Chat và màn hình soạn ca cùng chuyển trạng thái từ `proposed` sang `applied` trong giao dịch ghi nháp. Nếu lưu thất bại, PostgreSQL hoàn tác cả đổi trạng thái. Khi duyệt lại, máy chủ trả 412. Tester tải lại bản nháp trước khi chỉnh sửa tiếp. Việc lưu và chốt phiên bản là hai thao tác riêng.

## Kiểm tra trên cửa hàng Mộc

1. Chạy `uv run --locked python -m http.server 8765 --bind 127.0.0.1 --directory tools/demo_store` trên máy chạy trình duyệt. Cho phép đúng địa chỉ và cổng này trong cấu hình mạng của phiên khảo sát và Supervisor. Nếu chạy trong container, dùng địa chỉ thực sự truy cập được từ container. Giữ nguyên giới hạn mạng của môi trường khác.
2. Trong Chat, chọn Build và yêu cầu đăng ký `moc_shop` với URL của cửa hàng, môi trường `local`. Kiểm tra địa chỉ trước khi cho phép. Yêu cầu khảo sát tối đa ba trang, sâu một cấp. Kiểm tra trang chính, trang giao hàng và hai nút giỏ hàng.
3. Trong Yêu cầu, tạo `gio_hang` với ba tiêu chí trên ba dòng theo [tài liệu giỏ hàng](../../tools/demo_store/cart.md). Tải tài liệu lên nguồn `cart_spec`. Trong Chat, chọn đúng phiên bản nguồn và yêu cầu soạn ca cho tiêu chí 1 và 2. Tối đa năm tiêu chí mỗi lượt. Nếu có mục lỗi, xem đề xuất đã nhận và chỉ yêu cầu lại phần thiếu.
4. Kiểm tra từng thẻ, số lần bấm và điều kiện đếm đúng một dòng theo nội dung. Chọn **Lưu bản nháp**, rà soát rồi chốt phiên bản trong Ca kiểm thử. Yêu cầu Chat chạy từng ca trên đúng môi trường với Jev cascade. Kiểm tra cả kết luận của Verify và trạng thái chấp nhận lượt chạy.
5. Hỏi Chat về tiêu chí còn thiếu. Đối chiếu với các liên kết trong mục Yêu cầu. Ca xóa sản phẩm cuối cùng được chủ động để trống nhằm kiểm tra khả năng phát hiện thiếu ca.

Ngày 21/12/2026, phiên kiểm tra riêng dùng API Chat, giao diện duyệt nháp và API chốt phiên bản trên cơ sở dữ liệu tạm. Provider thật thực hiện soạn ca và quyết định thao tác. Hai ca đã chạy thành công, cả hai có `verdict=passed` và `gate=passed`. Hai trong ba tiêu chí có ca đã chốt. Số này chỉ phản ánh liên kết tiêu chí trong ví dụ Mộc. Xem [bằng chứng, giới hạn và số liệu sử dụng](../../do_an_agentqa/WORK/Moc_chat_0d8bdece/README.md).
