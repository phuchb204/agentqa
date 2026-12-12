# CHƯƠNG 1: QUY TRÌNH VÀ VÒNG ĐỜI PHÁT TRIỂN PHẦN MỀM

> Trích từ: `D:\WORK\PTTK\TÀI LIỆU MÔN HỌC\BG HP TTTN 2 CNPM 2020 final.pdf` (trang 5-35) | Chuyển đổi: 2026-09-13 | Ảnh trong `images/`
> File mục lục: [00_INDEX.md](00_INDEX.md)

## Mục lục chương

- 1.1 PHẦN MỀM VÀ PHÁT TRIỂN PHẦN MỀM (trang 5)
  - 1.1.1. Phần mềm (trang 5)
  - 1.1.2. Phát triển phần mềm (trang 5)
- 1.2 VÒNG ĐỜI PHÁT TRIỂN PHẦN MỀM (trang 7)
  - 1.2.1 Quy trình phát triển phần mềm hướng đối tượng (trang 7)
  - 1.2.2 Một số mô hình vòng đời phát triển phần mềm (trang 11)
- 1.3 UML - CÔNG CỤ HỖ TRỢ PHÂN TÍCH THIẾT KẾ HƯỚNG ĐỐI TƯỢNG (trang 19)
  - 1.3.1 Lịch sử ra đời của UML (trang 19)
  - 1.3.2 UML – Ngôn ngữ mô hình hoá hướng đối tượng (trang 20)
  - 1.3.3 Các khái niệm cơ bản trong UML (trang 20)
  - 1.3.4 Các biểu đồ UML (trang 22)
- 1.4 CÂU HỎI ÔN TẬP (trang 35)

## Trang 5

Chương 1: Quy trình và vòng đời phát triển phần mềm
CHƯƠNG 1: QUY TRÌNH VÀ VÒNG ĐỜI PHÁT TRIỂN PHẦN MỀM
1.1 PHẦN MỀM VÀ PHÁT TRIỂN PHẦN MỀM
1.1.1. Phần mềm
Đặc trưng của phần mềm
• Phần mềm không mòn
• Phần mềm được phát triển mà không được sản xuất theo nghĩa thông thường
• Mặc dù công nghiệp phần mềm đang hướng đến phát triển dựa trên thành phần nhưng
phần lớn phần mềm phát triển dựa theo yêu cầu của khách hàng.
• Cho đến nay những đặc trưng của phần mềm vẫn còn là vấn đề tranh cãi. Chính điều này
thể hiện sự chưa trưởng thành của ngành học CÔNG NGHỆ PHẦN MỀM.
Các kiểu phần mềm
• Phần mềm hệ thống: Tập hợn các Chương trình được viết để phục vụ các chương trình
khác, tương tác với phần cứng (ví dụ, biên dịch, trình soạn thảo, HĐH…)
• Phần mềm thời gian thực: Phần mềm điều phối/phân tích kiểm soát, đáp ứng thời gian
• Phần mềm nghiệp vụ: Các phần mềm tính lương, kế toán, quản lý kho…
• Phần mềm khoa học và công nghệ: Các ứng dụng trong thiên văn, sinh học phân tử,
điều khiển tàu con thoi,…
• Phần mềm nhúng: Nằm trong bộ nhớ chỉ đọc điều khiển các sản phẩm và hệ thống
• Phần mềm máy tính cá nhân: Xử lý văn bản, đồ họa máy tính…
• Phần mềm trên Web
• Phần mềm trí tuệ nhân tạo: Dựa trên những kỹ thuật của Trí tuệ nhân tạo như hệ
chuyên gia.
Nhận xét: Hiện nay web được xem là môi trường phổ biến để xây dựng giao diện với người sử
dụng cho nhiều hệ thống phần mềm trên mạng.
1.1.2. Phát triển phần mềm
Khía cạnh lịch sử
• Năm 1967 nhóm NATO đưa ra thuật ngữ Công nghệ phần mềm (Software Engineering).
• Năm 1968 Hội nghị Software Engineering ở Garmisch, Đức đưa ra mục đích là giải quyết
“Cuộc khủng hoảng phần mềm”:
• Phần mềm hoàn thành không đúng thời hạn
• Chi phí vượt dự toán ban đầu
• Phần mềm còn nhiều lỗi
4

## Trang 6

Chương 1: Quy trình và vòng đời phát triển phần mềm
Tại sao không thể sử dụng kỹ nghệ xây cất như xây dựng cầu để xây dựng các hệ điều hành?
• Thái độ đối với việc sập cầu/hệ điều hành
• Thông tin về CNPM thường không đầy đủ, không chắc chắn
• Độ phức tạp
• Bảo trì
Công nghệ phần mềm không thể xem giống như các kỹ nghệ thông thường khác.
Khía cạnh kinh tế
• CNPM và khoa học máy tính (tương tự như hóa học và kỹ nghệ hóa)
• Khoa học có phần thực nghiệm và lý thuyết: Phần thực nghiệm của Hóa
học là thí nghiệm còn của khoa học máy tính là lập trình.
• Khoa học máy tính nghiên cứu những sách khác nhau để tạo ra phần mềm.
Nhưng kỹ sư phần mềm chỉ quan tâm kỹ thuật có ý nghĩa kinh tế.
• Ví dụ: Phương pháp mã hóa mới KTmới (lập trình hướng thành phần)
nhanh hơn phương pháp đang sử dụng hiện thời KTcũ (lập trình hướng đối tượng)
là 10%. Chúng ta nên sử dụng phương pháp mới hay không?
• Câu trả lời thông thường là: Tất nhiên! Câu trả lời Công nghệ phần mềm:
xét hiệu quả của KTmới.
Khía cạnh bảo trì
• Vòng đời phần mềm: Một loạt các pha mà phần mềm phải trải qua từ khám phá các khái
niệm đến loại bỏ hoàn toàn.
• Mô hình vòng đời
• Pha yêu cầu
• Pha đặc tả
• Pha thiết kế
• Pha cài đặt
• Pha tích hợp
• Pha bảo trì
• Loại bỏ
• Bảo trì: Mọi thay đổi đối với sản phẩm một khách hàng đã đồng ý sản phẩm thỏa mãn tài
liệu đặc tả.
• Phần mềm tốt được bảo trì khác với phần mềm tồi bị loại bỏ
• Các dạng bảo trì”
- Bảo trì sửa lỗi [17,5%]: sửa chữa lỗi nhưng đặc tả không đổi
- Bảo trì nâng cao: sửa chữa theo thay đổi của đặc tả. Bảo trì hoàn thiện [60,5%]:
thêm chức năng để cải tiến sản phẩm. Bảo trì thích nghi [18%]: thay đổi phần
5

## Trang 7

Chương 1: Quy trình và vòng đời phát triển phần mềm
mềm để đáp ứng thay đổi của môi trường như quy định chính phủ, CPU, công
nghệ mới…
Kết luận: Bảo trì là pha tốn kém nhiều thời gian và chi phí
Khía cạnh phân tích và thiết kế
• 60 đến 70% lỗi của phần mềm là những lỗi do đặc tả và thiết kế
• Dữ liệu của Kelly, Sherif and Hops [1992] về chương trình không gian liên hành tinh của
Nasa
• 1,9 lỗi trên một trang đặc tả
• 0,9 lỗi trên một trang thiết kế
• 0,3 lỗi trên một trang chương trình nguồn
• Dữ liệu của Bhandari et al. [1994]: Lỗi trong cuối pha thiết kế của phiên bản mới của sản
phẩm
• 13% lỗi từ phiên bản trước
• 16% lỗi trong pha đặc tả mới
• 71% lỗi trong pha thiết kế mới
Kết luận: Xây dựng những kỹ thuật sinh ra thiết kế và đặc tả tốt hơn là một vấn đề quan trọng
trong công nghệ phần mềm.
Khía cạnh nhóm phát triển
• Phần cứng rẻ, khả năng tăng, kích thước giảm
• Phần mềm lớn, đắt. Nhiều phần mềm quá lớn nên một người không thể phát triển được
trong thời gian có hạn.
1.2 VÒNG ĐỜI PHÁT TRIỂN PHẦN MỀM
1.2.1 Quy trình phát triển phần mềm hướng đối tượng
• Tiến trình phần mềm là “phương cách” sản xuất ra phần mềm. Tiến trình phần mềm
nghiên cứu các cách kết hợp:
- Mô hình vòng đời
- Các công cụ CASE
- Các cá nhân xây dựng phần mềm
- Các công nghệ
Tiến trình phần mềm = Khía cạnh kỹ thuật + Khía cạnh quản lý
• Các tổ chức khác nhau có những tiến trình phần mềm khác nhau.
• Khâu viết tài liệu (quan trọng/không quan trọng)
• Chi phí dành cho kiểm thử (1/2 chi phí/không quan trọng)
• Tập trung khaua nghiên cứu, phát triển phần mềm. Khâu bảo trì dành cho người khác.
6

## Trang 8

Chương 1: Quy trình và vòng đời phát triển phần mềm
• Vì sao như vậy?
• Thiếu kỹ năng về kỹ nghệ phần mềm
• Nhiều người quản lý phần mềm thiếu kiến thức về bảo trì và phát triển phần mềm (do đó
trễ hạn!)
• Quan điểm về quản lý (giao đúng hạn hay kiểm tra kỹ trước khi giao)
• Phụ thuộc vào cá nhân
Có pha kiểm thử không?
• KHÔNG có pha kiểm thử. Vì sao? Kiểm thử là hoạt động thực hiện trong mọi pha của sản
xuất phần mềm.
• Check = test
• Testing: Thương được hiểu sau khi coding
• Kiểm tra (Varification): Thực hiện vào cuối mỗi pha
• Kiểm chứng (Validation): Thực hiện trước khi giao sản phẩm cho khách hàng
Có pha viết tài liệu không?
• KHÔNG có pha viết tài liệu
• Mọi pha phải được viết tài liệu trước khi khởi đầu một pha mới.
• Một số lý do:
- Tài liệu bị hoãn lại thì sẽ không bao giờ hoàn thành
- Cá nhân chịu trách nhiệm trong pha trước có thể đã chuyển sang bộ phận khác.
- Sản phẩm thường xuyên thay đổi trong khi phát triển vì thế ta cần tài liệu để ghi
lại điều này. Ví dụ, thiết kế thường phải sửa đổi trong khi cài đặt. Việc sửa đổi
như vậy chỉ có thể thực hiện được khi có tài liệu của nhóm thiết kế.
Kiểm thử và viết tài liệu được tiến hành trong mọi pha của tiến trình phần mềm.
SQA
• Nhóm đảm bảo chất lượng phần mềm (SQA: Software quality assurance):
◦ Có trách nhiệm đảm bảo sản phẩm được xây dựng đúng (theo đặc tả) và theo đơn đặt
hàng.
◦ Nhóm SQA phải đóng đúng vai trò ngay từ đầu của tiến trình và hoạt động trong mọi
pha của tiến trình phần mềm.
◦ SQA kiểm tra với khách hàng xem phiên bản cuối cùng thỏa mãn hoàn toàn chưa.
Pha yêu cầu
• Tiến trình phát triển phần mềm bắt đầu khi khách hàng tiếp xúc với công ty phần mềm và
cho rằng: Phần mềm có khả năng thích hợp với khách hàng và giá thành hợp lý.
• Khám phá khái niệm:
7

## Trang 9

Chương 1: Quy trình và vòng đời phát triển phần mềm
1. Trong lần gặp đầu tiên, khách hàng phát họa sản phẩm mà họ hình dung. Theo quan điểm
của người phát triển, mô tả này không rõ ràng, không hợp lý, mâu thuẫn hay không thể
xây dựng phần mềm như thế được.
2. Người phát triển xác định nhu cầu và ràng buộc của khách hàng
Kiểm thử pha yêu cầu:
• Làm bản mẫu nhanh: là mẫu phần mềm kết hợp nhiều chức năng của sản phẩm cuối cùng
nhưng bỏ qua những khía cạnh mà khách hàng không thấy được như cập nhật file hay xử
lý lỗi.
• Bản mẫu nhanh phải được kiểm tra bởi khách hàng và người sử dụng.
• Bản mẫu nhanh có thể thay đổi cho đến khi khách hàng và người sử dụng cho rằng nó có
những chức năng mà họ mong muốn.
Viết tài liệu pha yêu cầu:
• Tài liệu pha yêu cầu:
• Có bản mẫu: Bản mẫu nhanh. Bản ghi thỏa thuận với khách hàng và người
sử dụng về cơ sở xây dựng và sửa đổi bản mẫu.
• Không có bản mẫu (nhóm quyết định không xây dựng bản mẫu): Mô tả
nhu cầu khách hàng. Tài liệu này phải được khách hàng, người sử dụng và nhóm
phát triển kiểm tra trước khi nhóm SQA xem xét.
Pha đặc tả/phân tích
• Khi khách hàng cho rằng nhóm phát triển hiểu được yêu cầu, nhóm đặc tả viết tài liệu đặc
tả để mô tả chức năng của sản phẩm (những gì sản phẩm cần có + ràng buộc).
• Đặc tả bao gồm những input của sản phẩm và output được yêu cầu
• Ví dụ: Khách hàng cần tính bảng lương thì input bao gồm mức trả cho mỗi nhân viên,
thông tin từ hồ sơ cá nhân để tính thuế… và output là số lương thuế, chi bảo hiểm,…
• Yêu cầu của đặc tả
• Không nhập nhằng: không sử dụng thuật ngữ như tiện lợi, đầy đủ chức năng, nhanh,
98%...
• Đầy đủ: Thể hiện mọi yêu cầu của khách hàng
• Phi mâu thuẫn: không chứa mâu thuẫn
• Theo dõi được (Traceability): có thể lần theo phán đoán trong đặc tả trở lại phán đoán
đưa ra bởi khách hàng trong pha yêu cầu. Nếu đặc tả được trình bày đúng phương pháp,
có đánh chỉ số,… thì nhóm SQA sẽ ít gặp khó khăn. Nếu có bản mẫu thì phán đoán liên
quan của đặc tả phải theo dõi được đến bản mẫu.
• Môt khi đặc tả được hoàn thành và đã thông qua thì hình thành kế hoạch quản lý quá trình
sản xuất phần mềm (SPMP : The software product management plan).
• Yêu cầu kế hoạch:
8

## Trang 10

Chương 1: Quy trình và vòng đời phát triển phần mềm
• SPMP cần nêu lên thời gian thực hiện, chi phí cho từng pha, gán trách nhiệm cá nhân cho
từng pha, thời hạn hoàn thành cho mỗi pha.
• Mô hình vòng đời nào sẽ sử dụng, cấu trúc tổ chức, kỹ thuật và CASE sử dụng, lịch tình,
chi phí…
Kiểm thử pha đặc tả:
• Nguồn gốc chính của lỗi trong các phần mềm đã phân phối đến nay là những lỗi trong tài
liệu đặc tả và những lỗi này chỉ được phát hiện khi tổ chức khách hàng sử dụng nó.
• Duyệt xét lại (Review): là cách tốt nhất để kiểm tra đặc tả. Mục đích là xác định đặc tả có
đùng không. Nhóm SQA chủ trì cuộc họp với đại diện nhóm đặc tả và khách hàng.
Pha thiết kế
• Đặc tả - What
• Thiết kế - How
• Giữ lại quyết định thiết kế
• Thời điểm kết thúc
• Cho nhóm bảo trì
• Thiết kế nên mở (open-ended)
• Thiết kế kiến trúc : Phân rã sản phẩm thành mô đun
• Thiết kế chi tiết: Thiết kế các mô đun: cấu trúc dữ liệu, thuật toán
Kiểm thử pha thiết kế:
• Tài liệu viết sao cho dễ theo dõi
• Duyệt tài liệu
Pha cài đặt
• Cài đặt thiết kế chi tiết thành chương trình
Kiểm thử pha cài đặt:
• Rà soát
• Các test case
• Test không hình thức (desk checking)
• Test hình thức (Formal testing) do nhóm SQA
Tích hợp
• Kết hợp các mô đun và kiểm thử toàn bộ sản phẩm
Tài liệu pha tích hợp:
• Mã nguồn có chú thích
• Các test cases
9

## Trang 11

Chương 1: Quy trình và vòng đời phát triển phần mềm
1.2.2 Một số mô hình vòng đời phát triển phần mềm
a. Mô hình xây sửa (code and fixe)
• Không thiết kế
• Không đặc tả
 Bảo trì là ác mộng
• Là cách dễ dàng nhất để phát triển phần mềm
• Là cách đắt nhất
Hình 1.1: Mô hình xây và sửa
b. Mô hình thác nước (waterfall)
• Đặc trưng bởi
 Các vòng lặp phản hồi
 Hướng tài liệu
 Mô hình thác nước không biểu hiện thứ tự các sự kiện
• Thuận lợi
 Tài liệu
 Bảo trì dễ dàng
• Bất lợi
 Tài liệu đặc tả
o Joe và Jane Johnson
o Mark Marberry
10

![Trang 11 - img_p011_01.jpg|924x675](images/img_p011_01.jpg)

## Trang 12

Chương 1: Quy trình và vòng đời phát triển phần mềm
Hình 1.2: Mô hình thác nước
c. Mô hình bản mẫu nhanh (Rapid prototype)
• Mô hình tuyến tính
• “Nhanh”
Hình 1.3: Mô hình bản mẫu nhanh
d. Mô hình lặp và tăng trưởng (Iteration and Increasement)
• Trong thực tế, chúng ta không thể nói về “pha phân tích”
 Mặc dù, các thao tác của pha phân tích trải rộng xuyên suốt vòng đời phần mềm.
• Tiến trình phát triển phần mềm là lặp
 Mỗi phiên bản kế tiếp tiến gần với hệ thống đích hơn phiên bản trước đó.
Luật Miller:
11

![Trang 12 - img_p012_01.jpg|1099x897](images/img_p012_01.jpg)
![Trang 12 - img_p012_02.jpg|1099x890](images/img_p012_02.jpg)

## Trang 13

Chương 1: Quy trình và vòng đời phát triển phần mềm
• Ở bất cứ thời điểm nào, chúng ta chỉ có thể tập trung vào khoảng 7 chunks ( tương ứng
7đơn vị thông tin)
• Để xử lý lượng thông tin lớn hơn yêu cầu sử dụng bước làm mịn theo kiểu bậc thang
 Tập trung vào các khía cạnh quan trọng nhất hiện thời
 Các khía cạnh trì hoãn thường ít quan trọng hơn
 Cuối cùng mọi khía cạnh đều được xử lý nhưng theo thứ tự mức độ quan trọng
hiện thời
Đây là tiến trình tăng
Hình 1.4: Các bước tăng trưởng
• Lặp và tăng được sử dụng chung với các mô hình khác.
 Không có Episode nào mà chỉ có pha “xác định yêu cầu” hoặc “pha thiết kế”
 Có nhiều thể hiện ở mỗi pha
Hình 1.5: Các bước lặp và tăng trưởng
• Số lượng của sự gia tăng sẽ thay đổi – không phải là 4
• Và số lượng vòng lặp cũng thay đồi không phải luôn bằng ba.
12

![Trang 13 - img_p013_01.jpg|1537x915](images/img_p013_01.jpg)
![Trang 13 - img_p013_02.jpg|1449x775](images/img_p013_02.jpg)

## Trang 14

Chương 1: Quy trình và vòng đời phát triển phần mềm
Các pha cổ điển với các workflow
• Các pha tuần tự không có trong thế giới thực
• Mặc dù có 5 workflow (luồng công việc) chính được thực hiện ở trên toàn vòng đời phát
triển phần mềm
 Luồng công việc xác định yêu cầu - Requirements workflow
 Luồng công việc phân tích - Analysis workflow
 Luồng công việc thiết kế - Design workflow
 Luồng công việc cài đặt - Implementation workflow
 Luồng công việc kiểm thử - Test workflow
Các luồng công việc
• Cả năm luồng công việc chính được thực hiện trên toàn bộ vòng đời phần mềm
• Tuy nhiên, ở mỗi một thời điểm có một luồng công việc chiếm ưu thế.
• Chẳng hạn:
 Ở đầu mỗi vòng đời phát triển phần mềm
o Luồng công việc đặc tả yêu cầu chiếm ưu thế
 Ở cuối mỗi vòng đời phát triển phần mềm
o Luồng công việc cài đặt và kiểm thử chiếm ưu thế
• Các hoạt động lập kế hoạch và viết tài liệu được thực hiện xuyết suốt vòng đời phát triển
phần mềm
Xem xét lại bài toán Winburg Mini
• Mô hình cây tiến hóa đã được thêm vào mô hình vòng đời lặp và tăng
• Luồng kiểm thử đã bị bỏ quên – mô hình cây tiến hóa giả sử rằng kiểm thử liên tục
• Đối với quá trình tăng:
 Mỗi Episode tương ứng với một sự gia tăng
 Không phải mỗi sự gia tăng đều bao gồm mọi luông công việc
 Sự gia tăng B không được hoàn thiện
 Những đường nét đứt biểu diễn sự bảo trì
o Episodes 2, 3: Bảo trì sửa lỗi
o Episode 4: Bảo trì hoàn thiện chức năng
Rủi ro và những khía cạnh khác của mô hình lặp và tăng
• Chúng ta có thể xem xét toàn bộ dự án như là một tập các dự án nhỏ (quá trình tăng)
• Mỗi dự án nhỏ gồm
 Tài liệu yêu cầu
 Tài liệu phân tích
 Tài liệu thiết kế
 Tài liệu cài đặt
13

## Trang 15

Chương 1: Quy trình và vòng đời phát triển phần mềm
 Tài liệu kiểm thử
• Tập tài liệu cuối cùng là sản phẩm phần mềm hoàn thiện
• Trong suốt dự án nhỏ:During each mini project we
 Mở rộng các tài liệu (Sự gia tăng);
 Kiểm tra tài liệu (luồng công việc kiểm thử); và
 Nếu cần, thay đổi các tài liệu liên quan (vòng lặp)
• Mỗi vòng lặp có thể được xem xét như là một mô hình vòng đời thác nước nhỏ nhưng
hoàn thiện
• Trong suốt mỗi vòng lặp chúng ta lựa chọn một phần của hệ thống phần mềm
• Trong mỗi phần đó cần thực hiện:
 Pha xác định yêu cầu cổ điển
 Pha phân tích cổ điển
 Pha thiết kế cổ điển
 Pha cài đặt cổ điển
Điểm mạnh của mô hình vòng đời lặp và tăng
• Có nhiều sự tối ưu cho việc kiểm tra tính đúng đắn của sản phẩm
 Mỗi vòng lặp có tích hợp luồng công việc kiểm thử
 Các lỗi có thể được phát hiện và sửa chữa sớm
• Sự mạnh mẽ của kiến trúc có thể được xác định sớm trong vòng đời
 Kiến trúc – các mô đun thành phần khác nhau và cách chúng kết hợp với nhau
 Sự mạnh mẽ - có khả năng xử lý việc mở rộng và thay đổi mà hệ thống không bị
tách thành từng mảnh
• Chúng ta có thể giảm bớt rủi ro sớm hơn
 Lúc nào cũng vậy rủi ro luôn liên quan tới quá trình phát triển phần mềm và bảo
trì
• Chúng ta có một phiên bản hệ thống phần mềm đang làm việc
 Khách hàng và người dùng có thể thử nghiệm với phiên bản này để xác định cái
họ cần thay đổi
 Mức độ thay đổi: các phiên bản từng phần đưa ra để làm cho sự giới thiệu sản
phẩm mới tới tổ chức khách hàng dễ dàng hơn.
• Có bằng chứng thực nghiệm chứng tỏ mô hình vòng đời làm việc
• Các bản tường trình CHAOS của nhóm Standish đã chỉ ra phần trăm phần mềm thành
công tăng
• Lý do của sự suy giảm của các dự án thành công năm 2004 bao gồm:
 Nhiều dự án lớn trong năm 2004 hơn năm 2002
 Sử dụng mô hình thác nước
 Thiếu sự quan tâm của người dùng
 Thiếu sự hỗ trợ từ những người điều hành lâu năm
Việc quản lý lặp và tăng
14

## Trang 16

Chương 1: Quy trình và vòng đời phát triển phần mềm
• Mô hình vòng đời lặp và tăng là tập hợp các mô hình thách nước…
• … bởi vì mô hình vòng đời lặp và tăng là mô hình thác nước, được áp dụng liên tiếp
• Mỗi sự gia tăng là mộ dự án nhỏ theo mô hình vòng đời thác nước
e. Mô hình xoắn ốc (Spiral)
Là mô hình bản mẫu nhanh kết hợp với phân tích rủi ro đi kèm ở mỗi pha
Đặc điểm chính của mô hình xoán ốc: Nếu các rủi ro không được làm giảm bớt, thì dự án bị kết
thúc ngay lập tức.
Hình 1.6: Mô hình xoắn ốc
Mô hình xoắn ốc đầy đủ:
• Ở trước mỗi pha là các giải pháp và phân tích rủi ro
• Theo sau mỗi pha là: Đánh giá và lập kế hoạch cho pha tiếp theo
• Chiều bán kính: Chi phí tích lũy cho đến hiện tại
• Chiều góc: sự đi lên theo vòng ốc
Hình 1.7: Các bước lặp xoắn ốc
• Điểm mạnh của mô hình xoắn ốc:
15

![Trang 16 - img_p016_01.jpg|1099x1176](images/img_p016_01.jpg)
![Trang 16 - img_p016_02.jpg|1794x1490](images/img_p016_02.jpg)

## Trang 17

Chương 1: Quy trình và vòng đời phát triển phần mềm
• Dễ dàng thay đổi mức độ kiểm thử
• Không phân biệt giữa phát triển và bảo trì
• Điểm yếu của mô hình xoắn ốc:
• Chỉ phù hợp với những phần mềm lớn
• Chỉ phù hợp với những phần mềm nội bộ
f. Mô hình mã nguồn mở (Open source)
• Hai pha không hình thức
• Đầu tiên, một các nhân xây dựng một phiên bản đầu tiên
 Đưa phiên bản này lên Internet (ví dụ: SourceForge.net)
• Sau đó, nếu có sự quan tâm về dự án này
 Phiên bản đầu tiên sẽ được tải về một cách rộng rãi
 Người dùng trở thành người đồng phát triển
 Sản phẩm được mở rộng
• Điểm chính: Các cá nhân nhìn chung làm việc tình nguyện đối với dự án mã nguồn mở
trong thời gian rảnh rỗi của họ
• Các hoạt động trong pha phi hình thức thứ hai
 Báo cáo và sửa lỗi
o Bảo trì sửa lỗi
 Thêm các chức năng mới
o Bảo trì hoàn thiện chức năng
o Điều chỉnh phần mềm ở môi trường mới
o Bảo trì thích hợp
o Pha phi hình thức thứ hai chỉ bao gồm bảo trì sau khi đã chuyển giao sản phẩm
o Từ “người đồng phát triển” trong slide trước có thể thay thế bằng từ “đồng bảo trì”
• Mô hình vòng đời bảo trì sau khi chuyển giao sản phẩm
Hình 1.8: Mô hình mã nguồn mở
• Sản phẩm mã nguồn đóng được bảo trì và kiểm thử bởi nhân viên
 Người dùng có thể đưa ra bản tường trình sự thất bại của phần mềm (failure)
nhưng không bao giờ đưa ra được lỗi mã nguồn (fault) (vì mã nguồn không sẵn
có)
16

![Trang 17 - img_p017_01.jpg|1091x569](images/img_p017_01.jpg)

## Trang 18

Chương 1: Quy trình và vòng đời phát triển phần mềm
• Phần mềm mã nguồn mở nhìn chung được bảo trì bởi người tình nguyện viên không
lương
 Người dùng được khuyến khích đưa ra bản tường trình về sự thất bại của phần
mềm (failure) cũng như lỗi mã nguồn (fault)
• Nhóm chính
 Số lượng nhỏ những người bảo trì tận tụy với sở thích, thời gian và những kỹ năng
cần thiết để đưa ra những báo cáo lỗi mã nguồn đã được cố định(“fixes”)
 Họ chịu trách nhiệm quản lý dữ án
 Họ có quyền cài đặt lại những lỗi đã cố định
• Nhóm ngoại vi
 Users who choose to submit defect reports from time to time
• Các phiên bản mới của phần mềm mã nguồn đóng được phát hành thường xuyên một năm
một lần
 Sau khi đã được kiểm thử cẩn thận bởi nhóm quản lý chất lượng phần mềm
• Các phát hành của nhóm chính của một phiên bản mới của sản phẩm mã nguồn mở được
đưa ra ngay khi sẵn sàng
 Có thể là một tháng hoặc thậm chí là một ngày so với với phiên bản trước đó
 Nhóm chính thực hiện kiểm thử tối thiểu
 Kiểm thử mở rộng được thực hiện bởi các thành viên của nhóm ngoại vi trong
suốt thời gian sử dụng phần mềm
 “Phát hành sớm và thường xuyên”
• Phiên bản làm việc đầu tiên được đưa ra khi sử dụng:
 Mô hình bản mẫu nhanh;
 Mô hình xây và sửa; và
 Mô hình mã nguồn mở
• Sau đó:
 Mô hình bản mẫu nhanh
o Phiên bản đầu tiên bị bỏ qua
 Mô hình xây và sửa và mô hình vòng đời mã nguồn mở
o Phiên bản ban đầu trở thành phiên bản đích
• Do đó, trong dự án mã nguồn mở, nhình chung không có đặc tả và không có thiết kế
• Một số dự án mã nguồn mở đã thành công như thế nào khi không có đặc tả hoặc thiết kế?
• Sản phẩm mã nguồn mở đã thu hút được một số chuyên gia phần mềm tốt nhất trên thế
giới
 Họ có thể xây dựng các chức năng hiệu quả mà không cần đặc tả hoặc thiết kế
• Tuy nhiên, cuối cùng thì sự phát triển sản phẩm mã nguồn mở cũng dừng lại khi mà nó
không có sự bảo trì nữa
• Mô hình vòng đời mã nguồn mở bị hạn chế trong khả năng ứng dụng của nó
• Nó có thể thành công cực độ đối với những dự án cơ sở hạ tầng như
17

## Trang 19

Chương 1: Quy trình và vòng đời phát triển phần mềm
 Hệ điều hành (Linux, OpenBSD, Mach, Darwin)
 Trình duyệt Web (Firefox, Netscape)
 Trình biên dịch (gcc)
 Máy chủ Web (Apache)
 Hệ thống quản lý dữ liệu (MySQL)
• Không thể phát triển mã nguồn mở một sản phẩm phần mềm mà chỉ được sử dụng trong
tổ chức thương mại
 Các thành viên của cả nhóm chính và nhóm ngoại vi đều luôn luôn là những người
dùng của phần mềm đang được phát triển
• Mô hình vòng đời mã nguồn mở không không thể áp dụng được trừ khi sản phẩm đích
được xem xét bởi một số lượng lớn người dùng vì sản phẩm đó có ích cho họ.
• Khoảng một nửa dự án mã nguồn mở trên Web không thu hút được các nhóm phát triển
vào làm việc cho dự án
• Even where work has started, the overwhelming preponderance will never be completed
• Nhưng khi mô hình mã nguồn mở đã làm việc thì đối khi nó cũng đem lại thành công
đáng kinh ngạc
 Những sản phẩm mã nguồn mở được kể ở slide trước đã đước sử dụng bởi hàng
triệu người dùng
1.3 UML - CÔNG CỤ HỖ TRỢ PHÂN TÍCH THIẾT KẾ HƯỚNG ĐỐI TƯỢNG
1.3.1 Lịch sử ra đời của UML
Việc áp dụng rộng rãi phương pháp hướng đối tượng đã đặt ra yêu cầu cần phải xây dựng một
phương pháp mô hình hóa để có thể sử dụng như một chuẩn chung cho những người phát triển
phần mềm hướng đối tượng trên khắp thế giới. Trong khi các ngôn ngữ hướng đối tượng ra đời
khá sớm, ví dụ như Simula-67 (năm 1967), Smalltalk (đầu những năm 1980), C++, CLOS (giữa
những năm 1980)…thì những phương pháp luận cho phát triển hướng đối tượng lại ra đời khá
muộn. Cuối những năm 80, đầu những năm 1990, một loạt các phương pháp luận và ngôn ngữ
mô hình hóa hướng đối tượng mới ra đời, như Booch của Grady Booch, OMT của James
Rambaugh, OOSE của Ivar Jacobson, hay OOA and OOD của Coad và Yordon.
Mỗi phương pháp luận và ngôn ngữ trên đều có hệ thống ký hiệu riêng, phương pháp xử
lý riêng và công cụ hỗ trợ riêng. Chính điều này đã thúc đẩy những người tiên phong trong lĩnh
vực mô hình hoá hướng đối tượng ngồi lại cùng nhau để tích hợp những điểm mạnh của mỗi
phương pháp và đưa ra một mô hình thống nhất chung. Nỗ lực thống nhất đầu tiên bắt đầu khi
Rumbaugh gia nhập nhóm nghiên cứu của Booch tại tập đoàn Rational năm 1994 và sau đó
Jacobson cũng gia nhập nhóm này vào năm 1995.
James Rumbaugh, Grady Booch và Ivar Jacobson đã cùng cố gắng xây dựng được một
Ngôn Ngữ Mô Hình Hoá Thống Nhất và đặt tên là UML (Unifield Modeling Language). UML
18

## Trang 20

Chương 1: Quy trình và vòng đời phát triển phần mềm
đầu tiên được đưa ra năm 1997 và sau đó được chuẩn hoá để trở thành phiên bản 1.0. Chương
này trình bày ngôn ngữ UML phiên bản 2.0.
1.3.2 UML – Ngôn ngữ mô hình hoá hướng đối tượng
UML (Unified Modelling Language) là ngôn ngữ mô hình hoá tổng quát được xây dựng để đặc
tả, phát triển và viết tài liệu cho các khía cạnh trong phát triển phần mềm hướng đối tượng. UML
giúp người phát triển hiểu rõ và ra quyết định liên quan đến phần mềm cần xây dựng. UML bao
gồm một tập các khái niệm, các ký hiệu, các biểu đồ và hướng dẫn. UML hỗ trợ xây dựng hệ
thống hướng đối tượng dựa trên việc nắm bắt khía cạnh cấu trúc tĩnh và các hành vi động của hệ
thống.
•
Các cấu trúc tĩnh định nghĩa các kiểu đối tượng quan trọng của hệ thống, nhằm cài đặt
và chỉ ra mối quan hệ giữa các đối tượng đó.
•
Các hành vi động (dynamic behavior) định nghĩa các hoạt động của các đối tượng
theo thời gian và tương tác giữa các đối tượng hướng tới đích.
Các mục đích của ngôn ngữ mô hình hoá thống nhất UML:
• Mô hình hoá các hệ thống sử dụng các khái niệm hướng đối tượng.
• Thiết lập sự liên hệ từ nhận thức của con người đến các sự kiện cần mô hình hoá.
• Giải quyết vấn đề về mức độ thừa kế trong các hệ thống phức tạp với nhiều ràng buộc
khác nhau.
• Tạo một ngôn ngữ mô hình hoá có thể sử dụng được bởi người và máy.
UML quy định một loạt các ký hiệu và quy tắc để mô hình hoá các pha trong quá trình phát triển
phần mềm hướng đối tượng dưới dạng các biểu đồ.
1.3.3 Các khái niệm cơ bản trong UML
• Khái niệm mô hình
Mô hình là một biểu diễn của sự vật hay một tập các sự vật trong một lĩnh vực áp dụng nào đó
theo một cách khác. Mô hình nhằm nắm bắt các khía cạnh quan trọng của sự vật, bỏ qua các khía
cạnh không quan trọng và biểu diễn theo một tập ký hiệu và quy tắc nào đó. Các mô hình thường
được xây dựng sao cho có thể vẽ được thành các biểu đồ dựa trên tập ký hiệu và quy tắc đã cho.
Khi xây dựng các hệ thống, mô hình được sử dụng nhằm thoả mãn các mục đích sau:
•
Nắm bắt chính xác yêu cầu và tri thức miền mà hệ thống cần phát triển
•
Thể hịên tư duy về thiết kế hệ thống
•
Trợ giúp ra quyết định thiết kế dựa trên việc phân tích yêu cầu
•
Tổ chức, tìm kiếm, lọc, kiểm tra và sửa đổi thông tin về các hệ thống lớn.
19

## Trang 21

Chương 1: Quy trình và vòng đời phát triển phần mềm
•
Làm chủ được các hệ thống phức tạp
Các thành phần trong một mô hình bao gồm:
•
Ngữ nghĩa và biểu diễn: Ngữ nghĩa là nhằm đưa ra ý nghĩa, bản chất và các tính chất
của tập các ký hiệu. Biểu diễn là phương pháp thể hiện mô hình theo cách sao cho có
thể nhìn thấy được.
•
Ngữ cảnh: mô tả tổ chức bên trong, cách sử dụng mô hình trong tiến trình phần mềm
…
• Các hướng nhìn (View) trong UML
Các mô hình trong UML nhằm mục đích hỗ trợ phát triển các hệ thống phần mềm hướng đối
tượng. Trong phương pháp luận hướng đối tượng không có sự phân biệt rạch ròi giữa các pha hay
các bước. Tuy nhiên, thông thường UML vẫn được chia thành một số hướng nhìn và nhiều loại
biểu đồ.
Một hướng nhìn trong UML là một tập con các biểu đồ UML được xây dựng để biểu diễn
một khía cạnh nào đó của hệ thống.
Sự phân biệt giữa các hướng nhìn là rất linh hoạt. Có thể có những biểu đồ UML có mặt
trong cả hai hướng nhìn. Các hướng nhìn cùng các biểu đồ tương ứng được mô tả trong bảng sau:
Khía cạnh Hướng nhìn Các biểu Các khái niệm chính
chính đồ
Khía cạnh cấu Hướng nhìn tĩnh (static Biểu đồ lớp, liên hệ, kế thừa, phụ
trúc hệ thống view) lớp thuộc, giao diện
Hướng nhìn use case Biểu đồ Use case, tác nhân, liên
(Use case view) use case hệ, extend, include …
Hướng nhìn cài đặt Biểu đồ Thành phần, giao diện,
(implementation view) thành phần quan hệ phụ thuộc …
Hướng nhìn triển khai Biểu đồ Node, thành phần, quan hệ
(deployment view) triển khai phụ thuộc, vị trí (location)
Khía cạnh động Hướng nhìn máy trạng Biểu đồ Trạng thái, sự kiện,
thái (state machine view) trạng thái chuyển tiếp, hành động
Hướng nhìn hoạt động Biểu đồ Trạng thái, sự kiện,
(activity view) động chuyển tiếp, kết hợp, đồng
bộ …
Hướng nhìn tương tác Biểu đồ Tương tác, đối tượng,
(interaction view) tuần tự thông điệp, kích hoạt …
20

## Trang 22

Chương 1: Quy trình và vòng đời phát triển phần mềm
Biểu đồ Cộng tác, vai trò cộng tác,
cộng tác thông điệp …
Khía cạnh quản Hướng nhìn quản lý mô Biểu đồ Gói, hệ thống con, mô
lý mô hình hình lớp hình
Khía cạnh khả Tất cả Tất cả Các ràng buộc, stereotype,
năng mở rộng …
Bảng 1.1: Các hướng nhìn trong UML
1.3.4 Các biểu đồ UML
Thành phần mô hình chính trong UML là các biểu đồ:
• Biểu đồ use case biểu diễn sơ đồ chức năng của hệ thống. Từ tập yêu cầu của hệ
thống, biểu đồ use case sẽ phải chỉ ra hệ thống cần thực hiện điều gì để thoả mãn các
yêu cầu của người dùng hệ thống đó. Đi kèm với biểu đồ use case là các kịch bản.
• Biểu đồ lớp chỉ ra các lớp đối tượng trong hệ thống, các thuộc tính và phương thức
của từng lớp và các mối quan hệ giữa những lớp đó.
• Biểu đồ trạng thái tương ứng với mỗi lớp sẽ chỉ ra các trạng thái mà đối tượng của
lớp đó có thể có và sự chuyển tiếp giữa những trạng thái đó.
• Các biểu đồ tương tác biểu diễn mối liên hệ giữa các đối tượng trong hệ thống và
giữa các đối tượng với các tác nhân bên ngoài. Có hai loại biểu đồ tương tác:
 Biểu đồ tuần tự: Biểu diễn mối quan hệ giữa các đối tượng và giữa các đối tượng
và tác nhân theo thứ tự thời gian.
 Biểu đồ cộng tác: Biểu diễn mối quan hệ giữa các đối tượng và giữa các đối tượng
và tác nhân nhưng nhấn mạnh đến vai trò của các đối tượng trong tương tác.
• Biểu đồ hoạt động biểu diễn các hoạt động và sự đồng bộ, chuyển tiếp các hoạt động,
thường được sử dụng để biểu diễn các phương thức phức tạp của các lớp.
• Biểu đồ thành phần định nghĩa các thành phần của hệ thống và mối liên hệ giữa các
thành phần đó.
• Biểu đồ triển khai hệ thống mô tả hệ thống sẽ được triển khai như thế nào, thành phần
nào được cài đặt ở đâu, các liên kết vật lý hoặc giao thức truyền thông nào được sử dụng.
Dựa trên tính chất của các biểu đồ, UML chia các biểu đồ thành hai lớp mô hình1:
• Biểu đồ mô hình cấu trúc (Structural Modeling Diagrams): biểu diễn các cấu trúc
tĩnh của hệ thống phần mềm được mô hình hoá. Các biểu đồ trong mô hình tĩnh tập
trung biểu diễn khía cạnh tĩnh của hệ thống, liên quan đến cấu trúc cơ bản cũng như
1 Tham khảo http://www.sparxsystems.com.au/resources/uml2_tutorial/
21

## Trang 23

Chương 1: Quy trình và vòng đời phát triển phần mềm
các phần tử chính trong miền quan tâm của bài toán. Các biểu đồ trong mô hình tĩnh
bao gồm:
1. Biểu đồ gói
2. Biểu đồ đối tượng và lớp
3. Biểu đồ thành phần
4. Biểu đồ triển khai
• Biểu đồ mô hình hành vi (Behavioral Modeling Diagrams): Nắm bắt đến các
hoạt động và hành vi của hệ thống, cũng như tương tác giữa các phần tử bên trong và
bên ngoài hệ thống. Các dạng biểu đồ trong mô hình động bao gồm:
 Biểu đồ use case
 Biểu đồ tương tác dạng tuần tự
 Biểu đồ tương tác dạng cộng tác
 Biểu đồ trạng thái
 Biểu đồ động
Chúng ta sẽ lần lượt xem xét chi tiết các biểu đồ UML, mỗi biểu đồ sẽ được trình bày ý nghĩa của
nó, tập kí hiệu UML cho biểu đồ đó và một ví dụ.
a. Biểu đồ use case
Ý nghĩa
Biểu đồ use case biểu diễn sơ đồ chức năng của hệ thống. Từ tập yêu cầu của hệ thống, biểu đồ
use case sẽ phải chỉ ra hệ thống cần thực hiện điều gì để thoả mãn các yêu cầu của người dùng hệ
thống đó. Đi kèm với biểu đồ use case là các kịch bản (scenario). Có thể nói, biểu đồ use case chỉ
ra sự tương tác giữa các tác nhân và hệ thống thông qua các use case.
Mỗi use case mô tả một chức năng mà hệ thống cần phải có xét từ quan điểm người sử
dụng. Tác nhân là con người hay hệ thống thực khác cung cấp thông tin hay tác động tới hệ
thống.
Một biểu đồ use case là một tập hợp các tác nhân, các use case và các mối quan hệ giữa
chúng. Các use case trong biểu đồ use case có thể được phân rã theo nhiều mức khác nhau.
Tập ký hiệu UML cho biểu đồ use case
Một biểu đồ Use Case chứa các phần tử mô hình biểu thị hệ thống, tác nhân cũng như các trường
hợp sử dụng và các mối quan hệ giữa các Use Case. Chúng ta sẽ lần lượt xem xét các phần tử mô
hình này:
• Hệ thống: Với vai trò là thành phần của biểu đồ use case, hệ thống biểu diễn ranh giới
giữa bên trong và bên ngoài của một chủ thể trong phần mềm chúng ta đang xây dựng.
Chú ý rằng một hệ thống ở trong biểu đồ use case không phải bao giờ cũng nhất thiết là
22

## Trang 24

Chương 1: Quy trình và vòng đời phát triển phần mềm
một hệ thống phần mềm; nó có thể là một chiếc máy, hoặc là một hệ thống thực (như một
doanh nghiệp, một trường đại học, …).
• Tác nhân (actor): là người dùng của hệ thống, một tác nhân có thể là một người dùng
thực hoặc các hệ thống máy tính khác có vai trò nào đó trong hoạt động của hệ thống.
Như vậy, tác nhân thực hiện các use case. Một tác nhân có thể thực hiện nhiều use case và
ngược lại một use case cũng có thể được thực hiện bởi nhiều tác nhân.
• Các use case: Đây là thành phần cơ bản của biểu đồ use case. Các use case được biểu
diễn bởi các hình elip. Tên các use case thể hiện một chức năng xác định của hệ thống.
• Mối quan hệ giữa các use case: giữa các use case có thể có các mối quan hệ như sau:
• Include: use case này sử dụng lại chức năng của use case kia.
• Extend: use case này mở rộng từ use case kia bằng cách thêm vào một chức năng cụ thể.
• Generalization: use case này được kế thừa các chức năng từ use case kia.
Các phần tử mô hình use case cùng với ý nghĩa và cách biểu diễn của nó được tổng kết trong
Bảng 1.2.
Phần tử mô Ý nghĩa Cách biểu diễn Ký hiệu trong biểu đồ
hình
Use case Biểu diễn một Hình ellip chứa tên của
Usecase name
chức năng xác use case
định của hệ thống
Tác nhân Là một đối tượng Biểu diễn bởi một lớp
bên ngoài hệ thống kiểu actor (hình người
tương tác trực tiếp tượng trưng)
với các use case
<<extend>>
Mối quan hệ Tùy từng dạng Extend và include có
g<iữ<ain ccláucd eu>se> quan hệ dạng các mũi tên đứt
case nét
Generalization có dạng
mũi tên tam giác.
Biên của hệ Tách biệt phần bên Được biểu diễn bới một
thống trong và bên ngoài hình chữ nhật rỗng.
hệ thống
Bảng 1.2: Các phần tử mô hình trong biểu đồ use case
23

![Trang 24 - img_p024_01.png|61x121](images/img_p024_01.png)

## Trang 25

Chương 1: Quy trình và vòng đời phát triển phần mềm
b. Biểu đồ lớp
Ý nghĩa
Trong phương pháp hướng đối tượng, một nhóm đối tượng có chung một số thuộc tính và phương
thức tạo thành một lớp. Mối tương tác giữa các đối tượng trong hệ thống sẽ được biểu diễn thông
qua mối quan hệ giữa các lớp.
Các lớp (bao gồm cả các thuộc tính và phương thức) cùng với các mối quan hệ sẽ tạo
thành biểu đồ lớp. Biểu đồ lớp là một biểu đồ dạng mô hình tĩnh nhằm mô tả hướng nhìn tĩnh về
một hệ thống bằng các khái niệm lớp, các thuộc tính, phương thức của lớp và mối quan hệ giữa
chúng với nhau.
Tập ký hiệu UML cho biểu đồ lớp
Trong phần này, tài liệu sẽ xem xét các vấn đề liên quan đến biểu diễn sơ đồ lớp trong UML.
Cuối phần này sẽ là một bảng tổng kết các ký hiệu UML sử dụng trong sơ đồ lớp.
• Kí hiệu lớp: trong UML, mỗi lớp được biểu diễn bởi hình chữ nhật gồm 3 phần: tên lớp,
các thuộc tính và các phương thức.
• Thuộc tính: các thuộc tính trong biểu đồ lớp được biểu diễn theo cấu trúc chung như sau:
phạm_vi tên : kiểu số_đối_tượng = mặc_định (Giá_ trị_giới_hạn )
Trong đó:
phạm_vi cho biết phạm vi truy nhập của thuộc tính. Có ba kiểu xác định thuộc tính phổ
biến là:
+: thuộc tính kiểu public
#: thuộc tính kiểu protected
-: thuộc tính kiểu private.
~: thuộc tính được phép truy nhập tới từ các lớp trong cùng package
Các phạm vi của thuộc tính có thể được biểu diễn dưới dạng ký hiệu (+, #, -, ~) hoặc biểu
diễn dưới dạng các từ khoá (public, protected, private).
Tên: là xâu ký tự biểu diễn tên thuộc tính.
kiểu: là kiểu dữ liệu của thuộc tính.
số_đối_tượng: chỉ ra số đối tượng khai báo cho thuộc tính ứng với một mặc_định: là giá
trị khởi đầu mặc định (nếu có) của thuộc tính.
Giá_ trị_giới_hạn: là giới hạn các giá trị cho thuộc tính (thông tin này không bắt buộc).
Ví dụ một khai báo thuộc tính đầy đủ:
purchaseDate:Date[1] =”01-01-2000” (Saturday)
24

## Trang 26

Chương 1: Quy trình và vòng đời phát triển phần mềm
• Phương thức (method): các phương thức trong UML được biểu diễn theo cấu trúc chung
như sau [UNG]:
phạm_vi tên(danh_s ách_tham_số): kiểu_trả_lại { ki ểu_ph ương_thức}
Trong đó:
visibility biểu diễn phạm vi cho phương thức. Giống như đối với thuộc tính, có ba dạng
kiểu xác định cơ bản cho phương thức là:
• +: phương thức kiểu public
• #: phương thức kiểu protected
• -: phương thức kiểu private
• ~: phương thức được phép truy nhập tới từ các lớp trong cùng package
tên là xâu ký tự xác định tên của phương thức.
kiểu_trả_lại: chỉ ra kiểu giá trị trả về của phương thức.
danh_sách_tham_số: biểu diễn danh sách các tham số trong khai báo của phương thức.
Mỗi tham số được biểu diễn dưới dạng chung: tên tham số: kiểu giá trị = giá trị mặc
định.
ki ểu_ph ương_thức: không bắt buộc, cho biết kiểu phương thức. Phương thức có thể nhận
một trong các kiểu đặc biệt sau:
abstract: phương thức kiểu trừu tượng
query: phương thức kiểu truy vấn.
Ví dụ một khai báo phương thức cho một lớp:
generatePurchaseList(prodID:int): String
• Các kiểu lớp trong UML
UML định nghĩa một số kiểu lớp đăc biệt dựa trên vai trò của nó trong biểu đồ lớp. Ngoài kiểu
lớp thông thường đã trình bày ở trên, UML còn định nghĩa một số kiểu lớp bổ sung gồm:
• Lớp thực thể: là lớp đại diện cho các thực thể chứa thông tin về các đối tượng xác định
nào đó.
• Lớp biên (lớp giao diện): là lớp nằm ở ranh giới giữa hệ thống với môi trường bên ngoài,
thực hiện vai trò nhận yêu cầu trực tiếp từ các tác nhân và chuyển các yêu cầu đó cho các
lớp bên trong hệ thống.
• Lớp điều khiển: thực hiện các chức năng điều khiển hoạt động của hệ thống ứng với các
chức năng cụ thể nào đó với một nhóm các lớp biên hoặc lớp thực thể xác định.
STT Kiểu lớp Kí hiệu UML
25

## Trang 27

Chương 1: Quy trình và vòng đời phát triển phần mềm
1 Lớp thực thể
2 Lớp biên (lớp giao diện)
3 Lớp điều khiển
Bảng 1.3: Các kiểu lớp trong UML
• Các mối quan hệ trong biểu đồ lớp
Giữa các lớp có các dạng quan hệ cơ bản như sau:
- Quan hệ kết hợp (Association): Một kết hợp (association) là một sự nối kết giữa các lớp,
cũng có nghĩa là sự nối kết giữa các đối tượng của các lớp này. Trong UML, một quan hệ
đượcấnc định nhằm mô tả một tập hợp các liên kết (links), tức là một sự liên quan về ngữ
nghĩa (semantic connection) giữa một nhóm các đối tượng được biểu diễn bởi các lớp
tương ứng. Mặc định, quan hệ kết hợp được biểu diễn bởi đoạn thẳng 2 chiều nối 2 đối
tượng và có thể kèm theo ngữ nghĩa của quan hệ tại hai đầu của đoạn thẳng.
- Khái quát hóa (Generalization): Khái quát hóa là mối quan hệ giữa một lớp có các đặc
trưng mang tính khái quát cao hơn và một lớp có tính chất đặc biệt hơn. Trong sơ đồ lớp,
mối quan hệ khái quát hóa chính là sự kế thừa của một lớp từ lớp khác. Quan hệ khái quát
hoá được biểu diễn bằng một mũi tên có tam giác rỗng gắn ở đầu.
- Quan hệ cộng hợp (Aggregation): là dạng quan hệ mô tả một lớp A là một phần của lớp B
và lớp A có thể tồn tại độc lập. Quan hệ cộng hợp được biểu diễn bằng một mũi tên gắn
hình thoi rỗng ở đầu hướng về lớp bao hàm.
- Quan hệ gộp (Composition): Một quan hệ gộp biểu diễn một quan hệ kiểu tổng thể-bộ
phận. Lớp A có quan hệ gộp với lớp B nếu lớp A là một phần của lớp B và sự tồn tại của
đối tượng lớp B điều khiển sự tồn tại của đối tượng lớp A. Quan hệ này được biểu diễn
bởi một mũi tên gắn hình thoi đặc ở đầu.
- Quan hệ phụ thuộc (Dependency): Phụ thuộc là mối quan hệ giữa hai lớp đối tượng: một
lớp đối tượng A có tính độc lập và một lớp đối tượng B phụ thuộc vào A; một sự thay đổi
của A sẽ ảnh hưởng đến lớp phụ thuộc B.
- Quan hệ thực thi (Realization): biểu diễn mối quan hệ ngữ nghĩa giữa các thành phần của
biểu đồ lớp, trong đó một thành phần mô tả một công việc dạng hợp đồng và thành phần
còn lại thực hiện hợp đồng đó. Thông thường lớp thực hiện hợp đồng có thể là các giao
diện.
26

## Trang 28

Chương 1: Quy trình và vòng đời phát triển phần mềm
Bảng 1.4 tổng kết các phần tử mô hình UML được sử dụng trong mô hình lớp, ý nghĩa và ký
hiệu tương ứng trong các biểu đồ.
Phần tử mô Ý nghĩa Cách biểu diễn Ký hiệu trong biểu đồ
hình
Lớp (class) Biểu diễn tên lớp, Một hình chữ Tên lớp
các thuộc tính và nhật gồm 3 phần
Các thuộc tính
phương thức của tách biệt.
lớp đó.
Các phương thức
Quan hệ kiểu Biểu diễn quan hệ Một đường kẻ
kết hợp Tên giữa hai lớp độc liền nét (có tên
lập, có liên quan xác định) nối
đến nhau. giữa hai lớp.
Quan hệ gộp Biểu diễn quan hệ Đường kẻ liền
kiểu bộ phận – nét có hình thoi ở
tổng thể. đầu.
Quan hệ khái Lớp này thừa Mũi tên tam giác.
quát hoá (kế hưởng các thuộc
thừa) tính - phương thức
của lớp kia
Quan hệ phụ Các lớp phụ thuộc Mũi tên đứt nét.
thuộc. lẫn nhau trong hoạt
động của hệ thống.
Bảng 1.4: Tóm tắt các phần tử mô hình UML trong biểu đồ lớp
c. Biểu đồ trạng thái
Ý nghĩa
Biểu đồ trạng thái được sử dụng để biểu diễn các trạng thái và sự chuyển tiếp giữa các trạng thái
của các đối tượng trong một lớp xác định. Thông thường, mỗi lớp sẽ có một biểu đồ trạng thái
(trừ lớp trừu tượng là lớp không có đối tượng). Biểu đồ trạng thái được biểu diễn dưới dạng máy
trạng thái hữu hạn với các trạng thái và sự chuyển tiếp giữa các trạng thái đó. Có hai dạng biểu
đồ trạng thái:
• Biểu đồ trạng thái cho một use case: mô tả các trạng thái và chuyển tiếp trạng thái của
một đối tượng thuộc một lớp nào đó trong hoạt động của một use case cụ thể.
27

## Trang 29

Chương 1: Quy trình và vòng đời phát triển phần mềm
• Biểu đồ trạng thái hệ thống mô tả tất cả các trạng thái của một đối tượng trong toàn bộ
hoạt động của cả hệ thống.
Tập ký hiệu UML cho biểu đồ trạng thái
Các thành phần trong một biểu đồ trạng thái bao gồm:
• Trạng thái (state). Bên trong các trạng thái có thể miêu tả các biến trạng thái hoặc các
hành động (action) tương ứng với trạng thái đó.
• Trạng thái con (substate): là một trạng thái chứa bên trong một trạng thái khác. Trạng
thái có nhiều trạng thái con gọi là trạng thái tổ hợp.
• Trạng thái khởi đầu (initial state): trạng thái đầu tiên khi kích hoạt đối tượng.
• Trạng thái kết thúc (final state): kết thúc vòng đời đối tượng.
• Các chuyển tiếp (transition): biểu diễn các chuyển đổi giữa các trạng thái.
• Sự kiện (event): sự kiện tác động gây ra sự chuyển đổi trạng thái. Mỗi sự kiện được đi
kèm với các điều kiện (guard) và các hành động (action).
Trong biểu đồ trạng thái của UML, một số loại sự kiện sau đây sẽ được xác định:
• Sự kiện gọi (call event): Yêu cầu thực hiện một hành động (một phương thức)
• Sự kiện tín hiệu (signal event): Gửi thông điệp (chứa các giá trị thuộc tính tham số liên
quan) giữa các trạng thái.
• Sự kiện thời gian (time event): Biểu diễn quá trình chuyển tiếp theo thời gian, thường kèm
theo từ mô tả thời gian cụ thể.
Các phần tử mô hình UML và ký hiệu tương ứng cho biểu đồ trạng thái được tổng kết như trong
Bảng 1.5.
Phần tử Ý nghĩa Biểu diễn Ký hiệu trong biểu đồ
mô hình
Trạng thái Biểu diễn một trạng Hình chữ nhật vòng
thái của đối tượng ở góc, gồm 3 phần:
trong vòng đời của tên, các biến, và các
đối tượng đó. hoạt động.
Trạng thái Khởi đầu vòng đời Hình tròn đặc
khởi đầu của đối tượng.
Trạng thái Kết thúc vòng đời Hai hình tròn lồng
kết thúc của đối tượng. nhau
28

![Trang 29 - img_p029_01.jpg|359x100](images/img_p029_01.jpg)

## Trang 30

Chương 1: Quy trình và vòng đời phát triển phần mềm
Chuyển Chuyển từ trạng thái Mũi tên liền nét với
tiếp Tên_chuyểnnà_yti ếspang trạng thái tên gọi là biểu diễn
(transition) khác của chuyển tiếp đó.
Bảng 1.5: Các phần tử mô hình UML trong biểu đồ trạng thái
d. Biểu đồ tương tác dạng tuần tự
Các biểu đồ tương tác biểu diễn mối liên hệ giữa các đối tượng trong hệ thống và giữa các đối
tượng với các tác nhân bên ngoài. Có hai loại biểu đồ tương tác: Biểu đồ tuần tự và biểu đồ cộng
tác.
Ý nghĩa
Biểu đồ tuần tự: Biểu diễn mối quan hệ giữa các đối tượng, giữa các đối tượng và tác nhân theo
thứ tự thời gian. Biểu đồ tuần tự nhấn mạnh thứ tự thực hiện của các tương tác.
Tập ký hiệu UML cho biểu đồ tuần tự
Các thành phần cơ bản của một biểu đồ tuần tự là:
• Các đối tượng (object): được biểu diễn bởi các hình chữ nhật, bên trong là tên của đối
tượng. Cách viết chung của đối tượng là: tên đối tượng: tên lớp. Nếu chỉ viết: tên_lớp thì
có nghĩa là bất cứ đối tượng nào của lớp tương ứng đó. Trong biểu đồ tuần tự, không phải
các đối tượng đều xuất hiện ở trên cùng của biểu đồ mà chúng chỉ xuất hiện (về mặt thời
gian) khi thực sự tham gia vào tương tác.
• Các message: được biểu diễn bằng các mũi tên hướng từ đối tượng gửi sang đối tượng
nhận. Tên các message có thể biểu diễn dưới dạng phi hình thức (như các thông tin trong
kịch bản) hoặc dưới dạng hình thức (với dạng giống như các phương thức). Biểu đồ tuần
tự cho phép có các message từ một đối tượng tới chính bản thân nó.
• Trong biểu đồ tuần tự có thể có nhiều loại message khác nhau tuỳ theo mục đích sử dụng
và tác động của message đến đối tượng. Các dạng message được tổng kết trong Bảng 1.6
dưới đây:
ST Loại message Mô tả Biểu diễn
T
1 Gọi (call) Mô tả một lời gọi từ đối
Method()
tượng này đến đối tượng kia.
2 Trả về (return) Trả về giá trị ứng với lời gọi
Giá trị trả về
29

## Trang 31

Chương 1: Quy trình và vòng đời phát triển phần mềm
3 Gửi (send) Gửi một tín hiệu tới một đối
Send()
tượng
4 Tạo (create) Tạo một đối tượng
<<create>>
5 Huỷ (destroy) Huỷ một đối tượng
<<destroy>>
Bảng 1.6: Các dạng message trong biểu đồ tuần tự
• Đường lifeline: là một đường kẻ nối dài phía dưới đối tượng, mô tả quá trình của đối
tượng trong tương tác thuộc biểu đồ.
• Chú thích: biểu đồ tuần tự cũng có thể có chú thích để người đọc dễ dàng hiểu được nội
dung của biểu đồ đó.
e. Biểu đồ tương tác dạng cộng tác
Ý nghĩa
Biểu đồ cộng tác: Là biểu đồ tương tác biểu diễn mối quan hệ giữa các đối tượng; giữa các đối
tượng và tác nhân nhấn mạnh đến vai trò của các đối tượng trong tương tác.
Biểu đồ cộng tác cũng có các messgage với nội dung tương tự như trong biểu đồ tuần tự.
Tuy nhiên, các đối tượng được đặt một cách tự do trong không gian của biểu đồ và không có
đường life line cho mỗi đối tượng. Các message được đánh số thể hiện thứ tự thời gian.
Tập ký hiệu UML cho biểu đồ cộng tác
Các thành phần cơ bản của một biểu đồ cộng tác là:
• Các đối tượng: được biểu diễn bởi các hình chữ nhật, bên trong là tên của đối tượng.
Cách viết chung của đối tượng là: tên đối tượng: tên lớp. Trong biểu đồ cộng tác, các đối
tượng tham gia tương tác luôn xuất hiện tại một vị trí xác định.
• Các liên kết: giữa hai đối tượng có tương tác sẽ có một liên kết nối 2 đối tượng đó. Liên
kết này không có chiều.
• Các message: được biểu diễn bằng các mũi tên hướng từ đối tượng gửi sang đối tượng
nhận bên cạnh liên kết giữa 2 đối tượng đó. Trong biểu đồ cộng tác, các message được
đánh số thứ tự theo thứ tự xuất hiện trong kịch bản mô tả use case tương ứng.
f. Biểu đồ hoạt động
Ý nghĩa
30

## Trang 32

Chương 1: Quy trình và vòng đời phát triển phần mềm
Biểu đồ hoạt động biểu diễn các hoạt động và sự đồng bộ, chuyển tiếp các hoạt động của hệ
thống trong một lớp hoặc kết hợp giữa các lớp với nhau trong một chức năng cụ thể.
Biểu đồ hoạt động có thể được sử dụng cho nhiều mục đích khác nhau, ví dụ như:
• Để xác định các hành động phải thực hiện trong phạm vi một phương thức.
• Để xác định công việc cụ thể của một đối tượng.
• Để chỉ ra một nhóm hành động liên quan của các đối tượng được thực hiện như thế nào và
chúng sẽ ảnh hưởng đến những đối tượng nằm xung quanh.
Tập ký hiệu UML
Các phần tử mô hình UML cho biểu đồ hoạt động bao gồm:
• Hoạt động (Activity): là một quy trình được định nghĩa rõ ràng, có thể được thực hiện bởi
một hàm hoặc một nhóm đối tượng. Hoạt động được thể hiện bằng hình chữ nhật tròn
cạnh.
• Thanh đồng bộ hóa (Synchronisation bar): cho phép ta mở ra hoặc là đóng lại các nhánh
chạy song song trong tiến trình.
• Điều kiện (Guard Condition): các biểu thức logic có giá trị hoặc đúng hoặc sai. Điều kiện
được thể hiện trong ngoặc vuông, ví dụ: [Customer existing].
• Các luồng (swimlane): Mỗi biểu đồ động có thể biểu diễn sự phối hợp hoạt động trong
nhiều lớp khác nhau. Khi đó mỗi lớp được phân tách bởi một luồng (swimlane) riêng biệt.
Các luồng này được biểu diễn đơn giản là các ô khác nhau trong biểu đồ.
Các ký hiệu UML cho biểu đồ hoạt động được tổng kết trong Bảng sau:
Phần tử mô hình Ý nghĩa Ký hiệu trong biểu đồ
Hoạt động Mô tả một hoạt động gồm tên
hoạt động và đặc tả của nó. NewActivity
Trạng thái khởi đầu
Trạng thái kết thúc
Thanh đồng bộ Mô tả thanh đồng bộ nằm ngang
ngang
31

## Trang 33

Chương 1: Quy trình và vòng đời phát triển phần mềm
Thanh đồng bộ hoá Mô tả thanh đồng bộ theo chiều
dọc thẳng đứng
Chuyển tiếp
Quyết định Mô tả một lựa chọn điều kiện.
Các luồng Phân tách các lớp đối tượng khác Phân cách nhau bởi một
(swimlane) nhau tồn tại trong biểu đồ hoạt đường kẻ dọc từ trên
động xuống dưới biểu đồ
Bảng 1.7: Các phần tử của biểu đồ hoạt động
g. Biểu đồ thành phần
Ý nghĩa
Biểu đồ thành phần được sử dụng để biểu diễn các thành phần phần mềm cấu thành nên hệ thống.
Một hệ phần mềm có thể được xây dựng từ đầu bằng cách sử dụng mô hình lớp như đã trình bày
trong các phần trước của tài liệu, hoặc cũng có thể được tạo nên từ các thành phần sẵn có.
Mỗi thành phần có thể coi như một phần mềm nhỏ hơn, cung cấp một khối dạng hộp đen
trong quá trình xây dựng phần mềm lớn. Nói cách khác, các thành phần là các gói được xây dựng
cho quá trình triển khai hệ thống. Các thành phần có thể là các gói ở mức cao như JavaBean, các
gói thư viện liên kết động dll, hoặc các phần mềm nhỏ được tạo ra từ các thành phần nhỏ hơn như
các lớp và các thư viện chức năng.
Tập ký hiệu UML
Tập ký hiệu UML cho biểu đồ thành phần được tổng kết trong bảng sau:
Phần tử mô Ý nghĩa Ký hiệu trong biểu đồ
hình
32

## Trang 34

Chương 1: Quy trình và vòng đời phát triển phần mềm
Thành phần Mô tả một thành phần của biểu đồ, mỗi
Component
thành phần có thể chứa nhiều lớp hoặc
nhiều chương trình con.
Giao tiếp Mô tả giao tiếp gắn với mỗi thành
phần. Các thành phần trao đổi thông tin
qua các giao tiếp.
Mối quan hệ Mối quan hệ giữa các thành phần (nếu
phụ thuộc giữa có).
các thành
phần
Gói (package) Được sử dụng để nhóm một số thành
phần lại với nhau. NewPackage
Bảng 1.8: Các ký hiệu của biểu đồ thành phần
h. Biểu đồ triển khai hệ thống
Ý nghĩa
Biểu đồ triển khai biểu diễn kiến trúc cài đặt và triển khai hệ thống dưới dạng các nodes và các
mối quan hệ giữa các node đó. Thông thường, các nodes được kết nối với nhau thông qua các liên
kết truyền thông như các kết nối mạng, liên kết TCP-IP, microwave… và được đánh số theo thứ
tự thời gian tương tự như trong biểu đồ cộng tác.
Tập ký hiệu UML cho biểu đồ triển khai
Tập ký hiệu UML cho biểu đồ triển khai hệ thống được biểu diễn trong Bảng sau:
Phần tử mô hình Ý nghĩa Ký hiệu trong biểu đồ
Các nodes (hay Biểu diễn các thành phần không có bộ
Device
các thiết bị) vi xử lý trong biểu đồ triển khai hệ
thống
33

## Trang 35

Chương 1: Quy trình và vòng đời phát triển phần mềm
Các bộ xử lý Biểu diễn các thành phần có bộ vi xử
Processor
lý trong biểu đồ triển khai hệ thống
Các liên kết Nối các thành phần của biểu đồ triển
truyền thông khai hệ thống. Thường mô tả một giao
thức truyền thông cụ thể.
Bảng 1.9: Các ký hiệu của biểu đồ triển khai hệ thống
1.4 CÂU HỎI ÔN TẬP
34
