# CHƯƠNG 3. PHÂN TÍCH VÀ THIẾT KẾ HỆ THỐNG

Chương này trình bày quá trình phân tích yêu cầu, thiết kế chi tiết và triển khai nền tảng AgentQA dựa trên kiến trúc đề xuất ở §1.5 và các công nghệ đã phân tích ở Chương 2. Nội dung chương lần lượt đi qua phân tích yêu cầu cùng tác nhân, ca sử dụng (§3.1); thiết kế hệ thống với kiến trúc tổng thể, các sơ đồ lớp, hoạt động và tuần tự của modul chạy ca, hợp đồng dữ liệu, thiết kế chi tiết ba lớp chức năng, các thuật toán quyết định và thiết kế lưu trữ dữ liệu (§3.2); triển khai hệ thống trong môi trường và công cụ cụ thể (§3.3); bộ kịch bản kiểm thử cùng hệ thống sinh dữ liệu đột biến giao diện (§3.4); và phương pháp thực nghiệm nhằm trả lời ba câu hỏi nghiên cứu RQ1–RQ3 (§3.5).

## 3.1. Phân tích yêu cầu

### 3.1.1. Yêu cầu chức năng

Yêu cầu chức năng của nền tảng được xác định trực tiếp từ phát biểu bài toán ở §1.2.1 và các yêu cầu đối với lời giải ở §1.2.2, đối chiếu với đặc thù của hoạt động kiểm thử: mỗi kịch bản phải có mục tiêu rõ ràng, điều kiện kiểm chứng cụ thể và kết luận đạt hoặc không đạt dựa trên bằng chứng trên giao diện. Bảng 3.1 liệt kê mười nhóm yêu cầu chức năng của nền tảng.

[[TABLE]]
caption: Bảng 3.1. Yêu cầu chức năng của nền tảng AgentQA
source: Nhóm thực hiện
widths: 1.8, 4.5, 9.7
| Mã | Yêu cầu | Mô tả |
|---|---|---|
| FR-01 | Nạp ca kiểm thử | Đọc ca kiểm thử từ tệp YAML gồm tên ca, trang bắt đầu, mục tiêu tiếng Việt, ngân sách số bước và danh sách điều kiện kiểm chứng |
| FR-02 | Quan sát trang | Trích xuất địa chỉ, tiêu đề, danh sách phần tử tương tác và văn bản hiển thị của trang, đóng gói thành ảnh chụp quan sát theo ngân sách định trước |
| FR-03 | Ra quyết định hành động | Sinh hành động kế tiếp từ mục tiêu, ảnh chụp quan sát và lịch sử các bước; hỗ trợ hai chính sách cắm được: LLM thuần và cascade Jev – LLM |
| FR-04 | Thực thi hành động | Thao tác trên trình duyệt thật (điều hướng, nhấn, nhập văn bản), giới hạn thời gian chờ mỗi hành động và không làm dừng toàn bộ kịch bản khi một bước lỗi |
| FR-05 | Kiểm chứng độc lập | Chạy các điều kiện kiểm chứng sau khi agent kết thúc (văn bản hiển thị, địa chỉ chứa chuỗi) và kết luận đạt hoặc không đạt dựa trên bằng chứng |
| FR-06 | Ghi bản ghi lần chạy | Ghi từng bước gồm hành động, kết quả, lỗi, thời gian, token và kích thước quan sát; ghi kết quả kiểm chứng, tổng hợp token, chi phí, thời gian cùng phiên bản mô hình và prompt |
| FR-07 | Sinh biến thể giao diện | Áp các thay đổi khai báo trước (đổi mã định danh, đổi nhãn, đổi cấu trúc cục bộ) lên bản sao ứng dụng mẫu, kèm đáp án chuẩn cho từng biến thể |
| FR-08 | Tự phục hồi định vị | Khi bộ định vị cũ không còn tìm thấy phần tử, tìm lại theo tương đồng ngữ nghĩa, leo thang khi không đủ tự tin và ghi nhận kết quả phục hồi để đo lường |
| FR-09 | Cấu hình linh hoạt | Điều khiển hành vi nền tảng qua biến môi trường: chọn chính sách, điểm cuối và mô hình, các ngưỡng quyết định |
| FR-10 | Tổ chức thí nghiệm | Chạy ca kiểm thử theo ma trận cấu hình (chính sách × chế độ quan sát × phiên bản giao diện) và tổng hợp bản ghi thành số liệu so sánh |
[[/TABLE]]

Ba nhóm yêu cầu giữ vai trò trung tâm. Nhóm thứ nhất là vòng lặp agent (FR-01 đến FR-04): nền tảng phải tự chủ hoàn thành mục tiêu từ mô tả ngôn ngữ tự nhiên trên trình duyệt thật. Nhóm thứ hai là kiểm chứng và phục hồi (FR-05, FR-07, FR-08): kết luận kiểm thử do tầng kiểm chứng độc lập quyết định, và hệ thống phải chống chịu khi giao diện thay đổi. Nhóm thứ ba là đo lường và mở rộng (FR-06, FR-09, FR-10): mọi lần chạy đều để lại bản ghi có cấu trúc phục vụ phân tích định lượng, và hệ thống đủ linh hoạt để chạy các cấu hình thí nghiệm khác nhau trên cùng một bộ kịch bản.

### 3.1.2. Yêu cầu phi chức năng

Bên cạnh chức năng, chất lượng của nền tảng được ràng buộc bởi các yêu cầu phi chức năng xuất phát từ mục tiêu nghiên cứu: kết quả phải đáng tin cậy, chi phí vận hành phải kiểm soát được và thí nghiệm phải tái lập được. Bảng 3.2 tổng hợp các yêu cầu phi chức năng chính.

[[TABLE]]
caption: Bảng 3.2. Yêu cầu phi chức năng của nền tảng AgentQA
source: Nhóm thực hiện
widths: 1.8, 3.5, 10.7
| Mã | Yêu cầu | Mô tả |
|---|---|---|
| NFR-01 | Tính đúng đắn | Hạn chế kết luận đạt giả không có bằng chứng; khi không đủ tự tin hoặc dữ liệu bất thường, hệ thống chuyển sang phương án dự phòng thay vì hành động liều lĩnh (fail-closed) |
| NFR-02 | Tính ổn định | Chống chịu thay đổi giao diện ở mức độ nhất định thông qua phục hồi định vị có kiểm soát; hạn chế tối đa phục hồi sai dẫn đến kết luận sai |
| NFR-03 | Chi phí và hiệu năng | Hoạt động trong ngân sách cứng về số bước và kích thước quan sát; ghi nhận token, chi phí và thời gian theo từng bước và toàn ca |
| NFR-04 | Khả năng tái lập | Ghi vết phiên bản mô hình và prompt của từng lần chạy; ghim phiên bản mô hình quyết định; ứng dụng mẫu và các biến thể được cố định trong kho mã |
| NFR-05 | Khả năng đo lường | Bản ghi lần chạy có lược đồ chuẩn hóa, đủ trường để tính các chỉ số phục vụ ba câu hỏi nghiên cứu |
| NFR-06 | Khả năng bảo trì và mở rộng | Ranh giới giữa các mô-đun được cưỡng chế tự động; hợp đồng dữ liệu dùng chung đóng băng; chính sách quyết định cắm được để so sánh nhiều phương án |
| NFR-07 | An toàn | Coi nội dung trang là dữ liệu thuần túy; giới hạn tập hành động cho phép; không đưa khóa truy cập mô hình vào mã nguồn |
| NFR-08 | Tương thích môi trường | Chạy được trên Windows và Linux; không yêu cầu GPU; mô hình được truy cập qua API |
| NFR-09 | Kiểm thử tự động | Bộ kiểm thử chạy không gọi API thật nhờ mô hình giả lập; quy trình tích hợp liên tục chạy kiểm thử cùng các kiểm tra chất lượng mã |
[[/TABLE]]

Hai ràng buộc xuyên suốt toàn bộ thiết kế là ngân sách và tái lập. Ngân sách thể hiện ở ba điểm: kích thước quan sát tối đa 8 KB mỗi bước, số bước tối đa mỗi ca (mặc định 20) và các ngưỡng tự tin của chính sách quyết định. Tái lập thể hiện ở việc mọi thành phần có thể thay đổi kết quả — phiên bản mô hình, phiên bản prompt, ứng dụng mẫu, biến thể giao diện — đều được ghim và ghi vết trong từng lần chạy.

### 3.1.3. Tác nhân và ca sử dụng

Nền tảng phục vụ hai nhóm tác nhân người. Người kiểm thử mô tả kịch bản bằng ngôn ngữ tự nhiên, chạy ca và đọc kết luận; đây là tác nhân sử dụng chính. Kỹ sư phát triển nền tảng và nhà nghiên cứu thực nghiệm sử dụng các khả năng mở rộng: sinh biến thể giao diện, cấu hình chính sách, chạy ma trận thí nghiệm và phân tích bản ghi. Về phía hệ thống, nền tảng tương tác với hai nhóm dịch vụ ngoài: ứng dụng web mục tiêu (ứng dụng mẫu cùng các biến thể của nó) và các dịch vụ mô hình qua API (mô hình ngôn ngữ và mô hình quyết định Jev). Hình 3.1 biểu diễn sơ đồ ca sử dụng tổng thể.

[[FIG]]
path: diagrams/png/h3_1_usecase.png
caption: Hình 3.1. Sơ đồ ca sử dụng của nền tảng AgentQA
source: Nhóm thực hiện
[[/FIG]]

Bảng 3.3 liệt kê các ca sử dụng chính cùng tác nhân tương ứng. Các ca sử dụng UC-01 đến UC-03 thuộc luồng sử dụng cơ bản của người kiểm thử; UC-04 đến UC-07 phục vụ nghiên cứu và đánh giá định lượng.

[[TABLE]]
caption: Bảng 3.3. Tác nhân và ca sử dụng chính
source: Nhóm thực hiện
widths: 1.6, 4.0, 3.0, 7.4
| Mã | Ca sử dụng | Tác nhân | Mô tả |
|---|---|---|---|
| UC-01 | Chạy ca kiểm thử từ mô tả tự nhiên | Người kiểm thử | Nạp ca YAML và để agent tự hoàn thành mục tiêu trên trình duyệt thật |
| UC-02 | Theo dõi quá trình chạy | Người kiểm thử | Chạy ở chế độ hiển thị trình duyệt để quan sát từng bước khi cần gỡ lỗi |
| UC-03 | Xem bản ghi và kết luận | Người kiểm thử, Kỹ sư | Đọc bản ghi lần chạy: chuỗi hành động, lý do, kết quả kiểm chứng, token, thời gian |
| UC-04 | Sinh biến thể giao diện | Kỹ sư | Sinh các phiên bản ứng dụng mẫu với thay đổi khai báo trước kèm đáp án chuẩn |
| UC-05 | Chạy ca trên biến thể | Kỹ sư | Chạy kịch bản trên biến thể để đo năng lực phát hiện và phục hồi định vị |
| UC-06 | Cấu hình chính sách và ngưỡng | Kỹ sư | Chọn chính sách quyết định và các ngưỡng tự tin qua biến môi trường |
| UC-07 | Chạy ma trận thí nghiệm | Kỹ sư | Chạy bộ ca theo nhiều cấu hình và tổng hợp bản ghi thành số liệu so sánh |
[[/TABLE]]

Đi kèm biểu đồ ca sử dụng, ba kịch bản đại diện dưới đây mô tả luồng chuẩn và các luồng ngoại lệ chính của nền tảng, mỗi bước ghi rõ chủ thể thực hiện (người dùng hoặc hệ thống).

**Kịch bản 1 — Chạy một ca kiểm thử thành công (UC-01, luồng chuẩn).**

1. Người kiểm thử mô tả ca bằng tệp YAML gồm tên ca, trang bắt đầu, mục tiêu tiếng Việt và các điều kiện kiểm chứng.
2. Người kiểm thử chạy lệnh `agentqa run` với đường dẫn ca và địa chỉ gốc của ứng dụng mẫu (§3.3.4).
3. Hệ thống nạp ca, khởi tạo chính sách quyết định theo cấu hình môi trường và mở trình duyệt Chromium tới trang bắt đầu.
4. Hệ thống quan sát trang và dựng ảnh chụp quan sát theo ngân sách 8 KB; ảnh chụp là đầu vào duy nhất của bước ra quyết định.
5. Hệ thống sinh hành động kế tiếp từ mục tiêu, ảnh chụp và lịch sử; nếu hành động không phải kết thúc thì thực thi trên trình duyệt và ghi kết quả bước.
6. Hệ thống lặp lại các bước quan sát và quyết định cho đến khi hành động kết thúc xuất hiện, ngân sách bước cạn hoặc gặp lỗi không phục hồi được.
7. Sau khi agent kết thúc, hệ thống chạy toàn bộ điều kiện kiểm chứng trên trạng thái trang cuối và kết luận đạt khi hội đủ ba điều kiện: agent kết thúc chủ động, mọi điều kiện đạt và không bước nào lỗi.
8. Hệ thống ghi bản ghi lần chạy, trả kết quả kèm mã thoát 0 cho người kiểm thử.

**Kịch bản 2 — Ca không đạt do bước lỗi và cạn ngân sách (UC-01, luồng ngoại lệ).**

1. Người kiểm thử chạy ca thêm hai việc liên tiếp trên ứng dụng mẫu với ngân sách 20 bước.
2. Hệ thống thực hiện vòng lặp như Kịch bản 1; đến một bước, thao tác nhấn phần tử thất bại do quá thời gian chờ 5 giây.
3. Hệ thống ghi kết quả bước thất bại kèm thông tin lỗi và tiếp tục các bước sau thay vì dừng toàn bộ kịch bản.
4. Hệ thống cạn ngân sách bước khi mục tiêu chưa hoàn thành; agent không kết thúc chủ động.
5. Hệ thống vẫn chạy điều kiện kiểm chứng và kết luận không đạt, ghi rõ nguyên nhân cạn ngân sách trong bản ghi.
6. Người kiểm thử đọc bản ghi để xác định bước lỗi, điều chỉnh mục tiêu hoặc ngân sách rồi chạy lại.

**Kịch bản 3 — Chạy ca trên biến thể giao diện (UC-04 và UC-05, luồng phục hồi).**

1. Kỹ sư khai báo đặc tả đột biến dạng JSON, ví dụ đổi mã định danh ô nhập và nút thêm việc trên trang danh sách (§3.4.2).
2. Hệ thống sinh biến thể bằng cách sao chép ứng dụng mẫu, áp tuần tự các thay đổi và kiểm tra đoạn gốc tồn tại trước khi thay; biến thể đi kèm đáp án chuẩn.
3. Kỹ sư chạy lại ca chuẩn trên biến thể; hệ thống thực hiện vòng lặp như Kịch bản 1.
4. Khi bộ định vị theo mã định danh cũ không còn tìm thấy phần tử, hệ thống trích thuộc tính ngữ nghĩa của phần tử đích từ bước trước và so khớp với các ứng viên trên trang hiện tại.
5. Nếu độ tự tin đạt ngưỡng, hệ thống tiếp tục với phần tử phục hồi được, hoàn thành kịch bản và ghi sự kiện phục hồi vào bản ghi.
6. Nếu không đủ tự tin, hệ thống leo thang tìm phương án khác; khi không phục hồi được, ca kết thúc với kết luận không đạt và kết quả được đối chiếu với đáp án chuẩn khi chấm điểm.

## 3.2. Thiết kế hệ thống

### 3.2.1. Kiến trúc tổng thể

Hệ thống được tổ chức thành năm lớp theo trách nhiệm, tương ứng với kiến trúc giải pháp đã đề xuất ở §1.5.1: lớp hợp đồng dữ liệu (contracts) định nghĩa các mô hình dùng chung; lớp mô hình (llm) chuẩn hóa việc gọi mô hình ngôn ngữ và mô hình quyết định Jev; lớp agent chứa quan sát, chính sách quyết định, thực thi và vòng lặp chạy ca; lớp kiểm chứng (verify) chạy các điều kiện kiểm chứng độc lập với agent; lớp nền tảng (platform) tổ chức lưu trữ bản ghi chạy và các thành phần đo lường. Giao diện dòng lệnh (cli) là điểm vào duy nhất của hệ thống. Hình 3.2 mô tả kiến trúc tổng thể cùng quan hệ phụ thuộc giữa các lớp.

[[FIG]]
path: diagrams/png/h3_2_architecture.png
caption: Hình 3.2. Kiến trúc tổng thể nền tảng AgentQA
source: Nhóm thực hiện
[[/FIG]]

Quan hệ phụ thuộc giữa các lớp được quy định tường minh và kiểm tra tự động trong quy trình tích hợp liên tục. Lớp hợp đồng dữ liệu là lớp lá, không phụ thuộc lớp nào khác. Lớp mô hình chỉ được phụ thuộc lớp hợp đồng. Hai lớp agent và kiểm chứng chỉ được phụ thuộc hợp đồng và mô hình, đồng thời không được phụ thuộc lẫn nhau. Lớp nền tảng và giao diện dòng lệnh được phụ thuộc tự do. Quy tắc này cho phép ba nhóm thành viên phát triển song song trên cùng một kho mã mà không chặn nhau: hợp đồng dữ liệu đóng băng làm mặt tiếp giáp chung, còn thành phần kiểm chứng được truyền vào vòng lặp chạy ca qua tham số thay vì import trực tiếp.

Quy tắc trên được cụ thể hóa bằng hai biểu đồ lớp thiết kế. Hình 3.3 trình bày modul chạy ca với vòng lặp ở vai trò điều phối, giữ liên kết tới mô-đun quan sát, giao diện chính sách, mô-đun thực thi và mô-đun kiểm chứng; giao diện dòng lệnh giữ liên kết tới vòng lặp và kho bản ghi; mọi lớp chức năng đều trao đổi qua gói hợp đồng dữ liệu và tương tác với trình duyệt Chromium — hệ thống ngoài. Hình 3.4 đi sâu vào tầng chính sách và tầng mô hình: hai hiện thực của giao diện chính sách cùng các adapter gọi mô hình ngôn ngữ và mô hình quyết định Jev với quan hệ thực thi giao diện giữa chúng (§3.2.3).

[[FIG]]
path: diagrams/png/h3_3_class_design.png
caption: Hình 3.3. Sơ đồ lớp thiết kế modul chạy ca kiểm thử
source: Nhóm thực hiện
[[/FIG]]

Luồng thực thi một lần chạy ca kiểm thử gồm sáu bước (Hình 3.5). Vòng lặp của lớp agent nạp ca kiểm thử từ tệp YAML và khởi tạo chính sách theo cấu hình môi trường, sau đó mở trình duyệt Chromium — đối tượng kiểm thử bên ngoài hệ thống — tới trang bắt đầu. Trong mỗi bước, vòng lặp phối hợp ba mô-đun còn lại của lớp agent: mô-đun quan sát dựng ảnh chụp trạng thái trang theo ngân sách, mô-đun chính sách sinh hành động kế tiếp, mô-đun thực thi biến hành động thành thao tác trên trình duyệt; kết quả từng bước được ghi vào lịch sử. Khi agent kết thúc, mô-đun kiểm chứng chạy toàn bộ điều kiện kiểm chứng trên trang. Kết luận đạt khi agent kết thúc chủ động, mọi điều kiện kiểm chứng đều đạt và mọi bước đều thành công. Cuối cùng, bản ghi lần chạy được lưu vào tầng đo lường để phân tích. Sơ đồ tuần tự dưới đây thể hiện thứ tự thông điệp giữa các lớp trong cùng luồng thực thi.

Trong sơ đồ (Hình 3.5), tên thông điệp trùng với tên phương thức đã thiết kế ở Hình 3.3: `load_case()` nạp ca kiểm thử, `build_policy()` khởi tạo chính sách theo cấu hình, `observe()` dựng ảnh chụp quan sát, `decide()` sinh hành động kế tiếp, `execute()` thao tác trên trình duyệt, `record_step()` ghi kết quả bước, `check_all()` chạy các điều kiện kiểm chứng và `save()` lưu bản ghi; các khối kích hoạt trong biểu đồ tuần tự thể hiện phạm vi và khoảng thời gian hoạt động của từng phương thức.

[[FIG]]
path: diagrams/png/h3_4_class_policy.png
caption: Hình 3.4. Sơ đồ lớp tầng chính sách và tầng mô hình
source: Nhóm thực hiện
[[/FIG]]

[[FIG]]
path: diagrams/png/h3_6_sequence.png
caption: Hình 3.5. Sơ đồ tuần tự chức năng chạy một ca kiểm thử
source: Nhóm thực hiện
scale: 0.92
[[/FIG]]

### 3.2.2. Hợp đồng dữ liệu dùng chung

Hợp đồng dữ liệu là mặt tiếp giáp giữa các lớp: mọi dữ liệu trao đổi giữa quan sát, chính sách, thực thi, kiểm chứng và đo lường đều được định nghĩa bằng các mô hình Pydantic v2 đặt tại một lớp riêng. Cách tổ chức này mang lại ba lợi ích. Thứ nhất, ranh giới mô-đun được cưỡng chế bằng kiểu dữ liệu, giảm lỗi tích hợp khi ba nhóm phát triển độc lập. Thứ hai, mọi bản ghi đầu ra tuân theo một lược đồ duy nhất nên phân tích số liệu chỉ cần xử lý một định dạng. Thứ ba, hợp đồng được quản lý theo nguyên tắc tương thích ngược: một trường mới chỉ được thêm kèm giá trị mặc định để các bản ghi cũ vẫn đọc được, chẳng hạn trường chi phí `cost_usd` được bổ sung vào mô hình tổng hợp số liệu mà không thay đổi cấu trúc còn lại. Hình 3.6 biểu diễn sơ đồ lớp các hợp đồng chính; Bảng 3.4 tóm tắt trường dữ liệu và ý nghĩa.

[[TABLE]]
caption: Bảng 3.4. Hợp đồng dữ liệu dùng chung của nền tảng
source: Nhóm thực hiện
| Mô hình | Trường chính | Ý nghĩa |
|---|---|---|
| `TestCase` | name, start_path, goal, max_steps, assertions | Ca kiểm thử đọc từ YAML: mục tiêu ngôn ngữ tự nhiên, ngân sách bước và các điều kiện kiểm chứng |
| `ObservationSnapshot` | mode, url, title, text, element_count, size_bytes, truncated | Ảnh chụp quan sát một bước: chế độ quan sát, nội dung văn bản ngữ nghĩa, thống kê kích thước và cờ cắt tỉa |
| `Action` | type, target, value, rationale | Hành động của agent (điều hướng, nhấn, nhập, kết thúc) kèm lý do quyết định phục vụ ghi vết |
| `StepResult` | index, action, ok, error, duration_ms, input_tokens, output_tokens, observation_bytes | Kết quả một bước: trạng thái thành công, lỗi, thời gian, token và kích thước quan sát |
| `AssertionSpec` / `AssertionResult` | id, kind, value, description / assertion_id, status, detail | Đặc tả điều kiện kiểm chứng (văn bản hiển thị, địa chỉ chứa chuỗi) và kết quả thực thi tương ứng |
| `MutationChange` / `MutationSpec` | kind, selector, before, after / id, variant, description, changes, ground_truth | Mô tả một thay đổi đột biến giao diện và biến thể hoàn chỉnh kèm đáp án chuẩn |
| `RunMetrics` / `RunVersions` | llm_calls, input_tokens, output_tokens, cost_usd, duration_s / app, model, prompt | Số liệu tổng hợp một lần chạy và phiên bản các thành phần ảnh hưởng kết quả |
| `RunTrace` | run_id, case_name, status, started_at, finished_at, steps, assertions, metrics, versions, error | Bản ghi hoàn chỉnh một lần chạy, là đơn vị dữ liệu trung tâm của mọi phân tích |
[[/TABLE]]

Bản ghi lần chạy là điểm hội tụ của toàn bộ hệ thống: nó tổng hợp danh sách kết quả từng bước, danh sách kết quả kiểm chứng, số liệu tổng hợp và phiên bản mô hình cùng prompt. Nhờ đó, mọi kết luận định lượng của đồ án đều có thể truy vết về bản ghi gốc và tái lập bằng cách chạy lại với cùng cấu hình.

### 3.2.3. Thiết kế lớp quan sát và chính sách (W1)

[[FIG]]
path: diagrams/png/h3_7_contracts_class.png
caption: Hình 3.6. Sơ đồ lớp các hợp đồng dữ liệu dùng chung
source: Nhóm thực hiện
[[/FIG]]

**Thiết kế quan sát.** Ảnh chụp quan sát là đầu vào duy nhất của tầng quyết định, nên thiết kế của nó hướng tới hai mục tiêu: đủ thông tin để chọn hành động và kiểm soát được kích thước ngữ cảnh. Hệ thống trích các phần tử tương tác thuộc năm loại thẻ (liên kết, nút, ô nhập, hộp chọn, vùng văn bản); mỗi phần tử được biểu diễn bằng một dòng văn bản gồm loại thẻ, mã định danh và nhãn hiển thị rút gọn theo thứ tự ưu tiên: văn bản hiển thị, giá trị, gợi ý nhập, nhãn trợ năng. Phần văn bản nhìn thấy của trang được đưa kèm để mô hình đối chiếu bằng chứng. Toàn bộ ảnh chụp được mã hóa UTF-8 và so với ngân sách cứng 8 KB; nếu vượt ngân sách, phần cuối bị cắt theo ranh giới byte an toàn và ảnh chụp được đánh dấu trạng thái cắt tỉa để tầng quyết định biết dữ liệu đã bị lược bớt. Chế độ quan sát bằng văn bản ngữ nghĩa là chế độ mặc định; chế độ quan sát bằng ảnh chụp màn hình được giữ làm đối chứng cho câu hỏi nghiên cứu RQ1 (§3.5).

**Giao diện chính sách.** Tầng quyết định được trừu tượng hóa sau một giao diện chính sách duy nhất (Hình 3.4), cho phép thay thế phương án quyết định mà không đụng tới vòng lặp agent. Mỗi lần quyết định nhận vào mục tiêu, ảnh chụp quan sát và lịch sử các bước, trả về một kết quả gồm hành động cùng các trường kế toán: số token vào và ra, chi phí, số lượt gọi mô hình, tên mô hình, cờ leo thang và độ tự tin. Cách thiết kế này biến chi phí quyết định thành dữ liệu hạng nhất của hệ thống thay vì thông tin phụ.

**Chính sách LLM thuần.** Phương án mặc định gửi mục tiêu, trạng thái trang và lịch sử bước tới mô hình ngôn ngữ theo một prompt hệ thống cố định, yêu cầu trả về đúng một đối tượng JSON mô tả hành động kế tiếp. Prompt được đánh phiên bản và ghi vào bản ghi lần chạy nhằm bảo đảm khả năng tái lập.

**Chính sách cascade Jev – LLM.** Phương án thứ hai dùng mô hình quyết định Jev cho các lựa chọn đóng và mô hình ngôn ngữ cho phần sinh văn bản, theo kiến trúc đã trình bày ở §2.4. Quy trình một bước gồm ba phần. Phần thứ nhất là bộ liệt kê ứng viên: từ danh sách phần tử trong ảnh chụp quan sát, hệ thống tách hai tập ứng viên nhấn (liên kết, nút) và ứng viên nhập (ô nhập, vùng văn bản); mỗi ứng viên được gán khóa và mô tả ngắn, bộ định vị ưu tiên mã định danh, nếu không có thì dùng nhãn hiển thị; số ứng viên mỗi tập bị chặn trần theo giới hạn kỹ thuật của Jev. Phần thứ hai là một yêu cầu Jev duy nhất cho cả bước (cơ chế fan-out): cùng một trạng thái gồm mục tiêu, nội dung trang và lịch sử, hệ thống gửi đồng thời các câu hỏi chọn hành động, chọn phần tử nhấn, chọn ô nhập, xác nhận hoàn thành mục tiêu và xác nhận bế tắc; các câu hỏi không có ứng viên tương ứng sẽ được lược bỏ. Phần thứ ba là logic ghép kết quả theo thứ tự ưu tiên an toàn:

1. Nếu xác suất hoàn thành mục tiêu đạt ngưỡng 0,8 thì kết thúc vòng lặp bằng hành động `finish`, kể cả khi mô hình đề xuất hành động khác.
2. Nếu xác suất bế tắc đạt ngưỡng 0,8 thì leo thang sang chính sách LLM.
3. Nếu mô hình chọn hành động `click` và độ tự tin chọn phần tử đạt ngưỡng 0,6 thì thực thi nhấn trực tiếp, không gọi thêm mô hình ngôn ngữ.
4. Nếu mô hình chọn hành động `fill` và độ tự tin đạt ngưỡng thì gọi mô hình ngôn ngữ với một prompt nhỏ chỉ để sinh nội dung cần gõ, sau đó thực thi nhập liệu.
5. Các trường hợp còn lại — chọn `finish` nhưng xác suất hoàn thành thấp, chọn hành động ngoài danh sách, thiếu phần tử, độ tự tin dưới ngưỡng — đều leo thang sang chính sách LLM.
6. Khi trang không có ứng viên nào, hệ thống chỉ hỏi hai câu xác nhận; nếu vẫn không thể quyết định thì leo thang.

[[FIG]]
path: diagrams/png/h3_8_cascade_flow.png
caption: Hình 3.7. Lưu đồ quyết định của chính sách cascade Jev – LLM
source: Nhóm thực hiện
[[/FIG]]

Hình 3.7 biểu diễn lưu đồ quyết định này. Hai nguyên tắc chi phối toàn bộ lưu đồ. Nguyên tắc thứ nhất là fail-closed: mọi trường hợp bất định — lỗi gọi mạng, lỗi định dạng phản hồi, giá trị xác suất ngoài khoảng hợp lệ, thiếu câu trả lời bắt buộc — đều chuyển sang phương án dự phòng là chính sách LLM thay vì hành động theo phỏng đoán; đặc biệt, thiếu câu trả lời xác nhận hoàn thành thì không được kết thúc sớm. Nguyên tắc thứ hai là ghi vết đầy đủ: mỗi quyết định lưu lại loại hành động, phần tử, độ tự tin, xác suất hoàn thành và phiên bản mô hình trong trường lý do của hành động; các bước leo thang được đánh dấu riêng kèm nguyên nhân. Token và chi phí của cả Jev lẫn mô hình ngôn ngữ được cộng dồn vào kết quả từng bước, làm cơ sở cho kế toán chi phí ở §3.2.5.

Ba ràng buộc kỹ thuật của Jev định hình các tham số thiết kế trên: mỗi câu hỏi chọn tối đa 255 phương án, trạng thái và câu hỏi giới hạn khoảng 32 nghìn token, và mô hình cần được ghim phiên bản để bảo đảm tái lập [29], [33]. Trần 255 phương án khiến các trang lớn có thể bị cắt bớt ứng viên; thiết kế chấp nhận rủi ro này và dùng tỉ lệ leo thang làm chỉ số theo dõi chất lượng bộ liệt kê (§3.5).

### 3.2.4. Thiết kế lớp kiểm chứng và phục hồi (W2)

**Tầng kiểm chứng.** Điểm khác biệt cốt lõi của nền tảng so với các agent tổng quát là kết luận kiểm thử không do agent tự tuyên bố. Sau khi vòng lặp kết thúc, tầng kiểm chứng thực thi độc lập từng điều kiện kiểm chứng khai báo trong ca trên trạng thái trang cuối cùng. Hai loại điều kiện được thiết kế: kiểm tra sự hiển thị của một chuỗi văn bản trên trang và kiểm tra địa chỉ trang chứa một chuỗi con. Mỗi điều kiện trả về một trong ba trạng thái: đạt, không đạt hoặc lỗi, kèm thông tin chi tiết để gỡ lỗi. Kết luận cuối cùng của ca chỉ là đạt khi hội đủ ba điều kiện: agent kết thúc chủ động, toàn bộ điều kiện kiểm chứng đạt và không bước nào gặp lỗi thực thi. Việc tách bạch hai pha ra quyết định và kiểm chứng — cùng với ràng buộc không phụ thuộc lẫn nhau giữa hai mô-đun — bảo đảm một agent mắc lỗi không thể tạo ra kết luận đạt giả.

**Cơ chế tự phục hồi định vị.** Khi bộ định vị của một hành động không còn tìm thấy phần tử mục tiêu — tình huống xảy ra khi giao diện thay đổi — hệ thống không dừng kịch bản ngay mà kích hoạt cơ chế phục hồi theo hướng ưu tiên ngữ nghĩa. Quy trình gồm bốn bước: phát hiện phần tử mục tiêu không còn tồn tại; trích các thuộc tính ngữ nghĩa của phần tử đích từ bản ghi bước trước (vai trò, nhãn hiển thị, văn bản, cấu trúc lân cận); so khớp với các ứng viên trên trang hiện tại theo độ tương đồng đa thuộc tính — kế thừa hướng tiếp cận của Similo [9] và có thể dùng mô hình ngôn ngữ hỗ trợ khi tín hiệu mơ hồ [10]; và chỉ chấp nhận kết quả khi độ tự tin đạt ngưỡng, nếu không thì leo thang tìm phương án khác. Ảnh chụp màn hình được giữ làm phương án dự phòng cho các phần tử thuần hình ảnh. Vì phục hồi sai — tương tác nhầm phần tử nhưng kịch bản vẫn báo đạt — nguy hiểm hơn cả việc dừng kịch bản, mỗi lần phục hồi đều được ghi thành sự kiện riêng trong bản ghi lần chạy để chấm điểm bằng đáp án chuẩn.

Toàn bộ vòng đời của một lần chạy, từ khởi tạo đến kết luận, được mô hình hóa bằng sơ đồ trạng thái ở Hình 3.8. Một lần chạy chuyển từ trạng thái đang chạy sang trạng thái kiểm chứng khi agent kết thúc chủ động hoặc cạn ngân sách; tại đây ca kết thúc ở một trong ba trạng thái đạt, không đạt hoặc lỗi — tương ứng ba giá trị của trường trạng thái trong bản ghi lần chạy. Trạng thái lỗi dành cho ngoại lệ không phục hồi được hoặc lỗi của chính tầng kiểm chứng, tách bạch với kết luận không đạt của kịch bản.

**Dữ liệu đột biến làm đáp án chuẩn.** Để đo được năng lực phục hồi, hệ thống cần nguồn thay đổi giao diện có kiểm soát và biết trước kết quả đúng. Hệ thống sinh biến thể giao diện (FR-07, §3.4.2) tạo ra các phiên bản ứng dụng mẫu bằng những thay đổi khai báo trước, mỗi biến thể đi kèm một đáp án chuẩn mô tả hành vi đúng cần giữ nguyên. Ba kết cục được tách bạch khi chấm điểm: hệ thống phát hiện đúng thay đổi, phục hồi đúng phần tử và tiếp tục hoàn thành kịch bản; phục hồi sai dẫn đến kết luận đạt giả; hoặc không phục hồi được và kịch bản không đạt. Cách đánh giá này kế thừa tinh thần của phân tích đột biến trong kiểm thử phần mềm [6] và khung đột biến DOM cho kiểm thử web [15], đồng thời bổ sung khía cạnh định lượng phục hồi sai mà các công trình khảo sát ở §1.3.3 chưa bao phủ.

### 3.2.5. Thiết kế nền tảng đo lường (W3)

[[FIG]]
path: diagrams/png/h3_9_state_run.png
caption: Hình 3.8. Sơ đồ trạng thái của một lần chạy ca kiểm thử
source: Nhóm thực hiện
[[/FIG]]

**Bản ghi lần chạy.** Đơn vị dữ liệu trung tâm của toàn bộ hệ thống đo lường là bản ghi một lần chạy. Mỗi lần chạy được định danh duy nhất theo tên ca, mốc thời gian và một hậu tố ngẫu nhiên; bản ghi lưu chuỗi bước cùng lý do quyết định, kết quả kiểm chứng, số liệu tổng hợp và phiên bản mô hình cùng prompt. Bản ghi được lưu thành tệp JSON trong thư mục riêng theo mã lần chạy, thuận tiện cho việc thu thập hàng loạt và phân tích bằng công cụ bên ngoài.

**Kế toán chi phí và thời gian.** Số liệu tổng hợp của một ca gồm số lượt gọi mô hình, tổng token vào, tổng token ra, chi phí USD và tổng thời gian. Chi phí được cộng dồn từ số liệu sử dụng do dịch vụ Jev trả về ở từng bước thay vì tính lại từ bảng giá, vì giá dịch vụ thay đổi theo thời gian và chỉ nhà cung cấp biết chính xác lượng tiêu thụ. Với nhánh chính sách LLM thuần, giao diện adapter chuẩn hóa chưa trả về trường chi phí nên nhánh này được theo dõi qua số token và thời gian. Thiết kế kế toán theo từng bước cho phép trả lời không chỉ câu hỏi "một ca tốn bao nhiêu" mà cả "chi phí tập trung ở bước nào".

**Điều phối thí nghiệm.** Ở mức vận hành thí nghiệm, nền tảng được thiết kế để chạy song song nhiều ca và nhiều cấu hình: thành phần điều phối sinh danh sách cấu hình cần chạy, phân phối cho các đơn vị thực thi độc lập, mỗi đơn vị dùng một phiên trình duyệt riêng để không ảnh hưởng lẫn nhau, và thu thập toàn bộ bản ghi về một điểm. Kết quả cuối cùng là bảng số liệu tổng hợp theo cấu hình, phục vụ phân tích ba câu hỏi nghiên cứu ở §3.5. Cách tổ chức này cũng hiện thực hóa yêu cầu tái lập: một thí nghiệm là một tập cấu hình khai báo trước, chạy bằng lệnh, cho ra bản ghi đối chiếu được giữa các lần lặp.

### 3.2.6. Thiết kế lưu trữ dữ liệu

Nền tảng không sử dụng hệ quản trị cơ sở dữ liệu quan hệ. Ba đặc điểm của bài toán dẫn tới lựa chọn này. Thứ nhất, đơn vị dữ liệu trung tâm — bản ghi một lần chạy — có cấu trúc cây tự chứa, được ghi trọn vẹn một lần khi ca kết thúc và đọc trọn vẹn khi phân tích, không phát sinh cập nhật từng phần. Thứ hai, các truy vấn phân tích đều chạy ngoại tuyến trên toàn bộ bản ghi (tổng hợp, so sánh cấu hình) thay vì truy vấn điểm theo khóa giữa nhiều thực thể như hệ thống nghiệp vụ. Thứ ba, khối lượng dữ liệu trong phạm vi thí nghiệm nằm gọn trong kho tệp, sao lưu và chia sẻ bằng công cụ tệp thông thường. Vì vậy, thiết kế lưu trữ thay thế các bước thiết kế bảng của mô hình quan hệ bằng một ánh xạ trực tiếp từ sơ đồ lớp hợp đồng (§3.2.2) sang kho tệp JSON.

Ánh xạ được quy định như sau. Mỗi bản ghi `RunTrace` tương ứng một tệp `trace.json` đặt trong thư mục riêng của lần chạy; mã lần chạy — tên ca kèm mốc thời gian và hậu tố ngẫu nhiên — vừa là tên thư mục vừa đóng vai trò khóa định danh duy nhất, không cần cột khóa riêng. Danh sách `StepResult` và `AssertionResult` lưu thành mảng con trong tệp; khối `RunMetrics` và `RunVersions` lưu thành các khối con tương ứng. Ca kiểm thử lưu dạng tệp YAML theo lược đồ `TestCase`; biến thể giao diện lưu dạng thư mục tệp tĩnh có thể tái sinh từ đặc tả JSON kèm đáp án chuẩn (§3.4.2).

Nguyên tắc loại bỏ dư thừa cũng được áp dụng tương tự thiết kế bảng: không trường nào bị lặp giữa các khối — hành động và lý do quyết định chỉ nằm trong `StepResult`, không chép lại ở cấp bản ghi. Riêng các giá trị dẫn xuất như tổng token, chi phí và thời gian được ghi sẵn trong khối `RunMetrics` thay vì tính lại khi đọc, vì chúng gắn với số liệu sử dụng và đơn giá tại thời điểm chạy nên phải bảo toàn nguyên trạng để phục vụ tái lập và đối chiếu giữa các lần chạy (§3.2.5). Cách tổ chức này giữ trọn thông tin của một lần chạy trong một tệp duy nhất, thuận tiện cho việc thu thập hàng loạt và nạp vào công cụ phân tích dạng bảng khi cần.

## 3.3. Triển khai

### 3.3.1. Môi trường phát triển và công cụ

Hệ thống được triển khai bằng Python 3.12 và công cụ quản lý gói uv, chạy được trên cả Windows và Linux, không yêu cầu GPU vì toàn bộ mô hình được truy cập qua API. Các thư viện chính gồm: Playwright bản Python ở chế độ bất đồng bộ để điều khiển trình duyệt Chromium; Pydantic v2 cho các hợp đồng dữ liệu; HTTPX để gọi dịch vụ Jev; thư viện khách tương thích chuẩn OpenAI để gọi mô hình ngôn ngữ. Chất lượng mã được kiểm soát bằng ba công cụ chạy trong quy trình tích hợp liên tục: bộ kiểm thử pytest, bộ kiểm tra mã nguồn và định dạng ruff, và bộ kiểm tra ranh giới phụ thuộc giữa các mô-đun. Bảng 3.5 liệt kê các biến môi trường cấu hình chính của hệ thống.

[[TABLE]]
caption: Bảng 3.5. Các biến môi trường cấu hình chính
source: Nhóm thực hiện
| Biến môi trường | Giá trị mặc định | Ý nghĩa |
|---|---|---|
| `AGENTQA_POLICY` | `llm` | Chọn chính sách quyết định: LLM thuần hoặc cascade Jev – LLM |
| `AGENTQA_LLM_BASE_URL` | Điểm cuối tương thích OpenAI | Địa chỉ dịch vụ mô hình ngôn ngữ |
| `AGENTQA_LLM_MODEL` | — | Tên mô hình ngôn ngữ dùng cho chính sách |
| `AGENTQA_LLM_API` | `chat` | Kiểu API gọi mô hình: chat hoặc responses |
| `AGENTQA_JEV_BASE_URL` | Điểm cuối Decisions của OpenRouter | Địa chỉ dịch vụ mô hình quyết định Jev |
| `AGENTQA_JEV_MODEL` | `typesafe/jev-1.13` | Phiên bản Jev được ghim cố định |
| `AGENTQA_JEV_GOAL_DONE_MIN` | `0.8` | Ngưỡng xác nhận hoàn thành mục tiêu |
| `AGENTQA_JEV_STUCK_MIN` | `0.8` | Ngưỡng xác nhận bế tắc để leo thang |
| `AGENTQA_JEV_CONF_MIN` | `0.6` | Ngưỡng tự tin tối thiểu cho lựa chọn hành động |
| `AGENTQA_JEV_MAX_OPTIONS` | `255` | Số phương án tối đa mỗi câu hỏi chọn |
[[/TABLE]]

### 3.3.2. Triển khai lớp agent (W1)

Lớp agent gồm năm mô-đun: quan sát, chính sách, thực thi, vòng lặp và prompt. Mô-đun quan sát truy vấn đồng thời năm loại phần tử tương tác trên trang, dựng văn bản ngữ nghĩa theo định dạng thống nhất rồi áp ngân sách 8 KB; mô-đun chính sách triển khai hai phương án quyết định sau cùng một giao diện, trong đó chính sách cascade gọi dịch vụ Jev qua một yêu cầu fan-out mỗi bước và gọi mô hình ngôn ngữ khi sinh nội dung nhập liệu hoặc khi leo thang; mô-đun thực thi ánh xạ bốn loại hành động sang API Playwright với thời gian chờ giới hạn 5 giây mỗi hành động và chuyển lỗi thực thi thành kết quả bước thất bại thay vì làm sập chương trình; mô-đun vòng lặp điều phối toàn bộ trình tự sáu bước ở §3.2.1 và chịu trách nhiệm tổng hợp số liệu token, chi phí, thời gian theo từng bước. Lịch sử bước được ghi dưới dạng các dòng văn bản ngắn (hành động, phần tử, kết quả) và đưa vào ngữ cảnh quyết định của các bước sau. Khi agent không kết thúc trong ngân sách bước, bản ghi nêu rõ nguyên nhân cạn ngân sách để phục vụ phân tích.

### 3.3.3. Triển khai lớp kiểm chứng (W2)

Mô-đun kiểm chứng triển khai hàm thực thi một điều kiện kiểm chứng trên trang và hàm chạy tuần tự danh sách điều kiện, trả về kết quả đồng bộ với đặc tả. Điều kiện văn bản hiển thị dùng cơ chế tìm theo văn bản của Playwright; điều kiện địa chỉ kiểm tra chuỗi con trong URL hiện tại; mọi lỗi tương tác trình duyệt được chuyển thành trạng thái lỗi kèm thông tin chi tiết thay vì ngoại lệ. Mô-đun này được truyền vào vòng lặp như một tham số, giữ đúng ràng buộc không phụ thuộc giữa hai lớp agent và kiểm chứng: vòng lặp chỉ biết một giao diện hàm, không biết cách cài đặt cụ thể.

### 3.3.4. Triển khai nền tảng đo lường (W3)

Mô-đun lưu trữ tạo thư mục theo mã lần chạy và ghi bản ghi dưới dạng JSON có thụt lề để con người đọc được trực tiếp khi gỡ lỗi. Giao diện dòng lệnh cung cấp lệnh chạy ca với các tham số: đường dẫn ca, địa chỉ gốc của ứng dụng mẫu, thư mục đầu ra và tùy chọn hiển thị trình duyệt; chính sách được khởi tạo theo cấu hình môi trường; mã thoát phản ánh kết quả ca để tích hợp được vào quy trình tự động. Bảng 3.6 liệt kê đầy đủ tham số của lệnh chạy ca cùng mã thoát.

[[TABLE]]
caption: Bảng 3.6. Tham số dòng lệnh và mã thoát của nền tảng
source: Nhóm thực hiện
widths: 3.5, 4.5, 2.0, 6.0
| Thành phần | Giá trị | Bắt buộc | Ý nghĩa |
|---|---|---|---|
| `agentqa run` | — | — | Lệnh chạy một ca kiểm thử |
| `--case` | Đường dẫn tệp YAML | Có | Ca kiểm thử cần chạy |
| `--base-url` | Địa chỉ gốc của ứng dụng | Có | Hệ thống nối thêm đường dẫn trang bắt đầu khai báo trong ca |
| `--out` | `experiments/runs` | Không | Thư mục ghi bản ghi lần chạy |
| `--headed` | cờ không giá trị | Không | Hiện trình duyệt khi chạy để theo dõi trực tiếp; mặc định chạy ẩn |
| Mã thoát | 0 hoặc 1 | — | 0 khi kết luận đạt; 1 khi không đạt hoặc lỗi, phục vụ tích hợp tự động |
[[/TABLE]]

Quy trình kiểm thử của nền tảng chạy toàn bộ bằng mô hình giả lập nên không tiêu tốn chi phí API; các kiểm tra ruff, định dạng và ranh giới mô-đun được thực thi cùng bộ kiểm thử trên mỗi thay đổi mã nguồn.

## 3.4. Bộ kịch bản kiểm thử và dữ liệu đột biến

### 3.4.1. Web app mẫu và bộ kịch bản chuẩn

Đối tượng kiểm thử của đồ án là một ứng dụng web mẫu tĩnh do nhóm tự phát triển gồm hai trang thuần HTML/JavaScript với dữ liệu lưu trong bộ nhớ cục bộ của trình duyệt: trang đăng nhập chỉ chấp nhận một tài khoản demo khai báo trước và hiển thị thông báo lỗi khi sai; trang danh sách việc cần làm cho phép thêm việc mới và tự chuyển về trang đăng nhập nếu chưa có phiên đăng nhập. Ứng dụng được cố định trong kho mã nên không phụ thuộc website bên ngoài — điều kiện tiên quyết để thí nghiệm tái lập được và để biến thể đột biến có đáp án chuẩn xác định.

Ca kiểm thử được mô tả bằng tệp YAML theo lược đồ gồm tên ca, trang bắt đầu, mục tiêu tiếng Việt, ngân sách bước và danh sách điều kiện kiểm chứng. Bảng 3.7 giới thiệu ba ca đại diện của bộ kịch bản chuẩn: một ca luồng nghiệp vụ đầy đủ (đăng nhập và thêm việc), một ca nhiều bước (thêm hai việc liên tiếp) và một ca kiểm tra nhánh kết luận không đạt với điều kiện kiểm chứng cố ý không bao giờ thỏa mãn.

[[TABLE]]
caption: Bảng 3.7. Ba ca kiểm thử đại diện trong bộ kịch bản chuẩn
source: Nhóm thực hiện
| Ca | Mục tiêu | Ngân sách bước | Điều kiện kiểm chứng |
|---|---|---|---|
| `login_todo` | Đăng nhập bằng tài khoản demo, thêm việc "Mua sữa" vào danh sách | 15 | Văn bản "Mua sữa" hiển thị; địa chỉ chứa `index.html` |
| `add_two_todos` | Đăng nhập bằng tài khoản demo, thêm hai việc "Việc A" và "Việc B" | 20 | Hai văn bản "Việc A" và "Việc B" cùng hiển thị |
| `fail_demo` | Đăng nhập bằng tài khoản demo | 10 | Điều kiện cố ý không thể thỏa mãn để kiểm tra nhánh kết luận không đạt |
[[/TABLE]]

### 3.4.2. Hệ thống sinh biến thể giao diện

Hệ thống sinh biến thể nhận một đặc tả JSON khai báo danh sách thay đổi, mỗi thay đổi gồm tệp nguồn, đoạn gốc và đoạn thay thế. Quy trình sinh gồm ba bước: sao chép nguyên trạng ứng dụng mẫu sang thư mục biến thể; áp tuần tự các thay đổi bằng phép thay thế chuỗi; và kiểm tra nghiêm ngặt rằng đoạn gốc phải tồn tại trước khi thay — nếu không tìm thấy, quá trình sinh dừng và báo lỗi, tránh tạo ra biến thể nửa vời. Cơ chế khai báo này cho phép bổ sung dần các dạng đột biến khác nhau: đổi mã định danh, đổi nhãn hiển thị, đổi cấu trúc cục bộ của khu vực chứa phần tử.

[[FIG]]
path: diagrams/png/h3_10_mutation_flow.png
caption: Hình 3.9. Quy trình sinh biến thể giao diện và đánh giá phục hồi
source: Nhóm thực hiện
[[/FIG]]

Biến thể đầu tiên minh họa cho cơ chế là `id-change`: bốn thay đổi đổi mã định danh ô nhập và nút thêm việc trên trang danh sách (ô nhập từ `new-todo` thành `task-input`, nút từ `add-btn` thành `create-task`) cùng hai tham chiếu tương ứng trong mã JavaScript. Về mặt chức năng, ứng dụng sau biến đổi hoạt động y hệt bản gốc, nhưng mọi bộ định vị theo mã định danh cũ đều hỏng — đúng kịch bản mà cơ chế phục hồi ở §3.2.4 cần đối mặt. Mỗi biến thể được gắn đáp án chuẩn mô tả hành vi đúng cần giữ nguyên, làm cơ sở đối chiếu tự động khi chấm điểm. Quy trình đầy đủ từ sinh biến thể đến đo lường phục hồi được tóm tắt ở Hình 3.9.

## 3.5. Phương pháp thực nghiệm và đánh giá

### 3.5.1. Phương pháp và môi trường thực nghiệm

Thực nghiệm của đồ án theo đuổi ba nguyên tắc: đối chứng — mọi kết luận đều dựa trên so sánh giữa các cấu hình khác nhau trên cùng bộ kịch bản; tái lập — cấu hình và phiên bản được ghim và ghi vết đầy đủ để chạy lại; và định lượng — mọi chỉ số đều tính từ bản ghi lần chạy thay vì đánh giá cảm tính. Môi trường thực nghiệm gồm: ứng dụng mẫu cùng các biến thể sinh tự động, chạy cục bộ trên máy cá nhân; trình duyệt Chromium ở chế độ không hiển thị; các mô hình ngôn ngữ và Jev truy cập qua API; và bộ kịch bản chuẩn mô tả tiếng Việt.

Quy trình thực nghiệm gồm năm bước: chuẩn bị bộ ca kiểm thử và các biến thể giao diện; chọn ma trận cấu hình cần chạy (chính sách quyết định, chế độ quan sát, phiên bản giao diện); chạy lặp từng tổ hợp cấu hình theo số lần lặp định trước để đánh giá độ ổn định; thu thập bản ghi lần chạy và kiểm tra tính hợp lệ của dữ liệu; tổng hợp số liệu và phân tích theo từng câu hỏi nghiên cứu. Mỗi lần chạy đều ghi lại phiên bản mô hình, phiên bản prompt và mã lần chạy để liên kết số liệu với cấu hình sinh ra nó.

### 3.5.2. Thiết kế thí nghiệm cho ba câu hỏi nghiên cứu

**RQ1 — quan sát văn bản ngữ nghĩa so với quan sát bằng ảnh.** Thí nghiệm so sánh hai chế độ quan sát trên cùng bộ kịch bản và cùng chính sách quyết định. Biến độc lập là chế độ quan sát: văn bản ngữ nghĩa với ngân sách 8 KB so với chế độ ảnh chụp màn hình. Các chỉ số phụ thuộc gồm: token vào và ra mỗi ca, chi phí mỗi ca, thời gian chạy và tỉ lệ hoàn thành kịch bản. Câu hỏi cần trả lời là quan sát văn bản tiết kiệm được bao nhiêu chi phí và thời gian trong khi vẫn giữ được tỉ lệ hoàn thành so với quan sát bằng ảnh.

**RQ2 — hiệu quả tự phục hồi khi giao diện đột biến.** Thí nghiệm chạy cùng một ca trên chuỗi biến thể có mức thay đổi tăng dần (đổi mã định danh, đổi nhãn, đổi cấu trúc cục bộ). Với mỗi lần chạy, hệ thống đối chiếu với đáp án chuẩn của biến thể để chấm bốn chỉ số: phát hiện đúng thay đổi, phục hồi đúng phần tử và hoàn thành kịch bản, phục hồi sai dẫn đến kết luận đạt giả, và tỉ lệ hoàn thành trên biến thể. Việc tách riêng chỉ số phục hồi đúng và phục hồi sai là điểm khác biệt so với cách đánh giá "kịch bản chạy tiếp được" thường gặp (§1.3.3).

**RQ3 — độ ổn định và chi phí của nền tảng.** Thí nghiệm so sánh nền tảng agent với một kịch bản tĩnh viết tay trên cùng ứng dụng mẫu làm mốc đối chứng. Các chỉ số phụ thuộc gồm: độ ổn định — mức nhất quán của kết quả qua nhiều lần lặp trên cùng cấu hình; tổng thời gian và tổng chi phí một lượt chạy toàn bộ bộ kịch bản; và tính tái lập — mức khớp của bản ghi giữa các lần lặp với cùng cấu hình. Bảng 3.8 tóm tắt ma trận thực nghiệm dự kiến và các chỉ số đo cho từng RQ.

[[TABLE]]
caption: Bảng 3.8. Ma trận thực nghiệm và chỉ số đo theo ba câu hỏi nghiên cứu
source: Nhóm thực hiện
| Cấu hình thực nghiệm | Chỉ số đo | RQ liên quan |
|---|---|---|
| Chính sách LLM thuần + quan sát văn bản + ứng dụng gốc | Token vào/ra, chi phí, thời gian, tỉ lệ hoàn thành | RQ1, RQ3 |
| Chính sách cascade Jev – LLM + quan sát văn bản + ứng dụng gốc | Token vào/ra, chi phí, thời gian, lượt gọi, tỉ lệ leo thang, tỉ lệ hoàn thành | RQ1, RQ3 |
| Quan sát bằng ảnh chụp màn hình + ứng dụng gốc | Token vào/ra, chi phí, thời gian, tỉ lệ hoàn thành | RQ1 |
| Cascade + quan sát văn bản + biến thể đổi mã định danh | Phát hiện đúng, phục hồi đúng, phục hồi sai, tỉ lệ hoàn thành | RQ2 |
| Cascade + quan sát văn bản + biến thể đổi nhãn và cấu trúc | Phát hiện đúng, phục hồi đúng, phục hồi sai, tỉ lệ hoàn thành | RQ2 |
| Kịch bản tĩnh viết tay + ứng dụng gốc (mốc đối chứng) | Thời gian, tỉ lệ hoàn thành, công bảo trì khi giao diện đổi | RQ3 |
[[/TABLE]]

Kết quả thực nghiệm sẽ được tổng hợp theo hai lớp phân tích: thống kê mô tả từng cấu hình (giá trị trung bình, trung vị và độ phân tán của các chỉ số qua các lần lặp) và so sánh cặp giữa các cấu hình trên cùng ca để lượng hóa chênh lệch chi phí, thời gian và độ chính xác. Các định nghĩa chỉ số được chốt trước khi chạy nhằm tránh diễn giải số liệu theo hướng thuận lợi cho giả thuyết: một ca được coi là đạt giả khi agent báo hoàn thành và bộ định vị thực tế tương tác sai phần tử nhưng điều kiện kiểm chứng vẫn đạt ngoài ý định thiết kế; một lần phục hồi được coi là phục hồi sai khi phần tử được chọn khác phần tử đích theo đáp án chuẩn của biến thể.

### 3.5.3. Thảo luận và hạn chế của phương pháp

Thiết kế thực nghiệm đặt ra một số giới hạn cần nhận diện trước khi diễn giải kết quả. Phạm vi đối tượng kiểm thử là một ứng dụng web mẫu quy mô nhỏ với số ca hữu hạn, do đó kết luận về chi phí và độ ổn định mang tính xu hướng cho bối cảnh thí nghiệm, không đại diện cho mọi ứng dụng web. Tính bất định của mô hình khiến cùng một cấu hình có thể cho kết quả khác nhau giữa các lần chạy; thiết kế xử lý bằng cách lặp nhiều lần, ghim phiên bản mô hình và ghi vết phiên bản prompt, nhưng không thể loại bỏ hoàn toàn phương sai. Trần 255 phương án mỗi câu hỏi chọn của Jev giới hạn kích thước trang khảo sát và có thể làm giảm chất lượng quyết định trên giao diện lớn; tỉ lệ leo thang được theo dõi như chỉ số cảnh báo cho giới hạn này. Chi phí của chế độ quan sát bằng ảnh phụ thuộc chất lượng và giá của mô hình thị giác, chưa được cố định trong thiết kế. Cuối cùng, nội dung trang web là bề mặt tấn công chèn chỉ dẫn [4]; cách xử lý nêu trên — coi nội dung trang là dữ liệu, giới hạn tập hành động, không để agent tự kết luận kết quả kiểm thử — giảm thiểu nhưng chưa triệt tiêu rủi ro, và đây là hướng mở rộng đã nhận diện.

## 3.6. Kết chương

Chương này đã trình bày quá trình phân tích, thiết kế và triển khai nền tảng AgentQA. Từ mười nhóm yêu cầu chức năng và các ràng buộc phi chức năng về đúng đắn, ổn định, chi phí, tái lập và đo lường, chương đã mô tả kiến trúc năm lớp cùng cơ chế cưỡng chế ranh giới phụ thuộc; hợp đồng dữ liệu dùng chung; thiết kế chi tiết lớp quan sát với ngân sách 8 KB, chính sách LLM thuần và thuật toán cascade Jev – LLM theo nguyên tắc fail-closed; cơ chế kiểm chứng độc lập và phục hồi định vị đo lường được bằng dữ liệu đột biến có đáp án chuẩn; cùng nền tảng đo lường với bản ghi lần chạy chuẩn hóa và kế toán chi phí. Chương cũng đã trình bày môi trường triển khai, bộ kịch bản kiểm thử trên ứng dụng mẫu, hệ thống sinh biến thể giao diện và phương pháp thực nghiệm để trả lời ba câu hỏi nghiên cứu RQ1–RQ3. Đây là cơ sở để tiến hành thực nghiệm, tổng hợp số liệu và đưa ra các kết luận của đồ án trong phần Kết luận của quyển báo cáo.
