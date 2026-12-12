# CHƯƠNG 4: THIẾT KẾ

> Trích từ: `D:\WORK\PTTK\TÀI LIỆU MÔN HỌC\BG HP TTTN 2 CNPM 2020 final.pdf` (trang 93-115) | Chuyển đổi: 2026-09-13 | Ảnh trong `images/`
> File mục lục: [00_INDEX.md](00_INDEX.md)

## Mục lục chương

- 4.1 THIẾT KẾ LỚP THỰC THỂ (trang 93)
  - 4.1.1 Quy trình thực hiện (trang 93)
  - 4.1.2 Áp dụng (trang 93)
- 4.2 THIẾT KẾ CSDL (trang 95)
  - 4.2.1 Quy trình thực hiện (trang 95)
  - 4.2.2 Áp dụng (trang 96)
- 4.3 THIẾT KẾ CHI TIẾT CHO MODUL (trang 97)
  - 4.3.1 Thiết kế tĩnh (trang 97)
  - 4.3.2 Thiết kế hoạt động (trang 104)
  - 4.3.3 Thiết kế triển khai (trang 114)
- 4.4 CÂU HỎI ÔN TẬP (trang 115)

## Trang 93

Chương 4. Thiết kế
CHƯƠNG 4: THIẾT KẾ
4.1 THIẾT KẾ LỚP THỰC THỂ
4.1.1 Quy trình thực hiện
Đầu vào là biểu đồ lớp thực thể pha phân tích, tiến hành các bước như sau:
• Bước 1: Bổ sung thuộc tính id cho các lớp không kế thừa từ lớp khác
• Bước 2: Bổ sung kiểu dữ liệu cho các thuộc tính. Kiểu dữ liệu phải tương ứng với kiểu dữ
liệu của ngôn ngữ lập trình đã chọn.
• Bước 3: Chuyển đổi các quan hệ association sang các dạng aggregation/composition, nếu
có: Nếu hai lớp A và B liên kết (asociation) tạo ra lớp C thì có thể chuyển thành:
◦ A chứa C, C chứa B;
◦ hoặc B chứa C, C chứa A;
◦ hoặc C chứa A và B.
• Bước 4: Bổ sung thuộc tính đối tượng của các lớp thực thể, nếu có
◦ Giữa hai lớp có quan hệ aggregation/composition thì lớp chứa lớp còn lại nên khai báo
tường minh thuộc tính có kiểu là lớp còn lại
◦ Số lượng (số ít/số nhiều) của thuộc tính phụ thuộc vào quan hệ số lượng giữa hai thực
thể.
• Vẽ biểu đồ thực thể pha thiết kế
Lưu ý khi vẽ biểu đồ lớp thực thể pha thiết kế:
• Tên lớp, tên thuộc tính nên đặt tên theo chuẩn code convention: Tên lớp nên bắt đầu bằng
chữ hoa, tên thuộc tính nên bắt đầu bằng chữ thường. Có thể đặt tên gợi nhớ theo Tiếng
Anh hoặc Tiếng Việt. Nếu Tiếng Việt thì không được có dấu, không được có dấu cách.
Trong tên lớp/thuộc tính không được có các kí tự đặc biệt.
• Thuộc tính cần khai báo tường minh kiểu dữ liệu.
4.1.2 Áp dụng
Bước 1
Các lớp được bổ sung thuộc tính id: trừ các lớp TK, Sinhvien, Thanhvien, Giaovu,
Giangvien, NVQuanli, NVKhaothi.
Bước 2
Thuộc tính của các lớp được bổ sung thuộc tính theo kiểu của ngôn ngữ lập trình Java.
Bước 3
92

## Trang 94

Chương 4. Thiết kế
• Quan hệ Sinhvien - Khoa -> SinhvienKhoa chuyển thành SinhvienKhoa chứa Sinhvien và
Khoa.
• Quan hệ Monhoc - Daudiem -> MonhocDaudiem chuyển thành MonhocDaudiem chứa
Monhoc và Daudiem.
• Quan hệ Namhoc - Hocki -> Kihoc chuyển thành Kihoc chứa Namhoc và Hocki
• Quan hệ Monhoc - Kihoc -> MonhocKihoc chuyển thành MonhocKihoc chứa Monhoc và
Kihoc.
• Quan hệ SinhvienKhoa - Lophocphan -> Dangkihoc chuyển thành Dangkihoc chứa
SinhvienKhoa và Lophocphan.
• Quan hệ Dangkihoc - MonhocDaudiem -> Ketqua chuyển thành Dangkihoc chứa Ketqua,
Ketqua chứa MonhocDaudiem.
Hình 4.1: Biểu đồ thiết kế lớp thực thể
Bước 4
93

![Trang 94 - img_p094_01.jpg|1040x646](images/img_p094_01.jpg)

## Trang 95

Chương 4. Thiết kế
Bổ sung các thuộc tính thành phần của quan hệ hợp thành/gắn chặt, ta thu được biểu đồ lớp thực
thể pha thiết kế như trong Hình 4.1.
4.2 THIẾT KẾ CSDL
4.2.1 Quy trình thực hiện
Đầu vào là biểu đồ lớp thực thể pha thiết kế, tiến hành các bước như sau:
• Bước 1: Với mỗi lớp thực thể, đề xuất một bảng dữ liệu tương ứng. Nên đặt tên bảng theo
cách gợi nhớ tương ứng. Ví dụ, nếu lớp thực thể là Student, thì có thể đặt tên bảng tương
ứng là tblStudent.
• Bước 2: Với mỗi lớp thực thể, bỏ qua các thuộc tính kiểu đối tượng, lấy các thuộc tính
kiểu cơ bản đưa sang làm thuộc tính của bảng tương ứng, và chuyển kiểu dữ liệu theo hệ
quản trị cơ sở dữ liệu tương ứng.
• Bước 3: Xét quan hệ số lượng giữa các lớp thực thể, quan hệ số lượng giữa hai lớp thực
thể cũng là quan hệ số lượng giữa hai bảng tương ứng với hai lớp đấy. Khi đó:
◦ Nếu hai bảng có quan hệ là 1-1 thì nên gộp lại, tuy nhiên, trong một số trường hợp đặc
biệt thì có thể giữ nguyên.
◦ Nếu hai bảng có quan hệ 1-n thì giữ nguyên.
◦ Nếu hai bảng có quan hệ n-n thì nên bổ sung ít nhất một bảng trung gian để tách thành
một số quan hệ 1-n. Thực tế, nếu đến thời điểm này vẫn còn quan hệ n-n giữa các
bảng thì chứng tỏ trong biểu đồ lớp thực thể, vẫn còn quan hệ n-n, cho nên tốt nhất là
nên quay lại sửa từ biểu đồ lớp thực thể pha phân tích.
• Bước 4: Bổ sung khóa cho các bảng:
◦ Khóa chính (Primary key - PK): Bảng nào có thuộc tính id thì thiết lập thuộc tính đó
làm khóa chính cho bảng.
◦ Khóa ngoại (Foreinger key - FK): Nếu hai bảng tblA và tblB có quan hệ 1-n (1 tblA
có n tblB), thì trong bảng tblB phải có khóa ngoài tham chiếu đến khóa chính của
bảng tblA. Khó ngoại có thể đặt tên là aId hoặc idA.
• Bước 5: Loại bỏ các thuộc tính gây dư thừa dữ liệu. Có hai loại thuộc tính gây dư thừa dữ
liệu:
◦ Thuộc tính bị trùng lặp: thường là thuộc tính của cùng một đối tượng, không phải
thuộc tính khóa, nhưng xuất hiện ở hai bảng khác nhau.
◦ Thuộc tính dẫn xuất: là thuộc tính có thể tính toán cơ học từ các thuộc tính khác trong
CSDL. Ví dụ một số thuộc tính xuất thân từ các lớp thực thể thống kê thì thường là
thuộc tính dẫn xuất. Sau khi loại bỏ các thuộc tính dư thừa, nếu xuất hiện bảng nào
không còn thuộc tính nào nữa ngoài 1 khóa ngoại thì có thể loại bỏ luôn bảng đấy.
94

## Trang 96

Chương 4. Thiết kế
4.2.2 Áp dụng
Bước 1
Mỗi lớp thực thể đề xuất bảng tương ứng:
• Lớp Truong -> bảng tblTruong
• Lớp Khoa -> bảng tblKhoa
• Lớp Toanha -> bảng tblToanha
• ....
Bước 2
Đưa thuộc tính không phải đối tượng của lớp thực thể thành thuộc tính của bảng tương ứng:
• tblTruong có các thuộc tính: id, tên, mô tả
• tblKhoa: id, tên, mô tả
• tblToanha: id, tên, mô tả
• ....
Hình 4.2: Biểu đồ thiết kế CSDL
95

![Trang 96 - img_p096_01.jpg|1270x752](images/img_p096_01.jpg)

## Trang 97

Chương 4. Thiết kế
Bước 3
Chuyến quan hệ số lượng giữa các lớp thực thể thành quan hệ số lượng giữa các bảng:
• 1 tblTruong - n tblKhoa
• 1 tblTruong - n tblToanha
• 1 tblToanha - n tblPhonghoc
• ....
Bước 4
Bổ sung các thuộc tính khóa. Khóa chính được thiết lập với thuộc tính id của các bảng tương
ứng: trừ các bảng tblTK, tblSinhvien, tblThanhvien, tblGiangvien, tblNVQuanli, tblNVKhaothi,
tblGiaovu.
Khóa ngoại được thiết lập cho các bảng:
• 1 tblTruong - n tblKhoa -> bảng tblKhoa có khóa ngoại tblTruongid
• 1 tblTruong - n tblToanha -> bảng tblToanha có khóa ngoại tblTruongid
• 1 tblToanha - n tblPhonghoc -> bảng tblPhonghoc có khóa ngoại tblToanhaid
• ....
Bước 5
Các thuộc tính dẫn xuất:
• điểm TBM, điểm TB chữ trong bảng tblDangkihoc
• Các thuộc tính của các lớp thống kê -> loại bỏ hết các bảng thống kê.
Kết quả thu được CSDL toàn hệ thống được trình bày trong Hình 4.2.
4.3 THIẾT KẾ CHI TIẾT CHO MODUL
4.3.1 Thiết kế tĩnh
Đầu vào là biểu đồ lớp pha phân tích, tiến hành các bước như sau:
• Bước 1: Thiết kế giao diện cho các giao diện xuất hiện trong biểu đồ.
• Bước 2: Đề xuất các lớp giao diện tương ứng với ngôn ngữ lập trình và nền tảng hệ thống.
Ví dụ hệ thống chạy trên ứng dụng máy bàn, hệ thống chạy trên nền web, hệ thống chạy
trên nền tảng thiết bị di động.
◦ Đề xuất tên lớp tương ứng. Có thể tách, gộp các lớp giao diện so với pha phân tích
◦ Thiết kế các thuộc tính đã liệt kê trong pha phân tích.
◦ Bổ sung các thuộc tính ẩn để chứa thông tin cần thiết để xử lí và trao đổi qua lại giữa
các lớp giao diện.
• Bước 3: Đề xuất các lớp truy xuất dữ liệu (DAO), nếu có.
◦ Nên thiết kế dạng Interface hoặc kế thừa từ lớp trừu tượng để có thể dùng chung kết
nối vào CSDL cho toàn hệ thống để tiết kiệm tài nguyên.
96

## Trang 98

Chương 4. Thiết kế
◦ Thường, nếu lớp thực thể trong pha phân tích cần phương thức, hành động nào thì nên
đề xuất lớp DAO cho lớp thực thể tương ứng, và gán phương thức đang xem xét cho
lớp vùa đề xuất.
◦ Với mỗi phương thức của lớp DAO, cần lưu ý thiết kế tên gợi nhớ, các tham số đầu
vào, các tham số đầu ra.
• Bước 4: Bổ sung các lướp thực thể liên quan đến modul. Giữ nguyên quan hệ giữa các
thực thể như các quan hệ giữa chúng trong biểu đồ lớp thực thể.
a. Thiết kế tĩnh modul đăng kí học
Các giao diện cho chức năng này được thiết kế như trong Hình 4.3. Biểu đồ lớp thiết kế tương
ứng trong Hình 4.4:
• Tầng giao diện có các trang jsp: gdChinhSV, gdChonnganh, gdDangki, gdChonMH,
gdChonLHP, và doLuuDK.
• Tầng thao tác với dữ liệu có các lớp DAO, KihocDAO, SinhvienKhoaDAO,
MonhocKihocDAO, LophocphanDAO, DangkihocDAO.
97

## Trang 99

Chương 4. Thiết kế
Hình 4.3: Thiết kế giao diện cho modul đăng kí học
• Tầng thực thể gồm tất cả các thực thể liên quan.
98

![Trang 99 - img_p099_01.jpg|717x960](images/img_p099_01.jpg)

## Trang 100

Chương 4. Thiết kế
Hình 4.4: Biểu đố lớp thiết kế modul đăng kí học
b. Thiết kế tĩnh modul nhập điểm
Các giao diện cho chức năng nhập điểm được thiết kế như trong Hình 4.5. Biểu đồ lớp của modul
được thiết kế như trong Hình 4.6:
• Các lớp giao diện là các trang jsp: gdChinhGV, gdMonhoc, gdLophocphan, gdDiem,
doLuudiem.
• Các lớp tầng truy cập dữ liệu DAO: DAO, KihocDAO, MonhocKihocDAO,
LophocphanDAO, DangkihocDAO.
99

![Trang 100 - img_p100_01.jpg|1070x777](images/img_p100_01.jpg)

## Trang 101

Chương 4. Thiết kế
• Các lớp thực thể liên quan
Hình 4.5: Thiết kế giao diện modul nhập điểm
100

![Trang 101 - img_p101_01.jpg|745x723](images/img_p101_01.jpg)

## Trang 102

Chương 4. Thiết kế
Hình 4.6: Biểu đồ lớp thiết kế modul nhập điểm
c. Thiết kế tĩnh modul xem thống kê loại học lực
Giao diện cho modul được thiết kế như trong Hình 4.7. Thiết kế biểu đồ lớp cho modul được
trình bày trong Hình 4.8:
• Tầng giao diện gồm các trang jsp: gdChinhQL, gdChonTK, gdTKHocluc,
gdTKHLSinhvien, gdTKDiemSV, gdDiemMHSV.
• Tầng xử lí truy cập dữ liệu: DAO, KihocDAO, TKHoclucDAO, TKSinhvienDAO,
DangkihocDAO.
101

![Trang 102 - img_p102_01.jpg|947x819](images/img_p102_01.jpg)

## Trang 103

Chương 4. Thiết kế
• Các lớp thực thể liên quan.
Hình 4.7: Thiết kế giao diện cho modul xem thống kê loại học lực
102

![Trang 103 - img_p103_01.jpg|741x651](images/img_p103_01.jpg)

## Trang 104

Chương 4. Thiết kế
Hình 4.8: Biểu đồ lớp thiết kế modul thống kê loại học lực
4.3.2 Thiết kế hoạt động
Quy trình tiến hành các bước như sau:
• Bước 1: Vẽ biểu đồ hoạt động của modul: Mỗi hành động tương ứng một phương thức đã
thiết kế trong biểu đồ lớp.
• Bước 2: Viết kịch bản phiên bản 3 và vẽ biểu đồ tuần tự cho modul. Những lưu ý về yêu
cầu khác biệt của biểu đồ tuần tự pha thiết kế so với biểu đồ tuần tự pha phân tích:
◦ Tên các hành động của các lớp phải tương ứng với các phương thức đã thiết kế trong
biểu đồ lớp thiết kế
◦ Biểu diễn được phạm vi và khoảng thởi gian hoạt động của từng phương thức trong
biểu đồ.
Lưu ý là trong các kịch bản thiết kế cho tiết ở mục này, các bước đóng gói thuộc tính con của lớp
thực thể đã được lược bỏ đi cho gọn.
103

![Trang 104 - img_p104_01.jpg|959x679](images/img_p104_01.jpg)

## Trang 105

Chương 4. Thiết kế
a. Thiết kế động modul đăng kí học
Hình 4.9: Biểu đồ thiết kế hoạt động modul đăng kí học
Biểu đồ hoạt động của modul được trình bày trong Hình 4.9. Biểu đồ tuần tự được trình bày trong
Hình 4.10, với kịch bản cụ thể như sau:
1. Tại giao diện chính của sinh viên, sau khi đăng nhập, sinh viên click chọn chức năng đăng
kí học.
2. Trang gdChinhSV.jsp gọi trang gdChonnganh.jsp.
3. Trang gdChonnganh.jsp gọi lớp KhoaDAO yêu cầu tìm danh sách ngành học của sinh
viên.
4. Lớp KhoaDAO gọi hàm getNganhhoccuaSV()
5. Hàm getNganhhoccuaSV() gọi lớp Khoa để đóng gói thông tin
6. Lớp Khoa đóng gói thông tin thực thể
7. Lớp Khoa trả kết quả về cho hàm getNganhhoccuaSV()
8. Hàm getNganhhoccuaSV() trả kết quả cho trang gdChonnganh,jsp
9. Trang gdChonnganh.jsp hiển thị cho sinh viên
10.Sinh viên chọn 1 ngành học để đăng kí
11.Trang gdChonnganh.jsp gọi trang gdDangki.jsp
104

![Trang 105 - img_p105_01.jpg|1119x615](images/img_p105_01.jpg)

## Trang 106

Chương 4. Thiết kế
12.Trang gdDangki.jsp gọi lớp DangkihocDAO yêu cầu lấy thông tin đăng kí đã có của sinh
viên
13.Lớp DangkihocDAO gọi hàm getDangkicuaSV()
14.Hàm getDangkicuaSV() gọi lớp Dangkihoc để đóng gói thông tin
15.Lớp Dangkihoc đóng gói thông tin thực thể
16.Lớp Dangkihoc trả kết quả lại cho hàm getDangkicuaSV()
Hình 4.10: Biểu đồ tuần tự thiết kế modul đăng kí học
17.Hàm getDangkicuaSV() trả kết quả lại cho trang gdDangki.jsp
18.Trang gdDangki.jsp hiển thị cho sinh viên.
105

![Trang 106 - img_p106_01.jpg|1374x1115](images/img_p106_01.jpg)

## Trang 107

Chương 4. Thiết kế
19.Sinh viên click tiếp tục để đăng kí.
20.Trang gdDangki.jsp gọi trang gdChonMH.jsp
21.Trang gdChonMH.jsp gọi lớp MonhocKihocDAO yêu cầu lấy danh sách môn học mà
sinh viên được đăng kí
22.Lớp MonhocKihocDAO gọi hàm getMonhoccuaSV()
23.Hàm getMonhoccuaSV() thực hiện và gọi lớp MonhocKihoc để đóng gói
24.Lớp MonhocKihoc đóng gói thông tin thực thể
25.Lớp MonhocKihoc trả kết quả lại cho hàm getMonhoccuaSV()
26.Hàm getMonhoccuaSV() trả kết quả lại cho trang gdChonMH.jsp
27.Trang gdChonMH.jsp hiển thị cho sinh viên.
28.Sinh viên click chọn 1 môn học
29.Trang gdChonMH.jsp gọi trang gdChonLHP.jsp
30.Trang gdChonLHP.jsp gọi lớp LophocphanDAO yêu cầu tìm danh sách lớp học phần của
môn học đã chọn.
31.Lớp LophocphanDAO gọi hàm getLHPcuaMH()
32.Hàm getLHPcuaMH() thực hiện và gọi lớp Lophocphan
33.Lớp Lophocphan đóng gói thông tin thực thể
34.Lớp Lophocphan trả lại kết quả cho hàm getLHPcuaMH()
35.Hàm getLHPcuaMH() trả kết quả cho trang gdChonLHP.jsp
36.Trang gdChonLHP.jsp hiển thị cho sinh viên
37.Sinh viên chọn 1 lớp học phần để đăng kí
38.Trang gdChonLHP.jsp gọi lại trang gdDangki.jsp
39.Trang gdDangki.jsp hiển thị cho sinh viên. (có thể lặp lại các bước 18 đến 38 cho đến khi
đủ số tín chỉ tối thiểu)
40.Sinh viên click chọn lưu đăng kí
41.Trang gdDangki.jsp gọi trang doLuuDK.jsp
42.Trang doLuuDK.jsp gọi lớp DangkihocDAO yêu cầu lưu
43.Lớp DangkihocDAO gọi hàm luuDKcuaSV()
44.Lớp DangkihocDAO trả lại lớp doLuuDK.jsp
45.Lớp doLuuDK.jsp thông báo thành công
46.Sinh viên click OK của thông báo
47.Trang doLuuDK.jsp gọi lại trang gdChinhSV.jsp
48.Trang gdChinhSV.jsp hiển thị.
b. Thiết kế động modul nhập điểm
Biểu đồ hoạt động của modul nhập điểm được trình bày trong Hình 4.11. Tương ứng với biểu đồ
tuần tự được trình bày trong Hình 4.12, kịch bản các hoạt động diễn ra như sau:
1. Tại trang gdChinhGV.jsp, sau khi đăng nhập, giảng viên chọn chức năng nhập điểm
2. Trang gdChinhGV.jsp gọi trang gdMonhoc.jsp
3. Trang gdMonhoc.jsp gọi lớp KihocDAO yêu cầu lấy thông tin các học kì đang học.
106

## Trang 108

Chương 4. Thiết kế
4. Lớp KihocDAO gọi hàm getKihoc()
5. Hàm getKihoc() thục hiện và gọi lớp Kihoc đóng gói thông tin
6. Lớp Kihoc đóng gói thông tin thực thể
7. Lớp Kihoc trả kết quả cho hàm getKihoc()
8. Hàm getKihoc() trả kết quả cho trang gdMonhoc.jsp
9. Trang gdMonhoc.jsp hiển thị cho giảng viên
10.Giảng viên chọn 1 kì học
11.Trang gdMonhoc.jsp submit gọi chính nó xử lí
12.Trang gdMonhoc.jsp gọi lớp MonhocKihocDAO yêu cầu lấy danh sách môn học do giảng
viên dạy trong kì được chọn.
13.Lớp MonhocKihocDAO gọi hàm getMHcuaGV()
14.Hàm getMHcuaGV() thực hiện và gọi lớp MonhocKihoc để đóng gói thông tin
15.Lớp MonhocKihoc đóng gói thông tin thực thể
16.Lớp MonhocKihoc trả kết quả lại cho hàm getMHcuaGV()
17.Hàm getMHcuaGV() trả kết quả lại cho trang gdMonhoc.jsp
18.Trang gdMonhoc.jsp hiển thị cho giảng viên
107

## Trang 109

Chương 4. Thiết kế
Hình 4.11: Biểu đồ thiết kế hoạt động modul nhập điểm
19.Giảng viên click chọn 1 môn học
20.Trang gdMonhoc.jsp gọi trang gdLophocphan.jsp
21.Trang gdLophocphan.jsp gọi lớp LophocphanDAO yêu cầu lấy danh sách các lớp học
phần của môn học đã chọn, do giảng viên đó giảng dạy
22.Lớp LophocphanDAO gọi hàm getLHPcuaGV()
23.Hàm getLHPcuaGV() thực hiện và gọi lớp Lophocphan để đóng gói thông tin
24.Lớp Lophocphan đóng gói thông tin thực thể
25.Lớp Lophocphan trả kết quả lại cho hàm getLHPcuaGV()
26.Hàm getLHPcuaGV() trả kết quả lại cho trang gdLophocphan.jsp
108

![Trang 109 - img_p109_01.jpg|701x731](images/img_p109_01.jpg)

## Trang 110

Chương 4. Thiết kế
27.Trang gdLophocphan.jsp hiển thị cho giảng viên
Hình 4.12: Biểu đồ tuần tự thiết kế modul nhập điểm
28.Giảng viên click chọn 1 lớp học phần.
29.Trang gdLophocphan.jsp gọi trang gdDiem.jsp
30.Trang gdDiem.jsp gọi lớp DangkihocDAO yêu cầu lấy danh sách sinh viên đăng kí và kết
quả đã có của lớp học phần đã chọn
109

![Trang 110 - img_p110_01.jpg|1237x1077](images/img_p110_01.jpg)

## Trang 111

Chương 4. Thiết kế
31.Lớp DangkihocDAO gọi hàm getDiemcuaLHP()
32.Hàm getDiemcuaLHP() thực hiện và gọi lớp Dangkihoc để đóng gói thông tin
33.Lớp Dangkihoc đóng gói thông tin thực thể
34.Lớp Dangkihoc trả kết quả cho hàm getDiemcuaLHP()
35.Hàm getDiemcuaLHP() trả kết quả cho trang gdDiem.jsp
36.Trang gdDiem.jsp hiển thị cho giảng viên
37.Giảng viên nhập các đầu điểm cho sinh viên và click lưu
38.Trang gdDiem.jsp gọi doLuudiem.jsp
39.Trang doLuudiem.jsp gọi lớp Dangkihoc yêu cầu set lại accs thuộc tính điểm mới nhập.
40.Lớp Dangkihoc gọi các hàm set thuộc tính điểm tương ứng
41.Lớp Dangkihoc trả đối tượng về cho trang doLuudiem.jsp
42.Trang doLuudiem.jsp gọi lớp DangkihocDAO yêu cầu lưu điểm cho lớp học phần
43.Lớp DangkihocDAO gọi hàm luuDiemcuaLHP()
44.Lớp DangkihocDAO trả kết quả lại cho trang doLuudiem.jsp
45.Trang doLuudiem.jsp hiện thống báo lưu thành công
46.Giảng viên click vào OK của thông báo
47.Trang doLuudiem.jsp gọi trang gdChinhGV.jsp
48.Trang gdChinhGV.jsp hiển thị
c. Thiết kế động cho modul xem thống kê loại học lực
Biểu đồ hoạt động của modul xem thống kê loại học lực được trình bày trong Hình 4.13. Tương
ứng với biểu đồ tuần tự được trình bày trong Hình 4.14, kịch bản các hoạt động diễn ra như sau:
1. Tại trang gdChinhQL.jsp, sau khi đăng nhập, nhân viên quản lí chọn chức năng xem
thống kê
2. Trang gdChinhQL.jsp gọi trang gdChonTK.jsp
3. Trang gdChonTK.jsp hiển thị cho NV quản lí
4. NV quản lí click xem thống kê loại học lực
5. Trang gdChonTK.jsp gọi trang gdTKHocluc.jsp
6. Trang gdTKHocluc.jsp gọi lớp KihocDAO yêu cầu lấy danh sách các kì đã học
7. Lớp KihocDAO gọi hàm getKihoc()
8. Hàm getKihoc() thực hiện và gọi lớp Kihoc đóng gói thông tin
9. Lớp Kihoc đóng gói thông tin thực thể.
10.Lớp Kihoc trả kết quả về cho hàm getKihoc()
11.Hàm getKihoc() trả kết quả về cho trang gdTKHocluc.jsp
12.Trang gdTKHocluc.jsp hiển thị cho NV quản lí
13.NV quản lí click chọn 1 kì học để xem thống kê
14.Trang gdTKHocluc.jsp submit vào chính nó để xử lí
15.Trang gdTKHocluc.jsp gọi lớp TKLoaihoclucDAO yêu cầu lấy thông tin thống kê
16.Lớp TKLoaihoclucDAO gọi hàm getTKHocluc()
17.Hàm getTKHocluc() thực hiện và gọi lớp TKLoaihocluc đóng gói thông tin
110

## Trang 112

Chương 4. Thiết kế
18.Lớp TKLoaihocluc đóng gói thông tin thực thể
19.Lớp TKLoaihocluc trả kết quả cho hàm getTKHocluc()
20.Hàm getTKHocluc() trả kết quả cho trang gdTKHocluc.jsp
21.Trang gdTKHocluc.jsp hiển thị cho NV quản lí
22.NV quản lí click chọn 1 loại học lực
23.Trang gdTKHocluc.jsp gọi trang gdTKHLSinhvien.jsp
24.Trang gdTKHLSinhvien.jsp gọi lớp TKSinhvienDAO yêu cầu lấy thông tin thống kê
Hình 4.13: Biểu đồ thiết kế hoạt động modul xem thống kê loại học lực
25.Lớp TKSinhvienDAO gọi hàm getTKSVcuaHL()
26.Hàm getTKSVcuaHL() thwucj hiện và gọi lớp TKSinhvien đóng gói thông tin
27.Lớp TKSinhvien đóng gói thông tin thực thể
28.Lớp TKSinhvien trả kết quả lại cho hàm getTKSVcuaHL()
29.Hàm getTKSVcuaHL() trả kết quả lại cho trang gdTKHLSinhvien.jsp
30.Trang gdTKHLSinhvien.jsp hiển thị cho NV quản lí
31.NV quản lí click 1 sinh viên
111

![Trang 112 - img_p112_01.jpg|732x604](images/img_p112_01.jpg)

## Trang 113

Chương 4. Thiết kế
32.Trang gdTKHLSinhvien.jsp gọi trang gdTKDiemSV.jsp
33.Trang gdTKDiemSV.jsp gọi lớp DangkihocDAO yêu cầu lấy thông tin điểm các môn học
của sinh viên
34.Lớp DangkihocDAO gọi hàm getDiemcuaSV()
35.Hàm getDiemcuaSV thực hiện và gọi lớp Dangkihoc đóng gói thông tin
36.Lớp Dangkihoc đóng gói thông tin thực thể
37.Lớp Dangkihoc trả kết quả cho hàm getDiemcuaSV()
38.Hàm getDiemcuaSV() trả kết quả lại cho trang gdTKDiemSV.jsp
39.Trang gdTKDiemSV.jsp hiển thị cho NV quản lí
40.NV quản lí click vào một môn học
Hình 4.14: Biểu đồ tuần tự thiết kế modul xem thống kê loại học lực
112

![Trang 113 - img_p113_01.jpg|1314x1020](images/img_p113_01.jpg)

## Trang 114

Chương 4. Thiết kế
41.Trang gdTKDiemSV.jsp gọi trang gdDiemMHSV.jsp
42.Trang gdDiemMHSV.jsp gọi lớp DangkihocDAO yêu cầu lấy thông tin điểm chi tiết của
môn học
43.Lớp DangkihocDAO gọi hàm getDiemMHcuaSV()
44.Hàm getDiemMHcuaSV() thực hiện và gọi lớp Dangkihoc đóng gói thông tin
45.Lớp Dangkihoc đóng gói thông tin thực thể
46.Lớp Dangkihoc trả lại cho hàm getDiemMHcuaSV()
47.Hàm getDiemMHcuaSV() trả kết quả cho trang gdDiemMHSV.jsp
48.Trang gdDiemMHSV.jsp hiển thị cho NV quản lí
4.3.3 Thiết kế triển khai
Quy trình tiến hành các bước như sau:
• Bước 1: Vẽ biểu đồ triển khai của hệ thống: Các máy sẽ cài đặt hệ thống. Mỗi máy đặt
các modul hay package nào. Các modul/package tương tác với nhau thế nào.
Áp dụng cho hệ thống, các package được thiết kế theo cấu trúc trong Hình 4.15:
• Các lớp thực thể đặt chung trong gói model
• Các lớp DAO đặt chung trong gói dao.
• Các trang jsp để trong gói view. Gói view được chia nhỏ thành các gói nhỏ hơn tương ứng
với các giao diện cho các người dùng khác nhau:
◦ Các trang thao tác cho đăng nhập, quản lí mật khẩu đặt trong gói thanhvien.
◦ Các trang cho chức năng liên quan đến giảng viên đặt trong gói giangvien
◦ Các trang cho chức năng liên quan đến nhân viên quản lí đặt trong gói quanli
◦ Các trang cho chức năng liên quan đến sinh viên đặt trong gói sinhvien
113

## Trang 115

Chương 4. Thiết kế
Hình 4.15: Biểu đồ thiết kế gói của hệ thống
4.4 CÂU HỎI ÔN TẬP
1. Thiết kế thực thể cho toàn hệ thống
2. Thiết kế CSDL cho toàn hệ thống
3. Thiết kế giao diện liên quan cho modul
4. Thiết kế biểu đồ lớp cho modul
5. Thiết kế biểu đồ hoạt động cho modul
6. Thiết kế biểu đồ tuần tự cho modul
7. Thiết kế biểu đồ gói cho toàn hệ thống
114

![Trang 115 - img_p115_01.jpg|514x269](images/img_p115_01.jpg)
