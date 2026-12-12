# CHƯƠNG 6: RÀ SOÁT VÀ KIỂM THỬ HỆ THỐNG

> Trích từ: `D:\WORK\PTTK\TÀI LIỆU MÔN HỌC\BG HP TTTN 2 CNPM 2020 final.pdf` (trang 171-234) | Chuyển đổi: 2026-09-13 | Ảnh trong `images/`
> File mục lục: [00_INDEX.md](00_INDEX.md)

## Mục lục chương

- 6.1 THỰC HIỆN CÁC HOẠT ĐỘNG RÀ SOÁT (trang 171)
  - 6.1.1 Rà soát đặc tả (trang 171)
  - 6.1.2 Rà soát phân tích (trang 173)
  - 6.1.3 Rà soát thiết kế (trang 178)
  - 6.1.4 Rà soát code (trang 183)
- 6.2. THỰC HIỆN TEST CHỨC NĂNG (trang 185)
- 6.3 CÂU HỎI ÔN TẬP (trang 234)

## Trang 171

Chương 6: Rà soát và Kiểm thử hệ thống
CHƯƠNG 6: RÀ SOÁT VÀ KIỂM THỬ HỆ THỐNG
6.1 THỰC HIỆN CÁC HOẠT ĐỘNG RÀ SOÁT
Việc thực hiện rà soát sẽ đảm bảo các tài liệu (đặc tả, phân tích, thiết kế…) không bị sai sót.
Thông thường, chúng ta sẽ rà soát dựa trên các checklist tương ứng.
Quy trình tiến hành các bước như sau:
• Bước 1: Lựa chọn và xây dựng checklist phù hợp với loại rà soát.
• Bước 2: Thực hiện rà soát theo các câu hỏi trong checklist, trường hợp có lỗi, có vấn đề
cần mô tả rõ lỗi và yêu cầu chỉnh sửa.
Các phần tiếp theo giới thiệu các checklist tiêu biểu cho đặc tả, phân tích, thiết kế.
Một lưu ý khác là phần tài liệu đặc tả, phân tích, thiết kế về case study Hệ thống quản lí đăng kí
tín chỉ tập trung vào các yêu cầu chức năng, kĩ thuật của hệ thống mà chưa đề cập tới các yêu cầu
phi chức năng, thủ tục… vì vậy việc rà soát cũng sẽ tạm bỏ qua yêu cầu phi chức năng. Bên cạnh
đó, nhằm cung cấp cho người học các checklist thông dụng và áp dụng được cho nhiều dự án, vì
vậy có một số câu hỏi sẽ không cần thiết hoặc không liên quan tới Hệ thống quản lí đăng kí tín
chỉ. Do vậy, một số câu hỏi trong checklist sẽ có trả lời là NA.
Lưu ý cột Y/N/NA là kết quả rà soát tương ứng với Y (không có lỗi), N (có lỗi), NA (không liên
quan tới hệ thống hoặc không xác định).
6.1.1 Rà soát đặc tả
Để rà soát đặc tả, ta sử dụng checklist sau.
Bảng 6.2: Checklist để rà soát đặc tả yêu cầu của người dùng
Mã Mục Y/N/NA Ghi chú
1 Các yêu cầu có đúng theo hợp đồng?
2 Tất cả các yêu cầu đã được liệt kê chưa?
3 Các yêu cầu đều rõ ràng?
4 Mỗi yêu cầu đã được mô tả đầy đủ chưa?
5 Các yêu cầu đã được xác định thống nhất xuyên suốt tài liệu
chưa?
6 Các yêu cầu đã được xác nhận chưa?
7 Có các yêu cầu chức năng được thêm vào ngoài phạm vi hợp
đồng hay không?
8 Các yêu cầu về quản lý dự án đã được thêm vào chưa?

## Trang 172

Chương 6: Rà soát và Kiểm thử hệ thống
9 Lý do cho các yêu cầu phát sinh có thỏa đáng hay không?
10 Các interfaces với bên ngoài có tương thích không?
11 Các yêu cầu giao diện người dùng đã hoàn thiện chưa?
12 Các yêu cầu có thể được kiểm thử? Các yêu cầu có thể được
sử dụng trực tiếp để thẩm định trong quá trình kiểm thử chấp
nhận?
13 Các yêu cầu hiệu năng đầy đủ và khả thi không?
14 Các yêu cầu bảo mật đã được xác định chưa?
15 Không có bất kỳ yêu cầu nào xung đột hoặc trùng lặp các yêu
cầu khác?
16 Mỗi yêu cầu đã được viết rõ ràng, súc tích, không mơ hồ?
17 Mỗi yêu cầu đã được chỉnh sửa tất cả các lỗi nội dung và ngữ
pháp?
18 Các chức năng cần lưu ý về thời gian có được xác định và
tiêu chí thời gian cho chúng đã được chỉ định?
19 Các vấn đề quốc tế hóa đã được giải quyết thỏa đáng?
20 Định dạng đã phù hợp định dạng của quy trình của tổ chức
không?
21 Tất cả các tham chiếu chéo nội bộ tới các yêu cầu khác có
chính xác?
22 Các yêu cầu có cung cấp một cơ sở đầy đủ cho phân tích phần
mềm không?
23 Các thuật toán nội tại cho các yêu cầu chức năng đã được
định nghĩa?
24 Mỗi yêu cầu đều trong phạm vi dự án?
25 Tất cả các cảnh báo về an ninh và an toàn được xác định?
Bên cạnh đó, một số vấn đề và câu hỏi chi tiết liên quan tới chức năng của hệ thống cần trao đổi
như sau:
1. Tổng số tín chỉ được đăng kí có ngưỡng giá trị tối đa/tối thiểu là bao nhiêu? Có cần thiết lập
không?
2. Các môn học đã học ở kỳ trước, các môn có thể cải thiện, các môn phải học lại...có được chú
thích hay không?
3. Một sinh viên học 2 khoa, có một số môn học trùng thì bảng đăng kí hiển thị như nào? Đã xử
lý chưa?
4. Việc thực hiện mở chế độ đăng ký cho sinh viên vào đăng ký như nào? Có cần chức năng riêng
không?
5. Có yêu cầu về thiết kế giao diện ( màu nền, bố cục, phông chữ, cỡ chữ...) không?

## Trang 173

Chương 6: Rà soát và Kiểm thử hệ thống
6.1.2 Rà soát phân tích
Phần này giới thiệu một checklist mẫu có thể dùng để rà soát tài liệu phân tích.
Bảng 6.3: Checklist rà soát phân tích phần mềm
Mã Mục Y/N/NA Ghi chú
1 Các tài liệu phân tích phần mềm có tuân theo các tiêu chuẩn và
hướng dẫn nêu trong kế hoạch dự án không?
2 Kiến trúc phần mềm có tối ưu cho nền tảng được sử dụng cho
việc triển khai?
3 Trong trường hợp là sản phẩm, những mục sau đây đã được
kiểm tra:
a. Hệ thống có tính khả chuyển đến các máy khác?
b. Interface với các files đã có.
c. Interface với phần mềm và phần cứng hiện có?
4 Thiết kế của tệp hoặc cơ sở dữ liệu có tính đến các vấn đề sau
đây (bất cứ nơi nào áp dụng):
a. Độ lớn và tổ chức?
b. Phương pháp truy cập (đối với hệ thống tập tin phẳng)?
c. Nếu được lập chỉ mục, chỉ mục là duy nhất / thay thế / thứ
cấp?
d. Ghi lại bố cục?
e. Kiểm tra tính toàn vẹn?
f. Miền dữ liệu (loại, kích thước, phạm vi)?
g. Bảo mật?
h. Chuẩn hóa?
5 Tài liệu có xác định các thành phần sau không:
a. Các báo cáo?
b. Các màn hình?
c. Các thành phần của chương trình và mã nguồn?
6 Tài liệu có mô tả đầy đủ và chính xác về các phụ thuộc với bên
ngoài?
7 Thiết kế có đủ linh hoạt để đáp ứng yêu cầu trong tương lai?
8 Thiết kế của giao diện và kết nối giữa các mô-đun có chính
xác? Các kết nối dựa trên dữ liệu hay dựa trên thủ tục?
9 Trong thiết kế màn hình, những điều sau đây đã được kiểm tra :
10 a. Tất cả các trường đầu vào đã bố trí trên màn hình?
b. Dữ liệu xuất ra được ghi lại trên màn hình?
c. Bố cục có tương thích với các tài liệu đặc tả không?
d. Các trường thuộc tính được chỉ định cho màn hình có phù
hợp với loại trường và chiều dài tương ứng được chỉ định trong

## Trang 174

Chương 6: Rà soát và Kiểm thử hệ thống
đặc tả?
e. Có sử dụng các tính năng đặc biệt của thiết kế màn hình
phần mềm?
f. Có tooltip không?
g. Thiết kế màn hình có kết hợp xác thực dữ liệu cho trường
đầu vào không?
h. Điều hướng màn hình có theo tiêu chuẩn giao diện đồ họa
người dùng của tổ chức không?
Tất cả các xác thực được đặc tả trong yêu cầu người dùng đã
được thêm vào?
11 Thông báo lỗi, cảnh báo và thông báo thông tin đầy đủ?
12 Tài liệu phân tích có bao gồm lựa chọn thiết kế hợp lý?
13 Môi trường hoạt động tiêu chuẩn đã được đề cập?
14 Đã bao gồm các quy trình hoạt động phần mềm hoặc tham
chiếu đến chúng?
15 Tài liệu phân tích đã gồm các phân tích rủi ro
16 Đối với các báo cáo, những điều sau đây đã được kiểm tra:
17 a. Các trường được chỉ định trong báo cáo tồn tại trong cơ sở
dữ liệu, hoặc có thể đã được tính toán?
b. Chức năng được chỉ định trong các đặc tả yêu cầu người
dùng đã được đề cập trong báo cáo?
c. Các tham số báo cáo đã được chỉ định?
d. Thứ tự sắp xếp báo cáo đã được chỉ định?
Tài liệu phân tích bao gồm các quy trình về an ninh không?
18 Có bao gồm các thủ tục kiểm toán (audit)?
19 Có bao gồm các thủ tục cho dự phòng (fallback)?
20 Có bao gồm các thủ tục để sao lưu(backup)?
21 Có bao gồm các thủ tục để khôi phục dữ liệu từ bản sao lưu?
22 Có bao gồm các thủ tục thủ công cần thiết?
23 Có bao gồm các chính sách lưu trữ?
24 Đã bao gồm quy trình xử lý định kỳ (ví dụ: hàng ngày, hàng
tháng)?
25 Tất cả các giao tiếp giữa các thành phần đã được xác định?
26 Các giao diện được cung cấp dễ sử dụng và nhất quán về định
dạng?
27 Tài liệu này có đủ để có thể tiến hành thiết kế phần mềm?
28 Không có bất kỳ chức năng bổ sung nào được thêm vào (vượt
quá phạm vi của hợp đồng)?
29 Có phải tất cả các yêu cầu trong đặc tả yêu cầu được bao gồm
trong tài liệu này?
30 Không có bất kỳ thông tin cần thiết bị thiếu từ các yêu cầu?

## Trang 175

Chương 6: Rà soát và Kiểm thử hệ thống
31 Hành vi dự kiến được ghi vào tài liệu cho tất cả các điều kiện
lỗi có thể xảy ra?
Việc rà soát cần thực hiện với toàn tài liệu phân tích, 2 ví dụ dưới đây minh hoạ cách rà soát và
phát hiện các vấn đề trong pha phân tích.
Ví dụ 1: với kịch bản cho modul đăng ký học được viết như sau:
Use case Đăng kí học
Actor Sinh viên
Tiền điều kiện Sinh viên đã đăng nhập thành công, đang trong thời gian sinh viên được phép
đăng kí môn học đầu học kì
Hậu điều kiện Sinh viên đăng kí xong môn học cho học kì
Kịch bản 1. Sau khi đăng nhập, từ giao diện chính, sinh viên A chọn chức năng đăng kí
chính học cho học kì tới.
2. Giao diện đăng kí học hiện lên, có ô chọn kì học muốn đăng kí; bảng danh
sách các môn học/lớp học phần đã đăng kí đang rỗng; nút tiếp tục và nút
lưu chưa được active.
3. Sinh viên chọn học kì tới trong danh sách và click vào nút tiếp tục.
4. Giao diện hiện lên danh sách các môn học mà sinh viên có thể đăng kí trong
học kì:
TT Mã Tên môn học số tín chỉ mô tả
1 INT17 Toán rời rạc 1 3
2 INT55 Cơ sở dữ liệu 3
3 INT68 Lập trình hướng đối tượng 3
5. Sinh viên click chọn môn Lập trình hướng đối tượng
6. Giao diện các lớp học phần hiện ra:
T Mã Tên sĩ số sĩ số Giảng viên Phòng ngày kíp
T tối đa hiện tại
1 hdt1 HDT-N1 60 11 Lê Thị C 201A3 thứ 1 (t1-15)
2 + 3(t1-7)
2 hdt2 HDT-N2 60 19 Trần Văn X 201A3 thứ 4 (t1-15)
3 + 6(t1-7)

## Trang 176

Chương 6: Rà soát và Kiểm thử hệ thống
3 hdt3 HDT-N3 60 35 Cao Văn K 201A3 thứ 2 (t1-15)
5 + 3(t1-7)
7. Sinh viên lick nhóm số 1
8. Hệ thống quay lại giao diện bước 2, bảng các môn đã chọn cập nhật lại:
T Mã Tên sĩ số sĩ số Giảng viên Phòng ngày kíp
T tối đa hiện tại
1 hdt1 HDT-N1 60 11 Lê Thị C 201A3 thứ 1 (t1-15)
2 + 3(t1-7)
(Lặp lại các bước 2-8 cho đến khi đạt số tín chỉ tối thiểu, nút lưu sẽ active)
9. Sinh viên click vào nút lưu.
10. Hệ thống báo thành công và quay về giao diện chính của sinh viên.
Ngoại lệ 4. Không có môn nào để đăng kí
6. Các lớp học phần đều hết slot hoặc trùng giờ học với các môn đã chọn trước
nên không chọn được.
Với kịch bản như trên, một số vấn đề và câu hỏi chi tiết liên quan tới chức năng của hệ thống cần
trao đổi như sau:
- chưa thực hiện chọn ngành học (nhất là trường hợp học 2 ngành) ,
- cần bổ sung các ngoại lệ liên quan tới học nhiều ngành, đăng kí ít/nhiều hơn số tín chỉ cho
phép, học lại, học nâng điểm
- trường hợp 1 lớp học phần học vào nhiều buổi, mỗi buổi liên quan đến 1 tuần khác nhau,
1 ngày khác nhau, 1 kíp khác nhau, 1 phòng khác nhau, 1 giảng viên khác nhau thì hiển
thị giao diện Chọn lớp học phần hiển thị thế nào?
Ví dụ 2: với kịch bản cho modul nhập điểm được viết như sau:
Use case Nhập điểm
Actor Giảng viên
Tiền điều kiện Giảng viên đã đăng nhập thành công, đã có sinh viên đăng kí vào các lớp do
giảng viên dạy
Hậu điều kiện Giảng viên nhập xong điểm cho lớp học phần

## Trang 177

Chương 6: Rà soát và Kiểm thử hệ thống
Kịch bản 1. Giảng viên chọn chức năng nhập điểm từu giao diện chính sau khi đăng nhập
chính 2. Giao diện chọn môn học hiện lên: có ô chọn kì học đang active nhưng chưa
chọn kì nào, danh sách các môn học do giảng viện dạy trong kì tương ứng
đang trống.
3. Giàng viên chọn kì 2, năm học 2020-2021
4. Vẫn giao diện chọn môn học: danh sách các môn học do giảng viên dạy kì
tương ứng được cập nhật:
TT Mã Tên môn học số tín chỉ mô tả
1 INT68 Lập trình hướng đối tượng 3
5. Giảng viên click chọn môn Lập trình hướng đối tượng.
6. Giao diện các lớp học phần do giảng viên dạy hiện lên:
TT Mã Tên sĩ số hiện tại Phòng
1 hdt1 HDT-N1 5 201A3
2 hdt2 HDT-N2 19 201A3
3 hdt3 HDT-N3 35 201A3
7. Giảng viên click vào nhóm số 1
8. Giao diện nhập điểm chi tiết cho nhóm số 1 hiện lên: có thông tin nhóm số 1,
môn học lập trình hướng đối tượng, và danh sách điểm sinh viên, dưới cùng
là nút lưu:
TT Mã sv Họ và tên CC TBKT BTL Thi TB TB
chung chữ
1 cn11 Cao văn A 5 5 5
2 cn22 Lê Thị C 6 6 6
3 cn33 Trần Minh D 7 7 7
4 cn44 Sầm Ngọc S 8 8 8
5 cn55 Vũ Tiến V 9 9 9
9. Giảng viên nhập đầu điểm thi:
A: 5, C:6, D:7, S:8, V:9 và click lưu
10. Hệ thống báo thành công và quay về giao diện chính của giảng viên.

## Trang 178

Chương 6: Rà soát và Kiểm thử hệ thống
Ngoại lệ 4. Chọn học kì xong, không có môn học nào hiện lên
6. Chọn môn học xong, không có lớp học phần nào hiện lên
8. Chọn lớp xong, không có sinh viên nào hiện lên.
Với kịch bản như trên, một số vấn đề và câu hỏi chi tiết liên quan tới chức năng của hệ thống cần
trao đổi như sau:
- trường hợp có 2 giáo viên cùng dạy 1 môn, có cần kiểm soát ai là người nhập điểm
không?
- Bổ sung ngoại lệ liên quan tới việc nhập điểm chưa hết danh sách lớp, nhập điểm sai định
dạng (<0, >10, nhập chữ…), 2 giáo viên cùng dạy, trường hợp xin hoãn học.
- trường hợp 1 lớp học phần học vào nhiều buổi, mỗi buổi liên quan đến 1 tuần khác nhau,
1 ngày khác nhau, 1 kíp khác nhau, 1 phòng khác nhau, 1 giảng viên khác nhau thì hiển
thị giao diện Chọn Lớp học phần hiển thị như thế nào?
- Nên bổ sung chức năng confirm cho nhập điểm hoặc giới hạn thời gian nhập điểm để đảm
bảo giáo viên không chỉnh sửa điểm của các môn ở kì trước.
6.1.3 Rà soát thiết kế
Để rà soát tài liệu thiết kế, chúng ta sử dụng checklist sau
Bảng 6.4: Checklist rà soát thiết kế phần mềm
Mã Mục Y/N/NA Ghi chú
1 Các functions chung và chia sẻ đã được xác định?
2 Từng mô-đun của phân tích phần mềm được mô tả?
3 Tất cả các điều kiện ngoại lệ đã được xử lý?
4 Liệu thiết kế có phù hợp với phương pháp hướng đối tượng?
5 Có các biện pháp bảo vệ chống data overflow?
6 Mô tả chương trình có thể dễ dàng được lập trình?
7 Các điều kiện kết thúc vòng lặp đã được quan tâm?
8 Các điều kiện lồng nhau có phù hợp với tiêu chuẩn?
9 Các mô-đun độc lập lẫn nhau?
10 Bố cục màn hình, báo cáo, và việc sử dụng bảng, file trong tài
tài liệu thiết kế có giống với mô tả trong tài liệu phân tích?
12 Các thông báo lỗi đã được xác định?
13 Các mô tả chương trình có phù hợp với logic trong tài liệu phân
tích?
Rà soát thiết kế cơ sở dữ liệu: Phần này cung cấp rà soát cho thiết kế cơ sở dữ
liệu để đảm bảo rằng thiết kế cơ sở dữ liệu phù hợp với tiêu chuẩn

## Trang 179

Chương 6: Rà soát và Kiểm thử hệ thống
14 Có phải mỗi thực thể chuyển thành một bảng?
15 Có phải mỗi thuộc tính đã được ánh xạ tới một trường trong
bảng cơ sở dữ liệu của thực thể?
16 Có phải mỗi trường khóa đã được ánh xạ tới một chỉ mục?
17 Có tất cả các khóa ngoại được chỉ định NOT NULL (nếu có)?
18 Các quy tắc toàn vẹn dữ liệu không vi phạm quy tắc toàn vẹn
tham chiếu của hệ thống quản lý cơ sở dữ liệu quan hệ?
19 Các triggers, events, objects như các thủ tục lưu trữ và các hàm
và hành động đã được định nghĩa trong DBMS?
20 Có các tham số free space được đặt tùy thuộc vào kích thước
của bảng và mục đích sử dụng bảng? Có xác định đủ free
space?
21 Tất cả các truy vấn đã được phân tích để xác định các cột được
sử dụng thường xuyên nhất trong các mệnh đề DISTINCT,
GROUP BY, ORDER BY, và WHERE?
22 Tất cả các chỉ mục được tạo đã được sử dụng?
23 Không có vướng mắc trong việc đáp ứng các yêu cầu về hiệu
năng?
24 Cơ sở dữ liệu cung cấp ngầm dịch vụ khóa?
25 Timeout cho khóa và phiên được tối ưu hóa?
26 Các phân quyền và schemas đã được xác định đầy đủ để giải
quyết vấn đề an ninh?
27 Đặc quyền và quyền hạn, kiểm soát truy cập dữ liệu, v.v. đã
được thực hiện?
Việc rà soát cần thực hiện với toàn tài liệu thiết kế, 2 ví dụ dưới đây minh hoạ cách rà soát và
phát hiện các vấn đề trong pha thiết kế.
Ví dụ 1: trường hợp giao diện cho module đăng ký học được thiết kế như dưới đây

## Trang 180

Chương 6: Rà soát và Kiểm thử hệ thống
Hình 6.1: Ví dụ về thiết kế giao diện module đăng ký học có lỗi
Một số vấn đề và câu hỏi chi tiết cần trao đổi như sau:

![Trang 180 - img_p180_01.jpg|697x937](images/img_p180_01.jpg)

## Trang 181

Chương 6: Rà soát và Kiểm thử hệ thống
1. Thiết kế giao diện Đăng kí học: So với đặc tả, thiếu: chọn thông tin kì học muốn đăng
kí, cột sĩ số tối đa, cột sĩ số hiện tại. Nên bổ sung button đóng màn hình hoặc quay về
màn hình chính.
2. Thiết kế giao diện Chọn môn học: So với đặc tả, thiếu cột mô tả. Nên bổ sung button
đóng màn hình hoặc quay về màn hình chính.
3. Thiết kế Giao diện Chọn lớp học phần: So với đặc tả, thiếu cột sĩ số tôi đa, sĩ số hiện
tại. Nên bổ sung button đóng màn hình hoặc quay về màn hình chính.
4. Thiết kế giao diện Chọn môn học: so với đặc tả, thiếu thông tin chọn học kì, thiếu cột
mô tả. Nên bổ sung button đóng màn hình hoặc quay về màn hình chính.
5. Thiết kế giao diện Chọn lớp học phần: so với đặc tả, thiếu cột sĩ số thực, phòng học,
ngày học, kíp học. Nên bổ sung button đóng màn hình hoặc quay về màn hình chính,
bổ sung thông tin về môn học.
Ví dụ 2: trường hợp giao diện modul nhập điểm được thiết kế như dưới đây

## Trang 182

Chương 6: Rà soát và Kiểm thử hệ thống
Hình 6.2: Ví dụ về thiết kế giao diện modul nhập điểm lỗi
Với thiết kế như trên, một số vấn đề cần trao đổi như sau:
1. Thiết kế giao diện Nhập điểm:
o Nên bổ sung button đóng màn hình hoặc quay về màn hình chính, bổ sung thông
tin học kì.
o Nút “Tái thiết lập” chưa được mô tả về chức năng, tái thiết lập lại toàn bộ về chưa
nhập hay chỉ những sinh viên vừa nhập ở lần này?

![Trang 182 - img_p182_01.jpg|741x721](images/img_p182_01.jpg)

## Trang 183

Chương 6: Rà soát và Kiểm thử hệ thống
2. Thiết kế giao diện Điểm môn học của sinh viên: so với phân tích, thiếu dòng TB Môn,
Điểm chữ, Điểm hệ 4.
6.1.4 Rà soát code
Bảng dưới là một Checklist code mẫu sử dụng khi rà soát code.
Bảng 6.5: Checklist cho rà soát code
Mã Câu hỏi Y/N/NA Ghi chú
1 Đã có coding guide chưa?
2 Code có thể tự tài liệu không? (inline document)
3 Các quy ước đặt tên có phù hợp với kế hoạch quản lý cấu hình
không?
4 Code đã được định dạng đúng chưa?
5 Có một tập hợp các hàm chung được viết mà để tránh viết
trùng hàm?
6 Có bất kỳ code dư thừa hoặc rác?
7 Có bất kỳ lable nào không được tham chiếu?
8 Con trỏ đã được đặt thành NULL nếu cần thiết?
9 Con trỏ không trỏ tới vùng ngoài phạm vi bộ nhớ?
10 Có phải tất cả các chỉ số mảng nằm trong giới hạn?
11 Có phải tất cả các chỉ số mảng được khởi tạo chính xác?
12 Có phải tất cả các điều kiện rẽ nhánh chính xác?
13 Tất cả các vòng lặp có thể kết thúc?
14 Điều kiện để chấm dứt một vòng lặp có thực tế?
15 Không có mẫu số bằng 0 trong phép chia?
16 Có bất kỳ câu lệnh nào được đặt bên trong một vòng lặp có
thể được đặt bên ngoài?
17 Có phần nào trong code mà luồng thực hiện không bao giờ
chạy tới?
18 Có nhiều hơn 3 câu lệnh if lồng nhau?
19 Các tham số khai báo và khi cài đặt của interface có giống
nhau?
20 Có biến nào khai báo mà không được sử dụng?
21 Bộ nhớ được khởi tạo chính xác?
22 Bộ nhớ động đã được cấp phát được giải phóng khi kết thúc?
23 Các truy vấn trên table có thực thi bằng việc sử dụng các
index ?
24 Trạng thái lỗi được kiểm tra sau mỗi câu truy vấn SQL?
25 Khóa được thực hiện trước khi update khi cần thiết?

## Trang 184

Chương 6: Rà soát và Kiểm thử hệ thống
26 Các điều kiện sau đây đã được kiểm tra trong biểu thức:
a. Làm tròn số?
b. Có phép chia cho 0?
27 Các yêu cầu về thời gian phản hồi sẽ được đáp ứng?
28 Có một sự thay thế tốt hơn để cải thiện thời gian phản hồi?
29 Có các kiểm tra sau đây đã được thực hiện:
a. Kiểm tra bảng và file trống?
b. Kiểm tra lỗi IO?
30 Các thông báo lỗi có rõ ràng không? Các thông báo lỗi có đầy
đủ không?
31 Tất cả các điều kiện lỗi được bắt và xử lý?
32 Trong các biểu thức số học, có vấn đề sau đã được xác định:
a. Thứ tự xử lý không rõ ràng?
b. Có cần cuộn ngang để đọc toàn bộ biểu thức không?
c. Tả các dấu ngoặc đơn đã đóng đúng? Có đảm bảo đúng
trình tự xử lý không?
d. Làm tròn số được thực hiện cùng với các biểu thức?
e. Phép chia thực hiện cùng với biểu thức khác?
f. Có các biểu thức sử dụng trực tiếp các trường trong bảng ở
trong biểu thức?
33 Trong biểu thức quan hệ, các vấn đề sau cần được xác định:
a. So sánh cùng kiểu dữ liệu?
b. Có nhiều hơn một kết quả cho một biểu thức?
c. Biểu thức có phục vụ cho mục đích mà nó được sử dụng?
d. Có cần thanh cuộn ngang để đọc toàn bộ biểu thức?
34 Trong biểu thức logic, các vấn đề sau cần được xác định:
a. Biểu thức logic có phục vụ cho mục đích mà nó được sử
dụng?
b. Mỗi biểu thức quan hệ sử dụng kết quả là true hoặc false?
c. Mỗi biểu thức quan hệ được đặt bên trong ngoặc đơn?
d. Tại bất kỳ thời điểm nào chỉ có hai biểu thức quan hệ được
so sánh?
e. Có cần thanh cuộn ngang để xem được toàn bộ biểu thức?
35 Trong các hàm sử dụng file và table, các vấn đề sau cần được
xác định:
a. Có table hay file nào được mở sớm hơn so với yêu cầu?
b. Có bảng hay file nào vẫn mở khi kết thúc hàm?
36 Trong khai báo biến, các vấn đề sau cần được xác định:
a. Tất các các biến được khai báo là toàn cục hoặc tĩnh có
thực sự cần phải là toàn cục hoặc tĩnh không?
b. Có biến nào không cần thiết được khai báo không?
c. Có tên biến nào bị xung đột với từ khóa của ngôn ngữ lập

## Trang 185

Chương 6: Rà soát và Kiểm thử hệ thống
trình được sử dụng không?
d. Có bất kì hard coding nào trong code không?
6.2. THỰC HIỆN TEST CHỨC NĂNG
Việc thực hiện test chức năng nhằm đảm bảo các chức năng của hệ thống hoạt động theo đúng
yêu cầu của đặc tả.
Quy trình tiến hành các bước như sau:
• Bước 1: Xây dựng checklist các nội dung cần test cho từng chức năng (tuỳ chọn).
• Bước 2: Thực hiện viết test cases
◦ GUI (giao diện)
◦ chức năng
◦ luồng, nghiệp vụ
◦ khác
• Bước 3: Thực hiện chuẩn bị data test (nếu cần)
• Bước 4: thực hiện test và ghi nhận kết quả pass/false. Trường hợp false cần mô tả rõ lỗi
và trao đổi với Lập trình viên để sửa.
Ta áp dụng với hệ thống Quản lí đăng kí tín chỉ với các bước 1,2,3. Riêng Bước 4, ta cần có hệ
thống chạy được thì mới thực hiện được.
Bước 1: xây dựng checklist chung
Bảng 6.6: Checklist test case chức năng
Question
Giao diện người dùng có đúng với prototype không?
Danh sách menu và màn hình có thống nhất không?
Các link html có hoạt động không?
Tất cả các cửa sổ đều có thể truy cập từ toolbar?
Tất cả các trang web/cửa sổ đều có thể truy cập từ menu?
Chung
Các màn hình được gọi từ button có hiển thị đúng không?
Các label, textbox, combobox, etc có đúng font chữ, cỡ chữ, màu chữ
theo yêu cầu không?
Căn lề, độ rộng, khoảng cách có đồng bộ và đúng theo yêu cầu không?
Dữ liệu kiểu chữ căn lề trái?

## Trang 186

Chương 6: Rà soát và Kiểm thử hệ thống
Dữ liệu kiểu số căn lề phải?
Các form có được bố trí hợp lý và dễ sử dụng không?
Nếu các phím tắt được sử dụng, các phím tắt được gán có hoạt động
đúng không?
Màn hình KHÔNG có lỗi chính tả, cấu trúc câu, ngữ pháp?
Nếu các chữ viết tắt được sử dụng, nó có thống nhất trong tất cả các
giao diện không? Người dùng có hiểu được không?
Định dạng số, ngày tháng, thời gian có nhất quán không?
Có hiển thị mô tả khi di chuyển chuột vào tooltip không?
Nếu có tooltip, nó có ý nghĩa hoặc có hữu ích không?
Có một button hoặc check box được xét mặc định chưa?
Con trỏ di chuyển lần lượt theo thứ tự: từ trái qua phải, từ trên xuống
dưới khi nhấn Tab liên tục?
Con trỏ di chuyển lần lượt theo thứ tự: từ dưới lên trên, từ phải qua trái
khi nhấn Shift-Tab ?
Nếu chuột không focus vào button nào thì đã thực hiện chức năng của
button chính khi nhấn Enter chưa?
Nếu đang focus vào 1 button thì đã thực hiện chức năng của button khi
nhấn Enter chưa?
Màn hình thu nhỏ, phóng to tương ứng và không bị vỡ giao diện khi
nhấn Ctrl - và Ctrl + không ?
Các trường bắt buộc có dấu * chưa?
Thông tin bản ghi hiển thị trên giao diện có đúng với thông tin bản ghi
được lưu trong Database không?
Kiểm tra thay đổi ngôn ngữ, ngôn ngữ thay đổi có đúng nội dung
không?
Mã captcha có hoạt động hay không?
Các trường KHÔNG cho phép nhập dữ liệu đã cùng màu theo đúng yêu
cầu chưa?
Validate các Đối với các kiểu dữ liệu kiểu text, string, etc:
trường dữ liệu Kiểm tra max length có đúng yêu cầu không?
Nếu trường dữ liệu có phân biệt chữ hoa và chữ thường, dữ liệu nhập
vào đã thoả mãn chưa?
Nếu trường dữ liệu KHÔNG phân biệt chữ hoa và chữ thường, dữ liệu
nhập vào đã thoả mãn chưa?
Nếu trường dữ liệu cho phép null, đã thoả mãn chưa?
Nếu trường dữ liệu KHÔNG cho phép null, đã thoả mãn chưa?
Nếu trường dữ liệu cho phép các ký tự đặc biệt, dữ liệu nhập vào đã
thoả mãn chưa?

## Trang 187

Chương 6: Rà soát và Kiểm thử hệ thống
Nếu trường dữ liệu KHÔNG cho phép các ký tự đặc biệt, dữ liệu nhập
vào đã thoả mãn chưa?
Đối với các kiểu dữ liệu integer, float, double, etc:
Kiểm tra max length có đúng yêu cầu không?
Kiểm tra các giá trị biên có đúng yêu cầu không?
Nếu trường dữ liệu cho phép các ký tự đặc biệt, dữ liệu nhập vào đã
thoả mãn chưa?
Nếu trường dữ liệu KHÔNG cho phép các ký tự đặc biệt, dữ liệu nhập
vào đã thoả mãn chưa?
Nếu trường dữ liệu cho phép null, đã thoả mãn chưa?
Nếu trường dữ liệu KHÔNG cho phép null, đã thoả mãn chưa?
Nếu trường dữ liệu cho phép nhập ký tự chữ, dữ liệu nhập vào đã thoả
mãn chưa?
Nếu trường dữ liệu KHÔNG cho phép nhập dữ liệu chữ, dữ liệu nhập
vào đã thoả mãn chưa?
Kiểm tra lỗi chia cho 0?
Đối với kiểu dữ liệu time, date:
Kiểm tra max length có đúng yêu cầu không?
Kiểm tra ngày, tháng, năm, giờ, phút, giây có hợp lệ không?
Nếu trường dữ liệu cho phép các ký tự đặc biệt, dữ liệu nhập vào đã
thoả mãn chưa?
Nếu trường dữ liệu KHÔNG cho phép các ký tự đặc biệt, dữ liệu nhập
vào đã thoả mãn chưa?
Nếu trường dữ liệu cho phép null, đã thoả mãn chưa?
Nếu trường dữ liệu KHÔNG cho phép null, đã thoả mãn chưa?
Nếu trường dữ liệu cho phép nhập ký tự chữ, dữ liệu nhập vào đã thoả
mãn chưa?
Có cho phép người dùng kích chọn ngày không?
Có cho phép người dùng nhập ngày không?
Nếu trường dữ liệu KHÔNG cho phép nhập dữ liệu chữ, dữ liệu nhập
vào đã thoả mãn chưa?
Kiểm tra format có đúng yêu cầu không?
Đối với kiểu dữ liệu file:
Đảm bảo giới hạn tối thiểu file không?
Đảm bả giới hạn tối đa file không?
Cho phép upload nhiều file một lúc không?
Có cho phép null không?
Có yêu cầu loại file nào được phép upload không?
Thông báo lỗi chung của cả dự án có thống nhất không?
Thông báo
Thông báo lỗi đã báo lỗi đúng chưa?

## Trang 188

Chương 6: Rà soát và Kiểm thử hệ thống
Thông báo lỗi viết bằng ngôn ngữ tự nhiên, dễ hiểu cho người dùng
chưa?
Thông báo lỗi không đổ lỗi cho người dùng và gợi ý cách sửa lỗi?
Khi có một hành động ảnh hưởng đến hệ thống (sửa, xoá) được thực
hiện, người dùng có được hỏi lại để xác nhận không?
Thông báo cho ngoại lệ của các điều kiện
Thông báo cho đầu vào không hợp lệ
Thông báo cho điều kiện biên
Các trạng thái có hiển thị đúng không?
Các trạng thái
Màu trạng thái có khác nhau để người dùng dễ phân biệt không?
Database
Khi thêm mới thành công một bản ghi thì nó hiển thị dưới danh sách
bản ghi không ?
Khi thêm mới một bản ghi bị thiếu những trường bắt buộc thì có cảnh
Thêm mới
báo đến người dùng không ?
Khi thêm mới không thành công, bản ghi sẽ không được lưu vào DB ?
Khi thêm mới thành công, bản ghi sẽ được lưu vào DB ?
Trước khi thực hiện một thao tác ảnh hưởng tới hệ thống (ví dụ xóa một
bản ghi), người dùng có được yêu cầu xác nhận không?
Khi xóa một bản ghi có liên quan đến một bản ghi của một bảng khác
Xóa
thì dữ liệu tại bản ghi có liên quan có được cập nhật không ?
Khi xóa thành công, bản ghi không bị xóa khỏi DB mà chỉ thay đổi
trạng thái?
Khi bản ghi được sửa bị duplicate với bản ghi khác đã có trong hệ
thống thì có cảnh báo cho người dùng không ?
Khi bản ghi được sửa thành công có hiển thị thông báo đến người dùng
Sửa không ?
Khi sửa một bản ghi có liên quan đến một bản ghi tại một bảng khác thì
dữ liệu tại bản ghi có liên quan có được cập nhật không ?
Khi bản ghi sửa thành công, dữ liệu được update trong DB ?
Đã có cơ chế xử lý truy cập đồng thời tới 1 bản ghi để update?
Đã Rollback dữ liệu khi 1 giao dịch không thành công?
Chung Đã thực hiện trim space ở đầu và cuối trường dữ liệu khi lưu vào DB
khi nhập giá trị text có giá trị space ở đầu và cuối ?
Các giá trị combobox có được lưu dưới dạng id: 0, 1, 2...
Nghiệp vụ
Đã phủ hết các kịch bản valids theo đặc tả?
Đã phủ hết các kịch bản invalids theo đặc tả?
Quy trình thực hiện đã tối ưu số thao tác?
Quy trình thực hiện có dễ hiểu, dễ dùng?

## Trang 189

Chương 6: Rà soát và Kiểm thử hệ thống
Chức năng/giao diện có dễ chỉnh sửa trong trường hợp người dùng có
nhu cầu thay đổi/thêm mới?
Bước 2: Thực hiện viết test cases
Các nội dung chính của Test case bao gồm mô tả input (mục đích kiểm thử, các bước thực hiện,
test data) và kết quả mong muốn.
Một lưu ý là một số test cases bên dưới không yêu data test (ví dụ: test giao diện, test hành
động…), nhưng một số test case cần có data test (ví dụ: test case về chức năng…). Bản test case
bên dưới đã mô tả các ràng buộc về data test ở cột Các bước thực hiện (Bảng 6.7…). Trong phạm
vi case study ở tài liệu này, các ràng buộc khá đơn giản, việc xây dựng test data cụ thể có thể dễ
dàng thực hiện theo mô tả ở Cột các bước thực hiện. Vì vậy, bảng Test case bên dưới sẽ không
trình bày chi tiết test data, dành cho người học tự thực hiện.
Module Đăng kí tín chỉ:
Bảng 6. 7: Hướng dẫn xây dựng Test case chức năng cho module Đăng kí tín chỉ
Mã Mục đích Các bước thực hiện Kết quả mong muốn
trường kiểm thử
hợp kiểm
thử
Chức năng Đăng ký học
1.1
Precond: Sinh viên đã đăng nhập thành công, đang trong thời gian sinh viên được
phép đăng kí môn học đầu học kì
Chọn Đăng ký --> Hiển thị màn hình Đăng ký
Giao diện (Phần này viết các trường hợp kiểm thử cho giao diện chung và các
giao diện cho các control)
Giao diện
chung
Giao diện
Chọn ngành
học
Kiểm tra tổng Kiểm tra về bố cục, font chữ, Các label, textbox cùng font chữ
thể giao diện chính tả, màu chữ cỡ chữ, căn lề trái, có độ dài,
màn hình rộng và khoảng cách bằng nhau,
DKH_1
không xô lệch.
- Không có lỗi về chính tả, cấu
trúc câu, ngữ pháp trên màn hình

## Trang 190

Chương 6: Rà soát và Kiểm thử hệ thống
- Form được bố trí hợp lý và dễ
sử dụng
Kiểm tra bố 1. Kiểm tra title của màn hình 1. Hiển thị title của chức năng:
cục giao diện 2. Kiểm tra focus của chuột Chọn ngành học
3. Kiểm tra hiển thị thông tin 2. Focus được set vào trường
các trường và button trên màn đầu tiên có thể edit
DKH_2 hình 3. Hiển thị đầy đủ các trường :
+ Ngành học: Dropdownlist
+ Kỳ học: Dropdownlist
4. Button:
+ Vào đăng ký
Kiểm tra giao 1. Nhấn phím Ctrl - Màn hình thu nhỏ, phóng to
DKH_3 diện khi thu 2. Nhấn phim Ctrl + tương ứng và không bị vỡ giao
nhỏ, phóng to diện
Kiểm tra thứ Con trỏ di chuyển lần lượt theo
tự di chuyển Forcus vào màn hình. Nhấn thứ tự: Từ phải qua trái, từ trên
DKH_4 trỏ trên màn Tab liên tục xuống dưới.
hình khi nhấn
phím Tab
Kiểm tra thứ Forcus vào màn hình. Nhấn Con trỏ di chuyển lần lượt theo
tự con trỏ di phím Shift-Tab liên tục thứ tự: từ dưới lên trên, từ phải
chuyển qua trái.
DKH_5 ngược lại trên
màn hình khi
nhấn Shift-
Tab
Kiểm tra thực Nhấn phím Enter 1. Nếu chuộc ko focus vào
hiện chức button nào thì Thực hiện chức
năng chính năng của button chính
DKH_6
của màn hình 2. Nếu đang focus vào 1 button
khi nhấn thì sẽ thực hiện chức năng của
Enter button
Giao diện
Đăng kí học

## Trang 191

Chương 6: Rà soát và Kiểm thử hệ thống
Kiểm tra tổng Kiểm tra về bố cục, font chữ, Các label, textbox cùng font chữ
thể giao diện chính tả, màu chữ cỡ chữ, căn lề trái, có độ dài,
màn hình rộng và khoảng cách bằng nhau,
không xô lệch.
DKH_7
- Không có lỗi về chính tả, cấu
trúc câu, ngữ pháp trên màn hình
- Form được bố trí hợp lý và dễ
sử dụng
Kiểm tra bố 1. Kiểm tra title của màn hình 1. Hiển thị title của chức năng:
cục giao diện 2. Kiểm tra focus của chuột Đăng kí học
3. Kiểm tra hiển thị thông tin 2. Focus được set vào trường
các trường và button trên màn đầu tiên có thể edit
hình 3. Hiển thị đầy đủ các trường :
+ Mã SV: textview
+ Họ tên: textview
+ Ngành học: Textview
+ Tổng số tín chỉ: textview
+ Các lớp đã đăng ký: table
++ TT, Mã môn học, Tên môn
DKH_8
học, Tên lớp học phần, Xem
lịch, Sửa, Xoá
4. Button:
+ Table: Sửa
+ Table: Xoá
+ Về trang chủ
+ Tiếp tục
+ Lưu đăng kí
5. Hyperlink
+ Tên lớp học phần
+ Xem lịch
Kiểm tra giao 1. Nhấn phím Ctrl - Màn hình thu nhỏ, phóng to
DKH_9 diện khi thu 2. Nhấn phim Ctrl + tương ứng và không bị vỡ giao
nhỏ, phóng to diện
Kiểm tra thứ Con trỏ di chuyển lần lượt theo
tự di chuyển Forcus vào màn hình. Nhấn thứ tự: Từ phải qua trái, từ trên
DKH_10 trỏ trên màn Tab liên tục xuống dưới.
hình khi nhấn
phím Tab

## Trang 192

Chương 6: Rà soát và Kiểm thử hệ thống
Kiểm tra thứ Forcus vào màn hình. Nhấn Con trỏ di chuyển lần lượt theo
tự con trỏ di phím Shift-Tab liên tục thứ tự: từ dưới lên trên, từ phải
chuyển qua trái.
DKH_11 ngược lại trên
màn hình khi
nhấn Shift-
Tab
Kiểm tra thực Nhấn phím Enter 1. Nếu chuộc ko focus vào
hiện chức button nào thì Thực hiện chức
năng chính năng của button chính
DKH_12
của màn hình 2. Nếu đang focus vào 1 button
khi nhấn thì sẽ thực hiện chức năng của
Enter button
Giao diện:
Chọn môn
học
Kiểm tra tổng Kiểm tra về bố cục, font chữ, Các label, textbox cùng font chữ
thể giao diện chính tả, màu chữ cỡ chữ, căn lề trái, có độ dài,
màn hình rộng và khoảng cách bằng nhau,
không xô lệch.
DKH_13
- Không có lỗi về chính tả, cấu
trúc câu, ngữ pháp trên màn hình
- Form được bố trí hợp lý và dễ
sử dụng
Kiểm tra bố 1. Kiểm tra title của màn hình 1. Hiển thị title của chức năng:
cục giao diện 2. Kiểm tra focus của chuột Chọn môn học
3. Kiểm tra hiển thị thông tin 2. Focus được set vào trường
các trường và button trên màn đầu tiên có thể edit: Chọn môn
hình học
3. Hiển thị đầy đủ các trường :
DKH_14 +Table: TT, Mã Môn học, Tên
môn học, Số tín chỉ, Chọn
4. Button
+ Chọn: Tick TT
+ Quay lại
5. Hyperlink
+ Mã môn học

## Trang 193

Chương 6: Rà soát và Kiểm thử hệ thống
Kiểm tra giao 1. Nhấn phím Ctrl - Màn hình thu nhỏ, phóng to
DKH_15 diện khi thu 2. Nhấn phim Ctrl + tương ứng và không bị vỡ giao
nhỏ, phóng to diện
Kiểm tra thứ Con trỏ di chuyển lần lượt theo
tự di chuyển Forcus vào màn hình. Nhấn thứ tự: Từ phải qua trái, từ trên
DKH_16 trỏ trên màn Tab liên tục xuống dưới.
hình khi nhấn
phím Tab
Kiểm tra thứ Forcus vào màn hình. Nhấn Con trỏ di chuyển lần lượt theo
tự con trỏ di phím Shift-Tab liên tục thứ tự: từ dưới lên trên, từ phải
chuyển qua trái.
DKH_17 ngược lại trên
màn hình khi
nhấn Shift-
Tab
Kiểm tra thực Nhấn phím Enter 1. Nếu chuộc ko focus vào
hiện chức button nào thì Thực hiện chức
năng chính năng của button chính
DKH_18
của màn hình 2. Nếu đang focus vào 1 button
khi nhấn thì sẽ thực hiện chức năng của
Enter button
Giao diện:
Chọn lớp
học phần
Kiểm tra tổng Kiểm tra về bố cục, font chữ, Các label, textbox cùng font chữ
thể giao diện chính tả, màu chữ cỡ chữ, căn lề trái, có độ dài,
màn hình rộng và khoảng cách bằng nhau,
không xô lệch.
DKH_19
- Không có lỗi về chính tả, cấu
trúc câu, ngữ pháp trên màn hình
- Form được bố trí hợp lý và dễ
sử dụng
DKH_20 Kiểm tra bố 1. Kiểm tra title của màn hình 1. Hiển thị title của chức năng:
cục giao diện 2. Kiểm tra focus của chuột Chọn lớp học phần
3. Kiểm tra hiển thị thông tin 2. Hiển thị đầy đủ các trường :
các trường và button trên màn +Table: TT, Mã lớp, Tên lớp học
hình phần, Xem lịch, chọn
4. Button

## Trang 194

Chương 6: Rà soát và Kiểm thử hệ thống
+ Chọn môn học: Tick TT
+ Quay lại
Kiểm tra giao 1. Nhấn phím Ctrl - Màn hình thu nhỏ, phóng to
DKH_21 diện khi thu 2. Nhấn phim Ctrl + tương ứng và không bị vỡ giao
nhỏ, phóng to diện
Kiểm tra thứ Con trỏ di chuyển lần lượt theo
tự di chuyển Forcus vào màn hình. Nhấn thứ tự: Từ phải qua trái, từ trên
DKH_22 trỏ trên màn Tab liên tục xuống dưới.
hình khi nhấn
phím Tab
Kiểm tra thứ Forcus vào màn hình. Nhấn Con trỏ di chuyển lần lượt theo
tự con trỏ di phím Shift-Tab liên tục thứ tự: từ dưới lên trên, từ phải
chuyển qua trái.
DKH_23 ngược lại trên
màn hình khi
nhấn Shift-
Tab
Kiểm tra thực Nhấn phím Enter 1. Nếu chuộc ko focus vào
hiện chức button nào thì Thực hiện chức
năng chính năng của button chính
DKH_24
của màn hình 2. Nếu đang focus vào 1 button
khi nhấn thì sẽ thực hiện chức năng của
Enter button
Giao diện:
Lịch học
Kiểm tra tổng Kiểm tra về bố cục, font chữ, Các label, textbox cùng font chữ
thể giao diện chính tả, màu chữ cỡ chữ, căn lề trái, có độ dài,
màn hình rộng và khoảng cách bằng nhau,
không xô lệch.
DKH_25
- Không có lỗi về chính tả, cấu
trúc câu, ngữ pháp trên màn hình
- Form được bố trí hợp lý và dễ
sử dụng

## Trang 195

Chương 6: Rà soát và Kiểm thử hệ thống
Kiểm tra bố 1. Kiểm tra title của màn hình 1. Hiển thị title của chức năng:
cục giao diện 2. Kiểm tra focus của chuột Lịch học
3. Kiểm tra hiển thị thông tin 2. Hiển thị đầy đủ các trường :
các trường và button trên màn +Lớp học phần
DKH_26
hình + Table: TT, Tuần, Thứ, Kíp,
Giảng viên, Phòng học
4. Button
+ Quay lại
Kiểm tra giao 1. Nhấn phím Ctrl - Màn hình thu nhỏ, phóng to
DKH_27 diện khi thu 2. Nhấn phim Ctrl + tương ứng và không bị vỡ giao
nhỏ, phóng to diện
Kiểm tra thứ Con trỏ di chuyển lần lượt theo
tự di chuyển Forcus vào màn hình. Nhấn thứ tự: Từ phải qua trái, từ trên
DKH_28 trỏ trên màn Tab liên tục xuống dưới.
hình khi nhấn
phím Tab
Kiểm tra thứ Forcus vào màn hình. Nhấn Con trỏ di chuyển lần lượt theo
tự con trỏ di phím Shift-Tab liên tục thứ tự: từ dưới lên trên, từ phải
chuyển qua trái.
DKH_29 ngược lại trên
màn hình khi
nhấn Shift-
Tab
Kiểm tra thực Nhấn phím Enter 1. Nếu chuộc ko focus vào
hiện chức button nào thì Thực hiện chức
năng chính năng của button chính
DKH_30
của màn hình 2. Nếu đang focus vào 1 button
khi nhấn thì sẽ thực hiện chức năng của
Enter button
Validate các trường thông tin
Chú ý: Khi validate thông tin một trường, tất cả các trường khác hợp lệ
Trường Ngành học, Dropdownlist
Kiểm tra giá 1. Trên màn hình Đăng ký Giá trị mặc định của Ngành: để
DKH_31 trị mặc định 2. Kiểm tra giá trị mặc định trống
của trường: Ngành học
Kiểm tra 1. Focus chuột vào dropdown Hệ thống hiển thị danh sách các
DKH_32 danh sách list ngành học ngành học
ngành học

## Trang 196

Chương 6: Rà soát và Kiểm thử hệ thống
Trường Học kì, Dropdown list
Kiểm tra giá 1. Trên màn hình Đăng ký Giá trị mặc định của học kì: Học
DKH_33 trị mặc định 2. Kiểm tra giá trị mặc định kì hiện tại
của trường: Học kì
Kiểm tra 1. Focus chuột vào dropdown
danh sách list ngành học
DKH_34 Hệ thống hiển thị danh sách các
học kì
học kì
Kiểm tra button, link
Kiểm tra Kiểm tra cho phép click Luôn cho phép click button Vào
DKH_35 button Vào button Vào đăng ký đăng ký
đăng ký
Kiểm tra Trường hợp chưa có môn học Không cho phép click nút Lưu
button Lưu được đăng kí môn học
DKH_36
đăng kí Kiểm tra cho phép click
button Lưu môn học
Kiểm tra Trường hợp đã chọn được Cho phép click nút Lưu môn học
button Lưu môn học
DKH_37
đăng kí Kiểm tra cho phép click
button Lưu môn học
Kiểm tra Trường hợp chưa có môn học Không cho phép click nút
button được đăng kí Sửa/Xóa
DKH_38
Sửa/Xóa Kiểm tra cho phép click
button Sửa/Xóa
Kiểm tra Trường hợp đã chọn được Cho phép click nút Sửa/Xóa
button môn học
DKH_39
Sửa/Xóa Kiểm tra cho phép click
button Sửa/Xóa
Kiểm tra Click vào link Đăng kí học tại Hệ thống chuyển hướng đến
DKH_40 click Link tab menu màn hình đăng kí môn học
Đăng kí học
Kiểm tra Trường hợp Cho phép click nút Chọn môn
button Chọn - Trong thời gian đăng kí học
môn học - Môn học mong muốn ko
DKH_41
trùng thời gian với môn học
khác
- CL > 0
Kiểm tra Trường hợp ngoài thời gian Hệ thống hiển thị ngoài thời gian
DKH_42
button Chọn đăng kí đăng ký

## Trang 197

Chương 6: Rà soát và Kiểm thử hệ thống
môn học Không cho phép click chọn môn
học
Kiểm tra Trường hợp môn học mong Không cho phép click chọn môn
button Chọn muốn chọn có tiết bắt đầu và học
DKH_43 môn học số lượng tiết trùng với
khoảng thời gian của môn
học khác
Kiểm tra Trường hợp môn học còn lại: Không cho phép click chọn môn
DKH_44 button Chọn CL = Hết học
môn học
Kiểm tra bỏ Trường hợp môn học đã được
DKH_45 chọn môn chọn Cho phép bỏ chọn môn học
học
Chức năng
Màn hình
Đăng kí học
Kiểm tra hiển Hiển thị đúng thông tin sinh viên
thị đúng 1. Nhấn vào button [Đăng kí Hiển thị đúng thông tin ngành
thông tin - học] tại màn 'Trang chủ sinh học
trường hợp viên' Tổng số tín chỉ = 0
DKH_46
chưa đăng kí 2. Chọn ngành học M tại màn Danh sách lớp đăng kí là trống
'Chọn ngành học'
3. Chọn học kỳ N từ danh
sách
Kiểm tra hiển Hiển thị đúng thông tin sinh viên
thị đúng 1. Nhấn vào button [Đăng kí Hiển thị đúng thông tin ngành
thông tin - học] tại màn 'Trang chủ sinh học
trường hợp viên' Tổng số tín chỉ = tổng số tín chỉ
DKH_47
đã đăng kí 2. Chọn ngành học M tại màn danh sách lớp bên dưới
'Chọn ngành học' Danh sách lớp đăng kí tương
3. Chọn học kỳ N từ danh ứng với các bản ghi trong
sách tblDangKiHoc
Màn hình
Chọn môn
học

## Trang 198

Chương 6: Rà soát và Kiểm thử hệ thống
Kiểm tra hiển Không hiển thị môn học nào
thị đúng 1. Nhấn vào button [Đăng kí
thông tin - học] tại màn 'Trang chủ sinh
trường hợp viên'
không có 2. Chọn ngành học M tại màn
DKH_48 môn học 'Chọn ngành học'
3. Chọn học kỳ N từ danh
sách
4. Nhấn button [Tiếp tục] để
chuyển sang màn hình Chọn
môn học
Kiểm tra hiển Hiển thị đúng thông danh sách
thị đúng 1. Nhấn vào button [Đăng kí môn học tương ứng với
thông tin - học] tại màn 'Trang chủ sinh tblMonHocKiHoc
trường hợp viên'
có danh sách 2. Chọn ngành học M tại màn
DKH_49 môn học 'Chọn ngành học'
3. Chọn học kỳ N từ danh
sách
4. Nhấn button [Tiếp tục] để
chuyển sang màn hình Chọn
môn học
Màn hình
Chọn lớp
học phần
Kiểm tra hiển Màn hình Chọn lớp học phần
thị đúng 1. Nhấn vào button [Đăng kí trống
thông tin - học] tại màn 'Trang chủ sinh
trường hợp viên'
không có 2. Chọn ngành học M tại màn
môn học 'Chọn ngành học'
DKH_50 3. Chọn học kỳ N từ danh
sách
4. Nhấn button [Tiếp tục] để
chuyển sang màn hình Chọn
môn học
5. Tại màn hình Chọn môn
học, chọn 1 môn học (mà

## Trang 199

Chương 6: Rà soát và Kiểm thử hệ thống
không có lớp học phần)
Kiểm tra hiển Màn hình Chọn lớp học phần
thị đúng 1. Nhấn vào button [Đăng kí hiển thị đúng danh sách lớp
thông tin - học] tại màn 'Trang chủ sinh tương ứng với tblLopHocPhan
trường hợp viên'
DKH_51
có danh sách 2. Chọn ngành học M tại màn
môn học 'Chọn ngành học'
3. Chọn học kỳ N từ danh
sách
Luồng Đăng
kí học
Kiểm tra thực Đăng ký học không thành công
hiện thao tác 1. Nhấn vào button [Đăng kí
[Lưu] khi học] tại màn 'Trang chủ sinh
danh sách lớp viên'
học đã đăng 2. Chọn ngành học M tại màn
DKH_52
kí trống 'Chọn ngành học'
3. Chọn học kỳ N từ danh
sách
4. Nhấn chuột vào button
[Lưu đăng kí]

## Trang 200

Chương 6: Rà soát và Kiểm thử hệ thống
Kiểm tra Thông báo đăng ký học thành
đăng kí học 1. Nhấn vào button [Đăng kí công. Màn hình Đăng kí học
khi số tín chỉ học] tại màn 'Trang chủ sinh hiển thị đúng danh sách các môn
đủ điều kiện, viên' đã đăng kí.
các môn và 2. Chọn ngành học M tại màn Sĩ số hiện tại của các lớp học
lớp học phần 'Chọn ngành học' phần tương ứng tăng 1
đúng yêu cầu 3. Chọn học kỳ N từ danh Tổng số tín chỉ đúng
sách tblDangKiHoc bổ sung các bản
4. Nhấn chuột vào button ghi tương ứng
[Tiếp tục] tại màn 'Đăng kí
học'
DKH_53 5. Chọn môn học thuộc
trường Tên môn học tại màn
'Chọn môn học'
6. Chọn lớp học phần thuộc
trường Tên lớp học phần tại
màn 'Chọn lớp học phần'
7. Lặp lại các bước từ 4 đến 6
để chọn các lớp học phần còn
lại sao cho đủ số X tín chỉ
8. Nhấn chuột vào button
[Lưu đăng kí] tại màn 'Đăng
kí học'
Thông báo đăng ký học thành
công. Màn hình Đăng kí học
hiển thị đúng danh sách các môn
đã đăng kí.
DKH_54 Sĩ số hiện tại của các lớp học
phần tương ứng tăng 1
Tổng số tín chỉ đúng
tblDangKiHoc bổ sung các bản
ghi tương ứng
Kiểm tra Thông báo đăng ký không thành
đăng ký học công, số tín chỉ quá số lượng qui
DKH_55 với số tín chỉ định
vượt ngưỡng
cho phép tblDangKiHoc không thay đổi

## Trang 201

Chương 6: Rà soát và Kiểm thử hệ thống
Kiểm tra Thông báo đăng ký không thành
đăng ký học công, số tín chỉ chưa đạt mức qui
DKH_56 với số tín chỉ định
chưa đạt yêu
cầu tblDangKiHoc không thay đổi
Kiểm tra Đăng ký không thành công, thao
chọn môn 1. Nhấn vào button [Đăng kí tác chọn bị hủy
học đã có học] tại màn 'Trang chủ sinh
trong danh viên'
sách các môn 2. Chọn ngành học M tại màn
học đã đăng 'Chọn ngành học'
ký 3. Chọn học kỳ N từ danh
DKH_57 sách
4. Nhấn chuột vào button
[Tiếp tục] tại màn 'Đăng kí
học'
5. Chọn 1 môn học trùng với
môn học có trong danh sách
các môn đã đăng ký trước đó
tại màn 'Chọn môn học'
Kiểm tra việc Đăng ký không thành công, giao
thao tác chọn 1. Nhấn vào button [Đăng kí diện trở lại màn 'Đăng kí học'
môn học khi học] tại màn 'Trang chủ sinh
danh sách viên'
môn học rỗng 2. Chọn ngành học M tại màn
DKH_58 'Chọn ngành học'
3. Chọn học kỳ N từ danh
sách
4. Nhấn chuột vào button
[Tiếp tục] tại màn 'Đăng kí
học'

## Trang 202

Chương 6: Rà soát và Kiểm thử hệ thống
Kiểm tra việc Đăng ký không thành công, thao
chọn lớp học 1. Nhấn vào button [Đăng kí tác chọn bị hủy
phần khi sĩ số học] tại màn 'Trang chủ sinh
tối đa bằng sĩ viên'
số hiện tại 2. Chọn ngành học M tại màn
'Chọn ngành học'
3. Chọn học kỳ N từ danh
sách
DKH_59 4. Nhấn chuột vào button
[Tiếp tục] tại màn 'Đăng kí
học'
5. Chọn môn học thuộc
trường Tên môn học tại màn
'Chọn môn học'
6. Chọn lớp học phần ( có sĩ
số tối đa bằng sĩ số hiện tại )
tại màn 'Chọn lớp học phần'
Kiểm tra khi Đăng ký không thành công, thao
chọn học 1. Nhấn vào button [Đăng kí tác chọn bị hủy
phần đã trùng học] tại màn 'Trang chủ sinh
lịch học, kíp viên'
học với học 2. Chọn ngành học M tại màn
phần đã đăng 'Chọn ngành học'
ký trước đó 3. Chọn học kỳ N từ danh
sách
4. Nhấn chuột vào button
DKH_60
[Tiếp tục] tại màn 'Đăng kí
học'
5. Chọn môn học thuộc
trường Tên môn học tại màn
'Chọn môn học'
6. Chọn lớp học phần ( trùng
lịch học với lịch học của các
lớp học phần đã đăng kí) tại
màn 'Chọn lớp học phần'

## Trang 203

Chương 6: Rà soát và Kiểm thử hệ thống
Khi chưa
nhấn lưu thao 1. Nhấn vào button [Đăng kí tblDangKiHoc không thay đổi ,
tác đăng ký, học] tại màn 'Trang chủ sinh màn hình trở về trạng thái mặc
tài khoản bi viên' định
đăng xuất 2. Chọn ngành học M tại màn
hoặc thực 'Chọn ngành học'
hiện load lại 3. Chọn học kỳ N từ danh
trang, dữ liệu sách
có được lưu 4. Nhấn chuột vào button
lại? [Tiếp tục] tại màn 'Đăng kí
học'
DKH_61
5. Chọn môn học thuộc
trường Tên môn học tại màn
'Chọn môn học'
6. Chọn lớp học phần thuộc
trường Tên lớp học phần tại
màn 'Chọn lớp học phần'
7. Lặp lại các bước từ 4 đến 6
để chọn các lớp học phần còn
lại sao cho đủ số tín chỉ
8. Nhấn phím f5 trên bàn
phím
Kiểm tra Đăng ký không thành công,
đăng kí học 1. Nhấn vào button [Đăng kí thông báo lớp học phần đã đủ số
khi sĩ số tối học] tại màn 'Trang chủ sinh lượng
đa bằng sĩ số viên'
hiện tại 2. Chọn ngành học M tại màn
'Chọn ngành học'
3. Chọn học kỳ N từ danh
DKH_62 sách
4. Nhấn chuột vào button
[Tiếp tục] tại màn 'Đăng kí
học'
5. Chọn môn học thuộc
trường Tên môn học tại màn
'Chọn môn học'
6. Chọn lớp học phần thuộc

## Trang 204

Chương 6: Rà soát và Kiểm thử hệ thống
trường Tên lớp học phần tại
màn 'Chọn lớp học phần'
7. Lặp lại các bước từ 4 đến 6
để chọn các lớp học phần còn
lại sao cho đủ số tín chỉ
8. Nhấn chuột vào button
[Lưu] tại màn 'Đăng kí học'
Kiểm tra Sử dụng 2 trình duyệt và 2 tài Chỉ có 1 sinh viên đăng kí thành
đăng kí học khoản sinh viên thực hiện công
khi có 2 đăng kí học cùng 1 lớp học Sinh viên còn lại nhận thông báo
người cùng phần. Các thao tác sau tuần tự lớp đã đủ sinh viên, không đăng
đăng kí 1 lớp thực hiện cùng lúc: kí được nữa.
học phần, lớp Cả 2 cùng thực hiện các thao
học phần chỉ tác như sau theo trình tự thời
còn đăng kí gian
thêm đúng 1 1. Nhấn vào button [Đăng kí
sv học] tại màn 'Trang chủ sinh
viên'
DKH_63 2. Chọn ngành học M tại màn
'Chọn ngành học'
3. Chọn học kỳ N từ danh
sách
4. Nhấn chuột vào button
[Tiếp tục] tại màn 'Đăng kí
học'
5. Chọn môn học thuộc
trường Tên môn học tại màn
'Chọn môn học'
6. Chọn lớp học phần thuộc
trường Tên lớp học phần tại

## Trang 205

Chương 6: Rà soát và Kiểm thử hệ thống
màn 'Chọn lớp học phần'
7. Nhấn chuột vào button
[Lưu] tại màn 'Đăng kí học'
Sửa môn học
đã đăng kí
1: Nhấn chuột vào button
[Đăng kí học] từ màn 'Trang
không thực hiện sửa bản ghi
chủ sinh viên'
trong tương ứng trong
Thực hiện 2: Chọn ngành học M từ màn
tblDangKiHoc
DKH_64 sửa nhưng 'Chọn ngành học'
màn hình đăng kí học hiển thị đủ
chưa lưu 3: Nhấn vào button [Sửa] sau
danh sách môn học, kể cả môn
lớp học phần muốn sửa
đã thực hiện sửa từ trước
4. Không click button [Lưu],
thoát ra rồi đăng nhập lại, vào
lại màn hình Đăng kí học
1: Nhấn chuột vào button Thông báo cập nhật thành công.
[Đăng kí học] từ màn 'Trang Màn hình Đăng kí học hiển thị
Sửa thành chủ sinh viên' đúng danh sách các môn đã đăng
DKH_64
công 2: Chọn ngành học M từ màn kí, với lớp học phần vừa sửa.
'Chọn ngành học' tblDangKiHoc sửa bản ghi
3: Nhấn vào button [Sửa] sau tương ứng
lớp học phần muốn sửa, thực

## Trang 206

Chương 6: Rà soát và Kiểm thử hệ thống
hiện sửa sang 1 lớp học phần
khác
4: Nhấn vào button [Lưu]
Xóa môn học
đã đăng kí
Kiểm tra
thông báo 1: Nhấn chuột vào button
người dùng [Đăng kí học] từ màn 'Trang
khi thực hiện chủ sinh viên' Thông báo cho người dùng có
DKH_66
thao tác xóa 2: Chọn ngành học M từ màn chắc chắn muốn xóa hay không.
'Chọn ngành học'
3: Nhấn vào button [Xóa] sau
lớp học phần muốn xóa
Kiểm tra
thông tin của 1: Nhấn chuột vào button
"lớp học học [Đăng kí học] từ màn 'Trang
muốn xóa" chủ sinh viên'
Thông tin của "lớp học muốn
trên giao diện 2: Chọn ngành học M từ màn
xóa" không hiện trên listbox Các
DKH_67 người dùng 'Chọn ngành học'
lớp đã đăng kí, thao tác xóa
sau khi thực 3: Nhấn vào button [Xóa] sau
thành công
hiện thao tác lớp học phần muốn xóa
xóa 4. Kiểm tra thông tin của "lớp
học phần vưà xóa" trên giao
diện người dùng
Thực hiện
xoá nhưng 1: Nhấn chuột vào button
chưa lưu [Đăng kí học] từ màn 'Trang
không thực hiện xoá bản ghi
chủ sinh viên'
trong tương ứng trong
2: Chọn ngành học M từ màn
tblDangKiHoc
DKH_68 'Chọn ngành học'
màn hình đăng kí học hiển thị đủ
3: Nhấn vào button [Xóa] sau
danh sách môn học, kể cả môn
lớp học phần muốn xóa
đã thực hiện xoá từ trước
4. Không click button [Lưu],
thoát ra rồi đăng nhập lại, vào
lại màn hình Đăng kí học

## Trang 207

Chương 6: Rà soát và Kiểm thử hệ thống
Xoá thành
công 1: Nhấn chuột vào button Thông báo cập nhật thành công.
[Đăng kí học] từ màn 'Trang Màn hình Đăng kí học hiển thị
chủ sinh viên' đúng danh sách các môn đã đăng
DKH_69 2: Chọn ngành học M từ màn kí, trừ môn vừa xoá.
'Chọn ngành học' Tổng số tín chỉ giảm đúng
3: Nhấn vào button [Xóa] sau tblDangKiHoc xoá bản ghi
lớp học phần muốn xóa tương ứng
4: Nhấn vào button [Lưu]
Khi xóa học
phần đã đăng 1: Nhấn chuột vào button
Thông báo cập nhật thành công.
ký có đăng [Đăng kí học] từ màn 'Trang
Màn hình Đăng kí học hiển thị
ký được các chủ sinh viên'
đúng danh sách các môn đã cập
học phần 2: Chọn ngành học M từ màn
nhật.
trùng lịch học 'Chọn ngành học'
DKH_70 Tổng số tín chỉ cập nhật đúng
, trùng môn 3: Nhấn vào button [Xóa] sau
tblDangKiHoc xoá bản ghi
học với học lớp học phần muốn xóa
tương ứng với lớp đã xoá và
phần đó hay 4. Thực hiện các thao tác
thêm bản ghi tương ứng với lớp
không? đăng ký lại học phần vừa xóa
đã đăng kí bổ sung
( lớp học phần đủ điểu kiện
để đăng ký )
Xoá không
thành công 1: Nhấn chuột vào button
[Đăng kí học] từ màn 'Trang
chủ sinh viên' Thông báo tổng số tín chỉ < số
2: Chọn ngành học M từ màn tín chỉ tối thiểu, không thực hiện
DKH_71
'Chọn ngành học' cập nhật.
3: Nhấn vào button [Xóa] sau tblDangKiHoc không thay đổi.
lớp học phần muốn xóa
4: Nhấn vào button [Lưu
đăng kí]
Module Nhập điểm

## Trang 208

Chương 6: Rà soát và Kiểm thử hệ thống
Bảng 6.8: Hướng dẫn xây dựng Test case chức năng cho module Nhập điểm
Mã Mục đích Các bước thực hiện Kết quả mong muốn
trường kiểm thử
hợp
kiểm
thử
Chức năng Giảng viên nhập điểm
1.1
Precond: Giảng đã đăng nhập thành công
Chọn Nhập Điểm -> Hiển thị màn hình Nhập điểm
Giao diện (Phần này viết các trường hợp kiểm thử cho giao diện chung và các
giao diện cho các control)
Giao diện
chung
Giao diện
Chọn kì học
ND_1 Kiểm tra tổng Kiểm tra về bố cục, font Các label, textbox cùng font chữ
thể giao diện chữ, chính tả, màu chữ cỡ chữ, căn lề trái, có độ dài, rộng
màn hình và khoảng cách bằng nhau, không
xô lệch.
- Không có lỗi về chính tả, cấu
trúc câu, ngữ pháp trên màn hình
- Form được bố trí hợp lý và dễ sử
dụng
ND_2 Kiểm tra bố 1. Kiểm tra title của màn 1. Hiển thị title của chức năng:
cục giao diện hình Chọc kì học
2. Kiểm tra focus của chuột 2. Focus được set vào trường đầu
3. Kiểm tra hiển thị thông tiên có thể edit
tin các trường và button trên 3. Hiển thị đầy đủ các trường :
màn hình + Kì học: Dropdownlist
4. Button:
+ Tiếp tục
ND_3 Kiểm tra giao 1. Nhấn phím Ctrl - Màn hình thu nhỏ, phóng to tương
diện khi thu 2. Nhấn phim Ctrl + ứng và không bị vỡ giao diện
nhỏ, phóng to

## Trang 209

Chương 6: Rà soát và Kiểm thử hệ thống
ND_4 Kiểm tra thứ Con trỏ di chuyển lần lượt theo
tự di chuyển Forcus vào màn hình. Nhấn thứ tự: Từ phải qua trái, từ trên
trỏ trên màn Tab liên tục xuống dưới.
hình khi nhấn
phím Tab
ND_5 Kiểm tra thứ Forcus vào màn hình. Nhấn Con trỏ di chuyển lần lượt theo
tự con trỏ di phím Shift-Tab liên tục thứ tự: từ dưới lên trên, từ phải
chuyển ngược qua trái.
lại trên màn
hình khi nhấn
Shift-Tab
ND_6 Kiểm tra thực Nhấn phím Enter 1. Nếu chuột không focus vào
hiện chức button nào thì Thực hiện chức
năng chính năng của button chính
của màn hình 2. Nếu đang focus vào 1 button thì
khi nhấn sẽ thực hiện chức năng của button
Enter
Giao diện
Chọn môn
học
ND_7 Kiểm tra tổng Kiểm tra về bố cục, font Các label, textbox cùng font chữ
thể giao diện chữ, chính tả, màu chữ cỡ chữ, căn lề trái, có độ dài, rộng
màn hình và khoảng cách bằng nhau, không
xô lệch.
- Không có lỗi về chính tả, cấu
trúc câu, ngữ pháp trên màn hình
- Form được bố trí hợp lý và dễ sử
dụng
ND_8 Kiểm tra bố 1. Kiểm tra title của màn 1. Hiển thị title của chức năng:
cục giao diện hình Chọc môn học
2. Kiểm tra focus của chuột 2. Focus được set vào trường đầu
3. Kiểm tra hiển thị thông tiên có thể edit
tin các trường và button trên 3. Hiển thị đầy đủ các trường :
màn hình + Table: TT, Mã môn học, Tên
môn học, Số tín chỉ
4. Button:
+ Quay lại
5. Hyperlink:

## Trang 210

Chương 6: Rà soát và Kiểm thử hệ thống
+ Mã môn học
ND_9 Kiểm tra giao 1. Nhấn phím Ctrl - Màn hình thu nhỏ, phóng to tương
diện khi thu 2. Nhấn phim Ctrl + ứng và không bị vỡ giao diện
nhỏ, phóng to
ND_10 Kiểm tra thứ Con trỏ di chuyển lần lượt theo
tự di chuyển Forcus vào màn hình. Nhấn thứ tự: Từ phải qua trái, từ trên
trỏ trên màn Tab liên tục xuống dưới.
hình khi nhấn
phím Tab
ND_11 Kiểm tra thứ Forcus vào màn hình. Nhấn Con trỏ di chuyển lần lượt theo
tự con trỏ di phím Shift-Tab liên tục thứ tự: từ dưới lên trên, từ phải
chuyển ngược qua trái.
lại trên màn
hình khi nhấn
Shift-Tab
ND_12 Kiểm tra thực Nhấn phím Enter 1. Nếu chuột không focus vào
hiện chức button nào thì Thực hiện chức
năng chính năng của button chính
của màn hình 2. Nếu đang focus vào 1 button thì
khi nhấn sẽ thực hiện chức năng của button
Enter
Giao diện:
Chọn lớp học
phần
ND_13 Kiểm tra tổng Kiểm tra về bố cục, font Các label, textbox cùng font chữ
thể giao diện chữ, chính tả, màu chữ cỡ chữ, căn lề trái, có độ dài, rộng
màn hình và khoảng cách bằng nhau, không
xô lệch.
- Không có lỗi về chính tả, cấu
trúc câu, ngữ pháp trên màn hình
- Form được bố trí hợp lý và dễ sử
dụng

## Trang 211

Chương 6: Rà soát và Kiểm thử hệ thống
ND_14 Kiểm tra bố 1. Kiểm tra title của màn 1. Hiển thị title của chức năng:
cục giao diện hình Chọc lớp học phần
2. Kiểm tra focus của chuột 2. Focus được set vào trường đầu
3. Kiểm tra hiển thị thông tiên có thể edit
tin các trường và button trên 3. Hiển thị đầy đủ các trường :
màn hình + Table: TT, Mã lớp, Tên lớp học
phần
4. Button:
+ Quay lại
5. Hyperlink:
+ Mã lớp
ND_15 Kiểm tra giao 1. Nhấn phím Ctrl - Màn hình thu nhỏ, phóng to tương
diện khi thu 2. Nhấn phim Ctrl + ứng và không bị vỡ giao diện
nhỏ, phóng to
ND_16 Kiểm tra thứ Con trỏ di chuyển lần lượt theo
tự di chuyển Forcus vào màn hình. Nhấn thứ tự: Từ phải qua trái, từ trên
trỏ trên màn Tab liên tục xuống dưới.
hình khi nhấn
phím Tab
ND_17 Kiểm tra thứ Forcus vào màn hình. Nhấn Con trỏ di chuyển lần lượt theo
tự con trỏ di phím Shift-Tab liên tục thứ tự: từ dưới lên trên, từ phải
chuyển ngược qua trái.
lại trên màn
hình khi nhấn
Shift-Tab
ND_18 Kiểm tra thực Nhấn phím Enter 1. Nếu chuột không focus vào
hiện chức button nào thì Thực hiện chức
năng chính năng của button chính
của màn hình 2. Nếu đang focus vào 1 button thì
khi nhấn sẽ thực hiện chức năng của button
Enter
Giao diện:
Nhập điểm
ND_19 Kiểm tra tổng Kiểm tra về bố cục, font Các label, textbox cùng font chữ
thể giao diện chữ, chính tả, màu chữ cỡ chữ, căn lề trái, có độ dài, rộng
màn hình và khoảng cách bằng nhau, không
xô lệch.
- Không có lỗi về chính tả, cấu

## Trang 212

Chương 6: Rà soát và Kiểm thử hệ thống
trúc câu, ngữ pháp trên màn hình
- Form được bố trí hợp lý và dễ sử
dụng
ND_20 Kiểm tra bố 1. Kiểm tra title của màn 1. Hiển thị title của chức năng:
cục giao diện hình Nhập điểm
2. Kiểm tra focus của chuột 2. Hiển thị đầy đủ các trường :
3. Kiểm tra hiển thị thông + Giảng viên: Tên giảng viên
tin các trường và button trên + Môn học: Tên môn học
màn hình + Lớp học phần: Mã lớp học phần
+ Table: TT, Mã sinh viên, Họ
tên, Điểm tp1, Điểm tp2, Điểm
tp3, Điểm thi, Điểm TB, Điểm
chữ
3. Button
+ Quay lại
+ Tái thiết lập
+ Lưu
ND_21 Kiểm tra giao 1. Nhấn phím Ctrl - Màn hình thu nhỏ, phóng to tương
diện khi thu 2. Nhấn phim Ctrl + ứng và không bị vỡ giao diện
nhỏ, phóng to
ND_22 Kiểm tra thứ Con trỏ di chuyển lần lượt theo
tự di chuyển Forcus vào màn hình. Nhấn thứ tự: Từ phải qua trái, từ trên
trỏ trên màn Tab liên tục xuống dưới.
hình khi nhấn
phím Tab
ND_23 Kiểm tra thứ Forcus vào màn hình. Nhấn Con trỏ di chuyển lần lượt theo
tự con trỏ di phím Shift-Tab liên tục thứ tự: từ dưới lên trên, từ phải
chuyển ngược qua trái.
lại trên màn
hình khi nhấn
Shift-Tab
ND_24 Kiểm tra thực Nhấn phím Enter 1. Nếu chuột không focus vào
hiện chức button nào thì Thực hiện chức
năng chính năng của button chính
của màn hình 2. Nếu đang focus vào 1 button thì
khi nhấn sẽ thực hiện chức năng của button

## Trang 213

Chương 6: Rà soát và Kiểm thử hệ thống
Enter
Validate các trường thông tin
Chú ý: Khi validate thông tin một trường, tất cả các trường khác hợp lệ
Trường Học kì, Dropdown list - màn hình
Chọn học kì
ND_25 Kiểm tra giá 1. Trên màn hình Chọn môn Giá trị mặc định của học kì: Học
trị mặc định học kì 1, năm học 2019-2020
2. Kiểm tra giá trị mặc định
của trường: Chọn học kì
ND_26 Kiểm tra danh 1. Focus chuột vào Hệ thống hiển thị danh sách các
sách học kì dropdown list Học kỳ học kì trong năm
Kiểm tra button, link
ND_27 Kiểm tra Trường hợp chọn học kỳ Cho phép click nút Lưu
button Active
Lưu/màn hình Kiểm tra cho phép click
Nhập điểm button Lưu điểm
ND_28 Kiểm tra Trường hợp chọn học kỳ Không cho phép click nút Lưu
button InActive
Lưu/Màn hình Kiểm tra cho phép click
Nhập điểm button Lưu điểm
ND_29 Kiểm tra Trường hợp chọn học kỳ Cho phép click nút Tái thiết lập
button Tái Active
thiết lập/Màn Kiểm tra cho phép click
hình nhập button Tái thiết lập
điểm
ND_30 Kiểm tra Trường hợp chọn học kỳ Không cho phép click nút Tái
button Tái InActive thiết lập
thiết lập/Màn Kiểm tra cho phép click
hình nhập button Tái thiết lập
điểm
ND_31 Check Kiểm tra cho phép click Hệ thống cho phép click hyperlink
hyperlink Mã hyperlink Mã Môn Học Mã Môn Học, hệ thống hiện danh
môn học/Màn sách các lớp học phần
hình Chọn
môn học

## Trang 214

Chương 6: Rà soát và Kiểm thử hệ thống
ND_32 Check Kiểm tra cho phép click Hệ thống cho phép click hyper
hyperlink Mã hyperlink Mã Lớp Mã Lớp, hệ thống hiện giao diện
lớp/Màn hình nhập điểm cho sinh viên
Chọn lớp học
phần
Trường Điểm thành phần, textbox - màn
hình Nhập điểm
ND_33 Kiểm tra giá 1. Trên màn hình Nhập Giá trị mặc định là trống
trị mặc định điểm
2. Kiểm tra giá trị mặc định
của các trường Điểm thành
phần
ND_34 Kiểm tra bỏ 1. Trên màn hình Nhập 1. Hiển thị thông báo bắt buộc
trống trường điểm nhập điểm thành phần
nhập 2. Không nhập dữ liệu vào 2. Set focus vào trường lỗi
trường điểm thành phần
3. Click Button [Lưu]
ND_35 Kiểm tra khi 1.Thực hiện CTRL+V để
thực hiện paste nội dung ở nơi khác Cho phép Copy/paste và thỏa mãn
CTRL+V để vào trường Điểm thành điều kiện như khi nhập dữ liệu
paste nội dung phần
ở nơi khác 2. Click button [Lưu]
vào textbox
ND_36 Kiểm tra trim 1. Nhập điểm có space ở 1. Thực hiện thành công
dấu space đầu và cuối 2. Thực hiện trim space ở đầu và
2. Các thông tin khác được cuối trường dữ liệu
nhập hợp lệ
3. Ấn button [Lưu]
ND_37 Kiểm tra nhập 1. Nhập điểm không hợp lệ 1. Hiển thị thông báo nhập sai,
giá trị không (là chữ, số <0, >10) yêu cầu nhập lại
hợp lệ 2. Các thông tin khác được 2. Set focus vào trường lỗi
nhập hợp lệ
3. Ấn button [Lưu]
ND_38 Kiểm tra nhập 1. Nhập điểm hợp lệ tại 1. Thực hiện thành công
giá trị hợp lệ biên (0, 10) và trong biên
(từ 0 đến 10)
2. Các thông tin khác được
nhập hợp lệ

## Trang 215

Chương 6: Rà soát và Kiểm thử hệ thống
3. Ấn button [Lưu]
Chức năng (Phần này viết các trường hợp kiểm thử cho các chức năng trong
module Nhập điểm)
Màn hình: Chọn môn học
ND_39 Kiểm tra hiển Danh sách môn học tương ứng với
thị đúng thông 1. Từ màn hình Trang chủ CSDL: các môn học (tblMonHoc)
tin - trường giảng viên, click button trong học kì (tblMonHocKiHoc)
hợp chọn học [Nhập điểm] có lớp học phần (tblLopHocPhan)
kỳ Active 2. Tại màn hình Chọn môn mà giảng viên (tblGiangVien) có
học, nhấn vào Dropdownlist lịch dạy (tblLichHoc)
[Chọn học kỳ], chọn học kỳ
active
ND_40 Kiểm tra hiển Hiển thị danh sách rỗng
thị không có 1. Từ màn hình Trang chủ
thông tin - giảng viên, click button
trường hợp [Nhập điểm]
chọn học kỳ 2. Tại màn hình Chọn môn
Active, nhưng học, nhấn vào Dropdownlist
giáo viên [Chọn học kỳ], chọn học kỳ
không dạy active nhưng giáo viên đó
môn nào không dạy môn nào
ND_41 Kiểm tra hiển Hiển thị thông báo "Học kì không
thị không có 1. Từ màn hình Trang chủ hiệu lực, không thể nhập điểm!"
thông tin - giảng viên, click button và không cho chọn môn học.
trường hợp [Nhập điểm]
chọn học kỳ 2. Tại màn hình Chọn môn
InActive học, nhấn vào Dropdownlist
[Chọn học kỳ], chọn học kỳ
in active
Màn hình: Chọn lớp học phần

## Trang 216

Chương 6: Rà soát và Kiểm thử hệ thống
ND_42 Kiểm tra hiển Danh sách lớp học phần tương
thị đúng thông 1. Từ màn hình Trang chủ ứng với CSDL: lớp học phần
tin giảng viên, click button (tblLopHocPhan) mà giảng viên
[Nhập điểm] (tblGiangVien) có lịch dạy
2. Tại màn hình Chọn môn (tblLichHoc) của môn học
học, nhấn vào Dropdownlist (tblMonHoc)
[Chọn học kỳ], chọn học kỳ
active
3. Chọn 1 môn học
Màn hình: Nhập điểm
ND_43 Kiểm tra hiển Hệ thống hiển thị đúng tên giảng
thị đúng thông 1. Từ màn hình Trang chủ viên, tên môn học, mã lớp học
tin - sinh viên giảng viên, click button phần vừa chọn.
chưa có điểm. [Nhập điểm] Hệ thống hiển thị đúng mã sinh
2. Tại màn hình Chọn môn viên, tên sinh viên (tblSinhVien,
học, nhấn vào Dropdownlist tblThanhVien, tblHoTen) của lớp
[Chọn học kỳ], chọn học kỳ học phần (tblLopHocPhan) mà
active sinh viên đã đăng ký học
3. Chọn 1 môn học (tblSinhVienKhoa,
3. Tại màn hình Lớp học tblDangkihoc); các trường điểm
phần hiển thị ra, chọn lớp rỗng
học phần muốn nhập điểm
4. Tại màn hình nhập điểm,
kiểm tra thông tin sinh viên
hiển thị ra
ND_44 Kiểm tra hiển
thị đúng thông 1. Từ màn hình Trang chủ Hệ thống hiển thị đúng điểm của
tin - sinh viên giảng viên, click button từng sinh viên trong danh sách
đã có điểm. [Nhập điểm] tương ứng với tblKetQua
2. Tại màn hình Chọn môn Cột điểm trung bình và điểm chữ
học, nhấn vào Dropdownlist được tính đúng.
[Chọn học kỳ], chọn học kỳ
active
3. Chọn 1 môn học
3. Tại màn hình Lớp học
phần hiển thị ra, chọn lớp
học phần muốn nhập điểm
4. Tại màn hình nhập điểm,

## Trang 217

Chương 6: Rà soát và Kiểm thử hệ thống
kiểm tra thông tin sinh viên
hiển thị ra
ND_45 Nhập điểm Cột điểm trung bình và điểm chữ
thành công 1. Từ màn hình Trang chủ được tính đúng.
- Chưa có giảng viên, click button Hệ thống lưu điểm và quay về
điểm sinh [Nhập điểm] giao diện chính của giảng viên.
viên 2. Tại màn hình Chọn môn Điểm được lưu vào CSDL
- Nhập đầu học, nhấn vào Dropdownlist tblKetQua tương ứng với từng
điểm cho tất [Chọn học kỳ], chọn học kỳ sinh viên
cả sinh viên active
3. Chọn 1 môn học
3. Tại màn hình Lớp học
phần hiển thị ra, chọn lớp
học phần muốn nhập điểm
4. Tại màn hình nhập điểm,
Giảng viên nhập điểm hợp
lệ cho đầu điểm muốn nhập
cho tất cả sinh viên trong
danh sách
5. Click nút Lưu

## Trang 218

Chương 6: Rà soát và Kiểm thử hệ thống
ND_46 Nhập điểm Cột điểm trung bình và điểm chữ
thành công 1. Từ màn hình Trang chủ được cập nhật đúng.
- Đã có điểm giảng viên, click button Hệ thống lưu điểm và quay về
sinh viên [Nhập điểm] giao diện chính của giảng viên
- Nhập đầu 2. Tại màn hình Chọn môn Điểm được lưu vào CSDL
điểm cho tất học, nhấn vào Dropdownlist tblKetQua tương ứng với từng
cả sinh viên [Chọn học kỳ], chọn học kỳ sinh viên
active
3. Chọn 1 môn học
3. Tại màn hình Lớp học
phần hiển thị ra, chọn lớp
học phần muốn nhập điểm
4. Tại màn hình nhập điểm,
Giảng viên nhập điểm hợp
lệ cho đầu điểm muốn nhập
cho tất cả sinh viên trong
danh sách
5. Click nút Lưu
ND_47 Nhập điểm Cột điểm trung bình và điểm chữ
thành công 1. Từ màn hình Trang chủ được cập nhật đúng.
- Chưa có giảng viên, click button Hệ thống lưu điểm và quay về
điểm sinh [Nhập điểm] giao diện chính của giảng viên
viên 2. Tại màn hình Chọn môn Điểm được lưu vào CSDL
- Nhập đầu học, nhấn vào Dropdownlist tblKetQua tương ứng với từng
điểm cho tất [Chọn học kỳ], chọn học kỳ sinh viên
cả sinh viên active
sao cho có đủ 3. Chọn 1 môn học
loại điểm chữ 3. Tại màn hình Lớp học
A, B, C, D, E, phần hiển thị ra, chọn lớp
F học phần muốn nhập điểm
4. Tại màn hình nhập điểm,
Giảng viên nhập điểm hợp
lệ cho đầu điểm muốn nhập
cho tất cả sinh viên trong
danh sách sao cho có đủ loại
điểm chữ A, B, C, D, E, F
tại biên và trong biên

## Trang 219

Chương 6: Rà soát và Kiểm thử hệ thống
5. Click nút Lưu
ND_48 Nhập điểm Cột điểm trung bình và điểm chữ
thành công 1. Từ màn hình Trang chủ được cập nhật đúng.
- Đã có điểm giảng viên, click button Hệ thống lưu điểm mới và quay
sinh viên [Nhập điểm] về giao diện chính của giảng viên
- Nhập đầu 2. Tại màn hình Chọn môn Điểm được lưu vào CSDL
điểm cho một học, nhấn vào Dropdownlist tblKetQua tương ứng với các sinh
số sinh viên [Chọn học kỳ], chọn học kỳ viên đã cập nhật
active
3. Chọn 1 môn học
3. Tại màn hình Lớp học
phần hiển thị ra, chọn lớp
học phần muốn nhập điểm
4. Tại màn hình nhập điểm,
Giảng viên nhập điểm hợp
lệ cho đầu điểm muốn nhập
cho một số sinh viên trong
danh sách
5. Click nút Lưu

## Trang 220

Chương 6: Rà soát và Kiểm thử hệ thống
ND_49 Nhập điểm Afer step 1: hệ thống hiển thị
không thành 1. Từ màn hình Trang chủ danh sách các môn học do giảng
công giảng viên, click button viên dạy của kì đã chọn ( Mã,
- Chưa có [Nhập điểm] Tên, Số tín chỉ, Mô tả)
điểm sinh 2. Tại màn hình Chọn môn After step 2: Hệ thống hiển thị
viên học, nhấn vào Dropdownlist danh sách các lớp học phần do
- Nhập đầu [Chọn học kỳ], chọn học kỳ giảng viên dạy ( Mã, tên, sĩ số
điểm cho một active thực, phòng học , ngày học, kíp
số sinh viên 3. Chọn 1 môn học học)
3. Tại màn hình Lớp học After step 3: Hệ thống hiển thị
phần hiển thị ra, chọn lớp danh sách các sinh viên đăng ký
học phần muốn nhập điểm lớp học phần: Thứ tự, Mã sinh
4. Tại màn hình nhập điểm, viên, Họ tên, Các đầu điểm thàn
Giảng viên nhập điểm phần, điểm thi, cột trung bình
KHÔNG HỢP LỆ cho đầu môn, điểm chữ được tự tính sau
điểm muốn nhập cho một số khi nhập
sinh viên trong danh sách After step 5: Hệ thống không lưu
5. Click nút Lưu điểm của sinh viên
ND_50 Nhập điểm 1. Tại màn hình nhập điểm, Afer step 1: hệ thống hiển thị
thành công giảng viên chọn học kì danh sách các môn học do giảng
- Đã có điểm Active viên dạy của kì đã chọn ( Mã,
sinh viên 2. Giảng viên tìm kiếm môn Tên, Số tín chỉ, Mô tả)
- Nhập đầu học và chọn môn học After step 2: Hệ thống hiển thị
điểm cho một 3. Giảng viên chọn lớp học danh sách các lớp học phần do
số sinh viên phần muốn nhập điểm giảng viên dạy ( Mã, tên, sĩ số
4. Giảng viên nhậpđiểm hợp thực, phòng học , ngày học, kíp
lệ cho đầu điểm muốn nhập học)
cho tất cả sinh viên trong After step 3: Hệ thống hiển thị
danh sách danh sách các sinh viên đăng ký
5. Không click nút Lưu lớp học phần, và điểm nếu code
điểm ( ở chế độ Xem) : Thứ tự, Mã sinh
viên, Họ tên, Các đầu điểm thàn
phần, điểm thi, cột trung bình
môn, điểm chữ được tự tính sau
khi nhập
After step 5: Hệ thống không lưu
điểm cho sinh viên

## Trang 221

Chương 6: Rà soát và Kiểm thử hệ thống
ND_51 Nhập điểm 1. Tại màn hình nhập điểm, Afer step 1: hệ thống hiển thị
thành công giảng viên chọn học kì danh sách các môn học do giảng
- Chưa có Active viên dạy của kì đã chọn ( Mã,
điểm sinh 2. Giảng viên tìm kiếm môn Tên, Số tín chỉ, Mô tả)
viên học và chọn môn học After step 2: Hệ thống hiển thị
- Nhập đầu 3. Giảng viên chọn lớp học danh sách các lớp học phần do
điểm cho một phần muốn nhập điểm giảng viên dạy ( Mã, tên, sĩ số
số sinh viên 4. Giảng viên nhậpđiểm hợp thực, phòng học , ngày học, kíp
lệ cho đầu điểm muốn nhập học)
cho một số sinh viên trong After step 3: Hệ thống hiển thị
danh sách danh sách các sinh viên đăng ký
5. Click nút Lưu lớp học phần: Thứ tự, Mã sinh
6 Click Nút Hủy viên, Họ tên, Các đầu điểm thàn
phần, điểm thi, cột trung bình
môn, điểm chữ được tự tính sau
khi nhập
After step 5: Hệ thống hiển thị
thông báo: Bạn chưa nhập điểm
cho tất cả sinh viên
After step 6: Hệ thống đóng
popup message, và ở lại trang
nhập điểm
ND_52 Nhập điểm 1. Tại màn hình nhập điểm, Afer step 1: hệ thống hiển thị
thành công giảng viên chọn học kì danh sách các môn học do giảng
- Đã có điểm Active viên dạy của kì đã chọn ( Mã,
sinh viên 2. Giảng viên tìm kiếm môn Tên, Số tín chỉ, Mô tả)
- Nhập đầu học và chọn môn học After step 2: Hệ thống hiển thị
điểm cho một 3. Giảng viên chọn lớp học danh sách các lớp học phần do
số sinh viên phần muốn nhập điểm giảng viên dạy ( Mã, tên, sĩ số
4. Giảng viên nhậpđiểm hợp thực, phòng học , ngày học, kíp
lệ cho đầu điểm muốn nhập học)
cho một số sinh viên trong After step 3: Hệ thống hiển thị
danh sách danh sách các sinh viên đăng ký
5. Click nút Lưu lớp học phần, và điểm nếu code
6 Click nút Hủy ( ở chế độ Xem) : Thứ tự, Mã sinh
viên, Họ tên, Các đầu điểm thàn
phần, điểm thi, cột trung bình

## Trang 222

Chương 6: Rà soát và Kiểm thử hệ thống
môn, điểm chữ được tự tính sau
khi nhập
After step 5: Hệ thống hiển thị
thông báo: Bạn chưa nhập điểm
cho tất cả sinh viên
After step 6: Hệ thống không
chưa lưu điểm của sinh viên và
vẫn ở trang nhập điểm
ND_53 Nhập điểm 1. Tại màn hình nhập điểm, Hệ thống tự động chuyển kí tự
không hợp lệ giảng viên chọn học kì đặc biệt thành trống
Active
2. Giảng viên tìm kiếm môn
học và chọn môn học
3. Giảng viên chọn lớp học
phần muốn nhập điểm
4. Giảng viên nhập điểm có
kí tự đặc biệt (khác kí tự .)
ND_54 Nhập điểm 1. Tại màn hình nhập điểm, Hệ thống tự động chuyển thành
không hợp lệ giảng viên chọn học kì trống
Active
2. Giảng viên tìm kiếm môn
học và chọn môn học
3. Giảng viên chọn lớp học
phần muốn nhập điểm
4. Giảng viên nhập điểm
>10
ND_52 Nhập điểm 1. Tại màn hình nhập điểm, Hệ thống tự động làm tròn theo
không hợp lệ giảng viên chọn học kì quy tắc lên xuống theo format
Active A.C ( C có 1 chữ số)
2. Giảng viên tìm kiếm môn
học và chọn môn học
3. Giảng viên chọn lớp học
phần muốn nhập điểm
4. Giảng viên nhập điểm có

## Trang 223

Chương 6: Rà soát và Kiểm thử hệ thống
dạng A.B( B> 1 chữ số)
Module Thống kê theo loại học lực
Bảng 6.9: Hướng dẫn xây dựng Test case chức năng cho module thống kê theo học lực
Mã
trường
Mục đích kiểm
hợp Các bước thực hiện Kết quả mong muốn
thử
kiểm
thử
Quản lý xem thống kê theo
Chức năng 1.3
học lực
Precond: Quản lý đăng nhập thành công
Chọn Xem thống kê -> Hiển thị màn hình Thống kê-> Chọn thống kê Loại học
lực
Giao diện (Phần này viết các trường hợp kiểm thử cho giao diện chung và các
giao diện cho các control)
Giao diện
chung
Giao diện
Trang chủ
Quản lý
Các label, textbox cùng font
chữ cỡ chữ, căn lề trái, có độ
dài, rộng và khoảng cách bằng
Kiểm tra tổng Kiểm tra về bố cục, font chữ, nhau, không xô lệch.
TK_1 thể giao diện chính tả, màu chữ - Không có lỗi về chính tả, cấu
màn hình trúc câu, ngữ pháp trên màn
hình
- Form được bố trí hợp lý và
dễ sử dụng

## Trang 224

Chương 6: Rà soát và Kiểm thử hệ thống
1. Hiển thị title của chức năng
2. Focus được set vào trường
1. Kiểm tra title của màn hình
đầu tiên có thể edit
2. Kiểm tra focus của chuột
Kiểm tra bố cục 3. Hiển thị đầy đủ các trường :
TK_2 3. Kiểm tra hiển thị thông tin
giao diện + Mã NV: textview
các trường và button trên màn
+ Tên NV: Textview
hình
4. Button
+ Xem thống kê
Kiểm tra giao Màn hình thu nhỏ, phóng to
1. Nhấn phím Ctrl -
TK_3 diện khi thu tương ứng và không bị vỡ giao
2. Nhấn phim Ctrl +
nhỏ, phóng to diện
Kiểm tra thứ tự
di chuyển trỏ Con trỏ di chuyển lần lượt theo
TK_4 trên màn hình Forcus vào màn hình. Nhấn thứ tự: Từ phải qua trái, từ trên
khi nhấn phím Tab liên tục xuống dưới.
Tab
Kiểm tra thứ tự
con trỏ di
Con trỏ di chuyển lần lượt theo
chuyển ngược Forcus vào màn hình. Nhấn
TK_5 thứ tự: từ dưới lên trên, từ phải
lại trên màn phím Shift-Tab liên tục
qua trái.
hình khi nhấn
Shift-Tab
1. Nếu chuộc ko focus vào
Kiểm tra thực
button nào thì Thực hiện chức
hiện chức năng
năng của button chính
TK_6 chính của màn Nhấn phím Enter
2. Nếu đang focus vào 1 button
hình khi nhấn
thì sẽ thực hiện chức năng của
Enter
button
Giao diện
Chọn thống kê
Các label, textbox cùng font
chữ cỡ chữ, căn lề trái, có độ
dài, rộng và khoảng cách bằng
Kiểm tra tổng Kiểm tra về bố cục, font chữ,
nhau, không xô lệch.
TK_7 thể giao diện chính tả, màu chữ
- Không có lỗi về chính tả, cấu
màn hình
trúc câu, ngữ pháp trên màn
hình
- Form được bố trí hợp lý và

## Trang 225

Chương 6: Rà soát và Kiểm thử hệ thống
dễ sử dụng
1. Hiển thị title của chức năng
2. Focus được set vào trường
đầu tiên có thể edit
1. Kiểm tra title của màn hình
3. Hiển thị đầy đủ các trường :
2. Kiểm tra focus của chuột
Kiểm tra bố cục + Chọn Thống kê: Dropdown
TK_8 3. Kiểm tra hiển thị thông tin
giao diện list: TK Loại học lực, TK sinh
các trường và button trên màn
viên, TK môn học
hình
+ Chọn học kì: Dropdownlist
4. Button
+ Xem
Kiểm tra giao Màn hình thu nhỏ, phóng to
1. Nhấn phím Ctrl -
TK_9 diện khi thu tương ứng và không bị vỡ giao
2. Nhấn phim Ctrl +
nhỏ, phóng to diện
Kiểm tra thứ tự
di chuyển trỏ Con trỏ di chuyển lần lượt theo
TK_10 trên màn hình Forcus vào màn hình. Nhấn thứ tự: Từ phải qua trái, từ trên
khi nhấn phím Tab liên tục xuống dưới.
Tab
Kiểm tra thứ tự
con trỏ di
Con trỏ di chuyển lần lượt theo
chuyển ngược Forcus vào màn hình. Nhấn
TK_11 thứ tự: từ dưới lên trên, từ phải
lại trên màn phím Shift-Tab liên tục
qua trái.
hình khi nhấn
Shift-Tab
1. Nếu chuộc ko focus vào
Kiểm tra thực
button nào thì Thực hiện chức
hiện chức năng
năng của button chính
TK_12 chính của màn Nhấn phím Enter
2. Nếu đang focus vào 1 button
hình khi nhấn
thì sẽ thực hiện chức năng của
Enter
button
Giao diện
Thống kê loại
học lực

## Trang 226

Chương 6: Rà soát và Kiểm thử hệ thống
Các label, textbox cùng font
chữ cỡ chữ, căn lề trái, có độ
dài, rộng và khoảng cách bằng
Kiểm tra tổng Kiểm tra về bố cục, font chữ, nhau, không xô lệch.
TK_13 thể giao diện chính tả, màu chữ - Không có lỗi về chính tả, cấu
màn hình trúc câu, ngữ pháp trên màn
hình
- Form được bố trí hợp lý và
dễ sử dụng
1. Hiển thị title của chức năng
2. Focus được set vào trường
đầu tiên có thể edit:
3. Hiển thị đầy đủ các trường :
1. Kiểm tra title của màn hình
+ Học kì: Textview
2. Kiểm tra focus của chuột
Kiểm tra bố cục + Table: TT, Loại HL, Số
TK_14 3. Kiểm tra hiển thị thông tin
giao diện lượng SV đạt, Điểm TB sinh
các trường và button trên màn
viên đạt
hình
4. Button
+ Quay lại
5. Hyperlink
+ Loại HL
Kiểm tra giao Màn hình thu nhỏ, phóng to
1. Nhấn phím Ctrl -
TK_15 diện khi thu tương ứng và không bị vỡ giao
2. Nhấn phim Ctrl +
nhỏ, phóng to diện
Kiểm tra thứ tự
di chuyển trỏ Con trỏ di chuyển lần lượt theo
TK_16 trên màn hình Forcus vào màn hình. Nhấn thứ tự: Từ phải qua trái, từ trên
khi nhấn phím Tab liên tục xuống dưới.
Tab
Kiểm tra thứ tự
con trỏ di
Con trỏ di chuyển lần lượt theo
chuyển ngược Forcus vào màn hình. Nhấn
TK_17 thứ tự: từ dưới lên trên, từ phải
lại trên màn phím Shift-Tab liên tục
qua trái.
hình khi nhấn
Shift-Tab

## Trang 227

Chương 6: Rà soát và Kiểm thử hệ thống
1. Nếu chuộc ko focus vào
Kiểm tra thực
button nào thì Thực hiện chức
hiện chức năng
năng của button chính
TK_18 chính của màn Nhấn phím Enter
2. Nếu đang focus vào 1 button
hình khi nhấn
thì sẽ thực hiện chức năng của
Enter
button
Giao diện
Thống kê sinh
viên
Các label, textbox cùng font
chữ cỡ chữ, căn lề trái, có độ
dài, rộng và khoảng cách bằng
Kiểm tra tổng Kiểm tra về bố cục, font chữ, nhau, không xô lệch.
TK_19 thể giao diện chính tả, màu chữ - Không có lỗi về chính tả, cấu
màn hình trúc câu, ngữ pháp trên màn
hình
- Form được bố trí hợp lý và
dễ sử dụng
1. Hiển thị title của chức năng
2. Hiển thị đầy đủ các trường :
+ Loại học lực: Textview
1. Kiểm tra title của màn hình
+ Học kì: Textview
2. Kiểm tra focus của chuột
Kiểm tra bố cục + Table: TT, Mã sv, Tên sv,
TK_20 3. Kiểm tra hiển thị thông tin
giao diện Ngành, Tổng tc, Điểm TB
các trường và button trên màn
3. Hyperlink
hình
+ Tên SV
4. Button
+ Quay lại
Kiểm tra giao Màn hình thu nhỏ, phóng to
1. Nhấn phím Ctrl -
TK_21 diện khi thu tương ứng và không bị vỡ giao
2. Nhấn phim Ctrl +
nhỏ, phóng to diện
Kiểm tra thứ tự
di chuyển trỏ Con trỏ di chuyển lần lượt theo
TK_22 trên màn hình Forcus vào màn hình. Nhấn thứ tự: Từ phải qua trái, từ trên
khi nhấn phím Tab liên tục xuống dưới.
Tab

## Trang 228

Chương 6: Rà soát và Kiểm thử hệ thống
Kiểm tra thứ tự
con trỏ di
Con trỏ di chuyển lần lượt theo
chuyển ngược Forcus vào màn hình. Nhấn
TK_23 thứ tự: từ dưới lên trên, từ phải
lại trên màn phím Shift-Tab liên tục
qua trái.
hình khi nhấn
Shift-Tab
1. Nếu chuộc ko focus vào
Kiểm tra thực
button nào thì Thực hiện chức
hiện chức năng
năng của button chính
TK_24 chính của màn Nhấn phím Enter
2. Nếu đang focus vào 1 button
hình khi nhấn
thì sẽ thực hiện chức năng của
Enter
button
Giao diện
Điểm sinh viên
Các label, textbox cùng font
chữ cỡ chữ, căn lề trái, có độ
dài, rộng và khoảng cách bằng
Kiểm tra tổng Kiểm tra về bố cục, font chữ, nhau, không xô lệch.
TK_25 thể giao diện chính tả, màu chữ - Không có lỗi về chính tả, cấu
màn hình trúc câu, ngữ pháp trên màn
hình
- Form được bố trí hợp lý và
dễ sử dụng
1. Hiển thị title của chức năng:
Điểm sinh viên
2. Hiển thị đầy đủ các trường :
+ Tên Sinh viên: Textview
1. Kiểm tra title của màn hình + Học kì: Textview
2. Kiểm tra focus của chuột + Table: TT, Mã MH, Tên
Kiểm tra bố cục
TK_26 3. Kiểm tra hiển thị thông tin MH, Số tc, Điểm TB
giao diện
các trường và button trên màn ++dòng cuối của table là :
hình Tổng số tc, điểm tb Tổng
3. Hyperlink
+ Mã MH
4.Button
+ Quay lại
Kiểm tra giao 1. Nhấn phím Ctrl - Màn hình thu nhỏ, phóng to
TK_27
diện khi thu 2. Nhấn phim Ctrl + tương ứng và không bị vỡ giao

## Trang 229

Chương 6: Rà soát và Kiểm thử hệ thống
nhỏ, phóng to diện
Kiểm tra thứ tự
di chuyển trỏ Con trỏ di chuyển lần lượt theo
TK_28 trên màn hình Forcus vào màn hình. Nhấn thứ tự: Từ phải qua trái, từ trên
khi nhấn phím Tab liên tục xuống dưới.
Tab
Kiểm tra thứ tự
con trỏ di
Con trỏ di chuyển lần lượt theo
chuyển ngược Forcus vào màn hình. Nhấn
TK_29 thứ tự: từ dưới lên trên, từ phải
lại trên màn phím Shift-Tab liên tục
qua trái.
hình khi nhấn
Shift-Tab
1. Nếu chuộc ko focus vào
Kiểm tra thực
button nào thì Thực hiện chức
hiện chức năng
năng của button chính
TK_30 chính của màn Nhấn phím Enter
2. Nếu đang focus vào 1 button
hình khi nhấn
thì sẽ thực hiện chức năng của
Enter
button
Giao diện
Điểm môn học
của sinh viên
Các label, textbox cùng font
chữ cỡ chữ, căn lề trái, có độ
dài, rộng và khoảng cách bằng
Kiểm tra tổng Kiểm tra về bố cục, font chữ, nhau, không xô lệch.
TK_31 thể giao diện chính tả, màu chữ - Không có lỗi về chính tả, cấu
màn hình trúc câu, ngữ pháp trên màn
hình
- Form được bố trí hợp lý và
dễ sử dụng

## Trang 230

Chương 6: Rà soát và Kiểm thử hệ thống
1. Hiển thị title của chức năng:
Điểm môn học của sinh viên
2. Hiển thị đầy đủ các trường :
+ Học kì: Textview
1. Kiểm tra title của màn hình
+ Tên Sinh viên: Textview
2. Kiểm tra focus của chuột
Kiểm tra bố cục + Môn học: Textview
TK_32 3. Kiểm tra hiển thị thông tin
giao diện + Table: TT, Đầu điểm ,Trọng
các trường và button trên màn
số, Kết quả, 3 dòng cuối là TB
hình
Môn, Điểm chữ, Điểm hệ 4
3. Button
+ Print
+ Xuất file Excel
Kiểm tra giao Màn hình thu nhỏ, phóng to
1. Nhấn phím Ctrl -
TK_33 diện khi thu tương ứng và không bị vỡ giao
2. Nhấn phim Ctrl +
nhỏ, phóng to diện
Kiểm tra thứ tự
di chuyển trỏ Con trỏ di chuyển lần lượt theo
TK_34 trên màn hình Forcus vào màn hình. Nhấn thứ tự: Từ phải qua trái, từ trên
khi nhấn phím Tab liên tục xuống dưới.
Tab
Kiểm tra thứ tự
con trỏ di
Con trỏ di chuyển lần lượt theo
chuyển ngược Forcus vào màn hình. Nhấn
TK_35 thứ tự: từ dưới lên trên, từ phải
lại trên màn phím Shift-Tab liên tục
qua trái.
hình khi nhấn
Shift-Tab
1. Nếu chuộc ko focus vào
Kiểm tra thực
button nào thì Thực hiện chức
hiện chức năng
năng của button chính
TK_36 chính của màn Nhấn phím Enter
2. Nếu đang focus vào 1 button
hình khi nhấn
thì sẽ thực hiện chức năng của
Enter
button
Validate các trường thông tin
Chú ý: Khi validate thông tin một trường, tất cả các trường khác hợp lệ
Trường Chọn thống kê, Dropdown list
TK_37 Kiểm tra giá trị 1. Trên màn hình Xem thống Giá trị mặc định của Chọn
mặc định kê thống kê: TK loại học lực
2. Kiểm tra giá trị mặc định

## Trang 231

Chương 6: Rà soát và Kiểm thử hệ thống
của trường: Chọn thống kê
Kiểm tra danh 1. Focus chuột vào dropdown
Hệ thống hiển thị danh sách
TK_38 sách các loại list Chọn thống kê
các loại Thống kê
thống kê
Trường Chọn Học kì, Dropdownlist
Kiểm tra giá trị 1. Trên màn hình Xem thống Giá trị mặc định của Chọn
mặc định kê thống kê: TK loại học lực
TK_39
2. Kiểm tra giá trị mặc định
của trường: Chọn thống kê
Kiểm tra danh 1. Focus chuột vào dropdown
Hệ thống hiển thị danh sách
TK_40 sách các loại list Chọn thống kê
các loại Thống kê
thống kê
Kiểm tra button, link
Kiểm tra button Kiểm tra cho phép click Luôn cho phép click button
TK_41
Tìm kiếm button Tìm kiếm tìm kiếm
Check Kiểm tra cho phép click Hệ thống cho phép click hyper
hyperlink Loại hyperlink Loại học lực Loại học lực trên dòng, hệ
TK_42
Học lực thống hiện danh sách các lsinh
viên theo học lực đã chọn
Check Kiểm tra cho phép click Hệ thống cho phép click hyper
hyperlink Mã hyperlink Mã sinh viên Mã sinh viên trên dòng, hệ
TK_43
sinh viên thống hiện danh sách điểm
sinh viên
Check Kiểm tra cho phép click Hệ thống cho phép click hyper
TK_44 hyperlink Mã hyperlink Mã môn học Mã môn học, hệ thống hiện
môn học Điểm môn học của sinh viên
Chức năng (Phần này viết các trường hợp kiểm thử cho các chức năng trong
module Thống kê)
Chứng năng: Thống kê theo loại học lực
Chứng năng: Thống kê loại học lực
1. Tại màn hình thống kê loại Hệ thống hiển thị danh sách
Nhập chính xác
học lực, nhập chính xác tên Thống kê loại học lực theo học
học kì
học kì vào trường: Học kì kì đã chọn, mỗi loại học lực
TK_45 - Đã có điểm
2. Click nút Tìm kiếm được xếp trên một dòng, xếp
trung bình của
theo thứ tự cao nhất đến thấp
học kì
nhất của loại học lực trong

## Trang 232

Chương 6: Rà soát và Kiểm thử hệ thống
bảng đánh giá, Ưu tú, Xuất
sắc, Giỏi, Khá, Trung bình,
Yếu kém: TT, Loại học lực,
tống số sinh viên đạt loại đó,
điểm trung bình sinh viên đạt
Nhập chính xác 1. Tại màn hình thống kê loại
học kì học lực, nhập chính xác tên Hệ thống hiển thị danh sách
TK_46
- Học kì đang học kì vào trường: Học kì trống
học 2. Click nút Tìm kiếm
1. Tại màn hình thống kê loại
Nhập không học lực, nhập không chính
Hệ thống hiển thị danh sách
TK_47 chính xác tên xác tên học kì vào trường:
trống
học kì Học kì
2. Click nút Tìm kiếm
1. Tại màn hình thống kê loại
học lực, nhập chính xác tên
Hệ thống chuyển hướng hiển
Click bất kì một học kì đã có dữ liệu học lực
TK_48 thị giao diện: Thống kê sinh
loại học lực vào trường: Học kì
viên
2. Click bất kì hyperlink học
lực mong muốn
Chứng năng: Thống kê sinh viên
1. Tại màn hình thống kê loại Sau bước 2: Hệ thống hiển thị
học lực, nhập chính xác tên danh sách các sinh viên đạt
Thống kê sinh học kì đã có dữ liệu học lực loại học lực đã chọn, xếp theo
viên vào trường: Học kì thứ tự các ngành học, đến thứ
TK_49 - Có sinh viên 2. Click bất kì hyperlink học tự abc của sinh viên: Thứ tự,
theo học lực đã lực mong muốn có số lượng mã sinh viên, họ và tên, ngành
chọn sinh viên > 0 học, khóa học, tổng số tín chỉ
của học kì, điểm trung bình
của học kì
1. Tại màn hình thống kê loại Sau bước 2: Hệ thống hiển thị
Thống kê sinh học lực, nhập chính xác tên danh sách trống các sinh viên
viên học kì đã có dữ liệu học lực đạt loại học lực đã chọn dưới
TK_50 - Không có sinh vào trường: Học kì danh sách lưới: Thứ tự, mã
viên theo học 2. Click bất kì hyperlink học sinh viên, họ và tên, ngành
lực đã chọn lực mong muốn có số lượng học, khóa học, tổng số tín chỉ
sinh viên = 0 của học kì, điểm trung bình

## Trang 233

Chương 6: Rà soát và Kiểm thử hệ thống
của học kì
Tại màn hình thống kê sinh
Click bất kì một Hệ thống chuyển hướng đến
TK_51 viên, click bất kì một tên sinh
tên sinh viên giao diên điểm sinh viên
viên
Chứng năng: Xem điểm sinh viên
Sau bước 3: Hệ thống hiển thị
1. Tại màn hình thống kê loại
lên danh sách các môn và kết
học lực, nhập chính xác tên
quả của sinh viên đã học trong
học kì đã có dữ liệu học lực
học kì đó, xếp theo thứ tự abc
vào trường: Học kì
của tên môn học: Thứ tự, Tên
Thống kê điểm 2. Click bất kì hyperlink học
TK_52 môn học, Số tín chỉ, điểm
sinh viên lực mong muốn có số lượng
trung bình môn đó của sinh
sinh viên > 0
viên.
3. Tại màn hình Thống kê
Dòng cuối cùng là Tổng số tín
sinh viên, click bất kì
chỉ, điểm trung bình của cả
hyperlink Tên sinh viên trên
học kì
dòng.
Click bất kì một Tại màn hình Điểm sinh viên, Hệ thống chuyển hướng đến
TK_53
Mã môn học Click bất kì một mã môn học giao diêện điểm sinh viên
Chứng năng: Xem điểm môn học của sinh
viên
Sau bước 4: Hệ thống hiện lên
1. Tại màn hình thống kê loại chi tiết điểm môn học của sinh
học lực, nhập chính xác tên viên:
học kì đã có dữ liệu học lực - Mã môn
vào trường: Học kì - Tên môn học
2. Click bất kì hyperlink học - Tổng tín chỉ
Thống kê điểm
TK_54 lực mong muốn có số lượng - Các đầu điểm thành phần
sinh viên
sinh viên > 0 dạng bảng:
3. Tại màn hình Thống kê +TT: Thứ tự
sinh viên, click bất kì +Đầu điểm: Tên đầu điểm
hyperlink Tên sinh viên trên thành phần
dòng. + Trọng số: Tỉ lệ % của đầu
4. Tại màn hình điểm sinh điểm thành phần

## Trang 234

Chương 6: Rà soát và Kiểm thử hệ thống
viên, click bất kì một tên môn
học
+ Kết quả: Điểm của sinh viên
Yêu cầu xây dựng test data cho chức năng thông kê:
Do chức năng thống kê cần có dữ liệu đầy đủ trong các bảng thì mới thống kê được, do vậy việc
xây dựng test data cho chức năng thống kê là quan trọng và cần thiết để phủ hết các tình huống
xảy ra. Ví dụ về yêu cầu xây dựng test data cho chức năng thống kê:
STT Mục Yêu cầu dữ liệu
Loại sinh viên Đủ các loại:
- Ưu tú,
1 - Xuất sắc,
- Giỏi,
- Khá,
- Trung bình,
- Yếu kém
2 Số lượng học kỳ >=2 học kỳ có điểm
3 Số lượng sinh viên thuộc mỗi loại của = 0
mỗi học kỳ là 0
4 Số lượng sinh viên thuộc mỗi loại của Trong khoảng 1-10
mỗi học kỳ là ít
5 Số lượng sinh viên thuộc mỗi loại của >100
mỗi học kỳ là trung bình
6 Số lượng sinh viên thuộc mỗi loại của >1000
mỗi học kỳ là nhiều
6.3 CÂU HỎI ÔN TẬP
1. Thực hiện các hoạt động rà soát cho module
2. Thực hiện test chức năng cho module
