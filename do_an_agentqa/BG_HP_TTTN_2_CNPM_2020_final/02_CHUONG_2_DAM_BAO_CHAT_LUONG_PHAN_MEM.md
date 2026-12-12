# CHƯƠNG 2: ĐẢM BẢO CHẤT LƯỢNG PHẦN MỀM

> Trích từ: `D:\WORK\PTTK\TÀI LIỆU MÔN HỌC\BG HP TTTN 2 CNPM 2020 final.pdf` (trang 36-56) | Chuyển đổi: 2026-09-13 | Ảnh trong `images/`
> File mục lục: [00_INDEX.md](00_INDEX.md)

## Mục lục chương

- 2.1 TỔNG QUAN VỀ ĐẢM BẢO CHẤT LƯỢNG PHẦN MỀM (trang 36)
  - 2.1.1 Một số khái niệm (trang 36)
  - 2.1.2 Các tiêu chí chất lượng (trang 37)
- 2.2 CÁC HOẠT ĐỘNG ĐẢM BẢO CHẤT LƯỢNG PHẦN MỀM (trang 42)
  - 2.2.1. Đảm bảo chất lượng đặc tả (trang 42)
  - 2.2.2. Đảm bảo chất lượng phân tích thiết kế (trang 43)
  - 2.2.3. Đảm bảo chất lượng phát triển phần mềm (lập trình) (trang 44)
  - 2.2.4. Kiểm thử phần mềm (trang 45)
- 2.3. CÁC KỸ THUẬT RÀ SOÁT (trang 47)
  - 2.3.1. Mục tiêu của rà soát (trang 47)
  - 2.3.2. Các hình thức rà soát (trang 47)
- 2.4. CÁC KỸ THUẬT KIỂM THỬ (trang 53)
  - 2.4.1 Kỹ thuật kiểm thử hộp đen (trang 53)
  - 2.4.2 Kỹ thuật kiểm thử hộp trắng (trang 55)
- 2.5 CÂU HỎI ÔN TẬP (trang 56)

## Trang 36

Chương 2: Đảm bảo chất lượng phần mềm
CHƯƠNG 2: ĐẢM BẢO CHẤT LƯỢNG PHẦN MỀM
2.1 TỔNG QUAN VỀ ĐẢM BẢO CHẤT LƯỢNG PHẦN MỀM
2.1.1 Một số khái niệm
Khái niệm đảm bảo chất lượng phần mềm được định nghĩa như sau :
Đảm bảo chất lượng phần mềm là một tập các hoạt động đã được lập kế hoạch và có hệ
thống, cần thiết để cung cấp đầy đủ sự tin cậy vào quy trình phát triển phần mềm hay quy trình
bảo trì phần mềm của sản phẩm hệ thống phần mềm phù hợp với các yêu cầu chức năng kỹ thuật
cũng như với các yêu cầu quản lý mà giữ cho lịch biểu và hoạt động trong phạm vi ngân sách.
Mục tiêu đảm bảo chất lượng phần mềm
Những mục tiêu đảm bảo chất lượng phần mềm tương ứng với giai đoạn phát triển và bảo trì
được xác định cụ thể như sau :
- Phát triển phần mềm (hướng tiến trình)
1. Đảm bảo một mức độ chấp nhận được rằng phần mềm sẽ thực hiện được các yêu cầu
chức năng.
2. Đảm bảo một mức đọ cấp nhận được rằng phần mềm sẽ đáp ứng được các yêu cầu về
lịch biểu và ngân sách
3. Thiết lập và quản lý các hoạt động để cải thiện và nâng cao hiệu quả của phát triển
phần mềm và các hoạt động SQA.
- Bảo trì phần mềm (hướng sản phẩm)
1. Đảm bảo một mức độ chấp nhận được rằng các hoạt động bảo trì phần mềm sẽ đáp ứng
được các yêu cầu chức năng.
2. Đảm bảo một mức đọ cấp nhận được rằng các hoạt động bảo trì phần mềm sẽ đáp ứng
được các yêu cầu về lịch biểu và ngân sách
3. Thiết lập và quản lý các hoạt động để cải thiện và nâng cao hiệu quả của bảo trì phần
mềm.
Xác minh, thẩm định và đánh giá chất lượng
Ba khía cạnh đảm bảo chất lượng của sản phẩm phần mềm gồm Verification, Validation, và
Qualification.
35

## Trang 37

Chương 2: Đảm bảo chất lượng phần mềm
•Verification: quá trình đánh giá một hệ thống hay một thành phần để xác định xem những
sản phẩm của một pha phát triển xác định có thỏa mãn những điểu kiện được đặt gia khi
bắt đầu pha đó hay không.
•Validation: quá trình đánh giá một hệ thống hay một thành phần trong suốt hoặc khi kết
thúc quá trình phát triển để xác định xem nó có thỏa mãn những yêu cầu đã đặc tả hay
không.
•Qualification: quá trình xác định một hệ thống hoặc một thành phần có phù hợp với việc
sử dụng hay không.
Theo những định nghĩa của IEEE, verification kiểm tra tính nhất quán của sản phẩm đang phát
triển với những sản phẩm đã được phát triển ở pha trước. Khi thực hiện, người thẩm tra đi sau
quy trình phát triền và giả sử rằng tất cả những pha phát triển đằng trước đã được hoàn thành một
cách chính xác hoặc là như kế hoặc gốc hoặc là sau khi đã sửa chữa những sai sót được phát hiện.
Validation miêu tả sự quan tâm của khách hàng, bằng cách thẩm tra những yêu cầu gốc của họ.
Qualification tập trung vào những khía cạnh hoạt động, ở đó việc bảo trì là vấn đề chính. Một
thành phần phần mềm đã được phát triển và tài liệu hóa theo những chuẩn, kiểu, và cấu trúc
chuyên nghiệp sẽ dễ dàng để bảo trì hơn những thành phần có code lạ.
Người lên kế hoạch cần phải xác định xem những khía cạnh nào nên được sát hạnh trong mỗi
hoạt động đảm bảo chất lượng phần mềm.
Xác minh thường là hoạt động có tính kỹ thuật cao hơn, sử dụng những tri thức về các yêu cầu,
đặc tả phần mềm. Xác nhận thường phụ thuộc vào tri thức về lĩnh vực tương ứng. Cụ thể là, tri
thức về ứng dụng của phần mềm được viết. Ví dụ, xác nhận của phần mềm về máy bay yêu cầu
tri thức từ kỹ sư hàng không và phi công.
Cụm từ IV & V - independent verification and validation- nghĩa là xác nhận và xác minh độc
lập. IV & V yêu cầu việc đánh giá phải được thực hiện bởi người không phải là lập trình viên.
Một số trường hợp đội IV & V thuộc dự án, hoặc thuộc cùng công ty, cũng có thể thuộc một tổ
chức độc lập. Vì sự độc lập của IV & V, tiến trình thường chưa bắt đầu cho tới khi dự án kết thúc
và thường được thực hiện bởi chuyên gia trong lĩnh vực hơn là người phát triển phần mềm.
2.1.2 Các tiêu chí chất lượng
Đã có nhiều tác giả nghiên cứu về các tiêu chí chất lượng phần mềm từ các yêu cầu. Theo thời
gian có thể quan niệm về việc đảm bảo chất lượng phần mềm có phần thay đổi, tuy nhiên mô
hình các yếu tố đảm bảo chất lượng phần mềm của McCall ra đời vào những năm 70 của thế kỷ
trước vẫn còn được nhiều người nhắc đến như là cơ sở tham chiếu các yêu cầu phần mềm. Sau
McCall cũng có một số mô hình được quan tâm như mô hình do Evans, Marciniak do hay mô
hình của Deutsch và Willis, tuy nhiên những mô hình này chỉ bổ sung hay sửa đổi một vài yếu tố
chất lượng. Theo McCall, các yếu tố chất lượng phần mềm được chia làm ba loại :
36

## Trang 38

Chương 2: Đảm bảo chất lượng phần mềm
- Các yếu tố hoạt động của sản phẩm bao gồm tính chính xác, tin cậy, hiệu quả, tính toàn
vẹn, sử dụng được
- Các yếu tố rà soát bao gồm tính bảo trì, linh hoạt, có thể test được
- Các yếu tố chuyển giao bao gồm tính khả chuyển, có khả năng sử dụng lại, có khả năng
giao tác.
Hình 2.1: Cây mô hình tiêu chí chất lượng phần mềm theo MCCall
Chi tiết các thuộc tính được phân tích như sau :
(1) Các yếu tố vận hành sản phẩm : Sự chính xác, độ tin cậy, tính hiệu quả, tính toàn vẹn
và khả năng sử dụng được :
• Sự chính xác : Các yêu cầu về độ chính xác được xác định trong một danh sách các đầu
ra cần thiết của hệ thống phần mềm, như màn hình hiển thị truy vấn số dư của khách hàng
37

![Trang 38 - img_p038_01.png|1079x1125](images/img_p038_01.png)

## Trang 39

Chương 2: Đảm bảo chất lượng phần mềm
trong một hệ thống thông tin kế toán bán hàng…Các đặc tả đầu ra thường là đa chiều, một
số chiều thông dụng là :
o Nhiệm vụ đầu ra (ví dụ : bản in hóa đơn bán hàng, hay đèn báo động đỏ khi nhiệt
độ tăng lên trên 250 độ F)
o Độ chính xác yêu cầu của các đầu ra này; chúng có thể bị ảnh hưởng bất lợi bởi
các tính toán không chính xác hay các dữ liệu không chính xác.
o Tính đầy đủ của thông tin đầu ra; chúng có thể bị ảnh hưởng bất lợi bởi dữ liệu
không đầy đủ.
o Up-to-dateness của thông tin (xác định bằng thời gian giữa sự kiện và việc xem
xét hệ thống phần mềm.
o Độ sẵn sàng của thông tin (thời gian đáp ứng : được định nghĩa là thời gian cần
thiết để có được các thông tin yêu cầu)
o Các chuẩn cho việc code và viết tài liệu cho hệ thống phần mềm.
• Độ tin cậy : Các yêu cầu về độ tin cậy giải quyết các lỗi để cung cấp dịch vụ. Chúng xác
định tỷ lệ lỗi hệ thống phần mềm tối đa cho phép, các lỗi này có thể là lỗi toàn bộ hệ
thống hoặc một hay nhiều chức năng riêng biệt của nó.
• Tính hiệu quả : Các yêu cầu về tính hiệu quả giải quyết vấn đề về các tài nguyên phần
cứng cần thiết để thực hiện tất cả các chức năng của hệ thống phần mềm với sự phù hợp
của tất cả các yêu cầu khác. Các tài nguyên phần cứng chính được xem xét ở đây là khả
năng xử lý của máy tính (được đo bằng MIPS – triệu lệnh/giây; MHz – triệu chu
kỳ/giây…); khả năng lưu trữ dữ liệu (dung lượng bộ nhớ, dung lượng đĩa – được đo bằng
MBs, GBs, TBs…) và khả năng truyền dữ liệu (thường được đo bằng MBPS, GBPS ).
Các yêu cầu này có thể bao gồm cả các giá trị tối đa tài nguyên phần cứng được sử dụng
trong hệ thống phần mềm. Một yêu cầu khác về tính hiệu quả đó là thời gian giữa các lần
phải sạc điện đối với các hệ thống nằm trên các máy tính xách tay hay các thiết bị di
động.
• Tính toàn vẹn: Các yêu cầu về tính toàn vẹn giải quyết các vấn đề về bảo mật hệ thống
phần mềm, các yêu cầu này để ngăn chặn sự truy cập trái phép, để phân biệt giữa phần
lớn nhân viên chỉ được phép xem thông tin với một nhóm hạn chế những người được
phép thêm và thay đổi dữ liệu…
• Tính khả dụng: Các yêu cầu về khả năng sử dụng được sẽ đưa ra phạm vi của tài
nguyên nhân lực cần thiết để đào tạo một nhân viên mới và để vận hành hệ thống phần
mềm.
(2) Các yếu tố về rà soát sản phẩm : bảo trì được, linh động và kiểm tra được :
38

## Trang 40

Chương 2: Đảm bảo chất lượng phần mềm
• Khả năng bảo trì được : Các yêu cầu về khả năng bảo trì được sẽ xác định người dùng
và nhân viên bảo trì phải nỗ lực thế nào để xác định được nguyên nhân của các lỗi phần
mềm, để sửa lỗi và để xác nhận việc sửa lỗi thành công. Các yêu cầu của yếu tố này nói
tới cấu trúc modul của phần mềm, tài liệu chương trình nội bộ và hướng dẫn sử dụng của
lập trình viên…
• Tính linh động : Các yêu cầu về tính linh động cũng bao gồm cả các khả năng và nỗ lực
cần thiết để hỗ trợ các hoạt động bảo trì. Chúng gồm các nguồn lực (man-day) cần thiết
để thích nghi với một gói phần mềm, với các khách hàng trong cùng nghề, với các mức độ
hoạt động khác nhau, với các loại sản phẩm khác nhau…Các yêu cầu về yếu tố này cũng
hỗ trợ các hoạt động bảo trì trở nên hoàn hảo, như thay đối và bổ sung vào phần mềm để
tăng dịch vụ của nó và để thích nghi với các thay đổi trong môi trường thương mại và kỹ
thuật của công ty.
• Khả năng test được : Các yêu cầu về khả năng kiểm tra được nói tới việc kiểm tra sự vận
hành có tốt hay không của các hệ thống thông tin. Các yêu cầu về khả năng kiểm tra được
liên quan tới các tính năng đặc biệt trong chương trình giúp người tester dễ dàng thực hiện
công việc của mình hơn, ví dụ như đưa ra các kết quả trung gian. Các yêu cầu về khả
năng kiểm tra được liên quan tới vận hành phần mềm bao gồm các chuẩn đoán tự động
được thực hiện bởi hệ thống phần mềm trước khi bắt đầu hệ thống, để tìm hiểu xem có
phải tất cả các thành phần của hệ thống phần mềm đều làm việc tốt hay không, và để có
một bản báo cáo về các lỗi đã được phát hiện. Một loại khác của yêu cầu này là việc
check các dự đoán tự động, được các kỹ thuật viên bảo trì sử dụng để phát hiện nguyên
nhân gây lỗi phần mềm.
(3) Các yếu tố về chuyển giao sản phẩm : tính lưu động (khả năng thích nghi với môi
trường), khả năng tái sử dụng và khả năng cộng tác được :
• Tính lưu động : các yêu cầu về tính lưu động nói tới khả năng thích nghi của hệ thống
phần mềm với các môi trường khác, bao gồm phần cứng khác, các hệ điều hành khác…
Các yêu cầu này đòi hỏi các phần mềm cơ bản có thể tiếp tục sử dụng độc lập hoặc đồng
thời trong các trường hợp đa dạng.
• Khả năng tái sử dụng : Các yêu cầu về khả năng tái sử dụng nói tới việc sử dụng các
modul phần mềm trong một dự án mới đang được phát triển mà các modul này ban đầu
được thiết kế cho một dự án khác. Các yêu cầu này cũng cho phép các dự án tương lai có
thể sử dụng một modul đã có hoặc một nhóm các modul hiện đang được phát triển. Tái sử
dụng phần mềm sẽ tiết kiệm tài nguyên phát triển, rút ngắn thời gian phát triển và tạo ra
các moduls chất lượng cao hơn. Chất lượng modul cao hơn là dựa trên giả định rằng hầu
hết các lỗi phần mềm đều được phát hiện bởi các hoạt động đảm bảo chất lượng phần
mềm thực hiện trên phần mềm ban đầu, bởi những người sử dụng phần mềm ban đầu và
trong suốt những lần tái sử dụng trước của nó. Các vấn đề về tái sử dụng phần mềm đã trở
thành một phần trong chuẩn công nghiệp phần mềm (IEEE,1999).
39

## Trang 41

Chương 2: Đảm bảo chất lượng phần mềm
• Khả năng cộng tác : Các yêu cầu về khả năng cộng tác tập trung vào việc tạo ra các giao
diện với các hệ thống phần mềm khác. Các yêu cầu về khả năng cộng tác có thể xác định
tên của phần mềm với giao diện bắt buộc. Chúng cũng có thể xác định cấu trúc đầu ra
được chấp nhận như một tiêu chuẩn trong một ngành công nghiệp cụ thể hoặc một lĩnh
vực ứng dụng.
Các tiêu chí chất lượng ảnh hưởng tới hoạt động đảm bảo chất lượng phần mềm như nào
Những hoạt động đảm bảo chất lượng là hướng quy trình, nói cách khác, có liên kết tới sự
hoàn thành của một pha dự án, sự hoàn tất một mốc dự án, và nhiều hơn nữa. Những hoạt động
đảm bảo chất lượng được tích hợp vào trong kế hoạch phát triển.
Những người lên kế hoặc đảm bảo chất lượng cho một dự án cần xác định:
• Danh sách những hoạt động đảm bảo chất lượng cần thiết cho dự án.
• Với mỗi hoạt động đảm bảo chất lượng:
o Thời gian.
o Loại hoạt động đảm bảo chất lượng áp dụng.
o Người thực hiện hoạt động và tài nguyên yêu cầu.
o Những tài nguyên yêu cầu cho việc khắc phục những nhược sai sót và
những thay đổi.
Cường độ của những hoạt động đảm bảo chất lượng đã được lên kế hoạch được chỉ ra bởi số
những hoạt động yêu cầu. Những yếu tố dự án và nhóm ảnh hưởng tới cường độ như sau:
Yếu tố dự án:
• Độ lớn của dự án.
• Sự phức tạp và khó của kỹ thuật.
• Phạm vi của những thành phần sử dụng lại.
• Hậu quả nếu dự án bị lỗi.
Yếu tố nhóm:
• Trình độ chuyên môn của những thành viên trong nhóm.
• Sự quen thuộc của nhóm với dự án và Kinh nghiệm của nhóm trong lĩnh vực.
• Tính sẵn sàng của những thành viên có thể trợ giúp nhóm.
• Sự hiểu biết giữa những thành viên trong nhóm, hay nói cách khác là số thành
viên mới trong nhóm.
40

## Trang 42

Chương 2: Đảm bảo chất lượng phần mềm
2.2 CÁC HOẠT ĐỘNG ĐẢM BẢO CHẤT LƯỢNG PHẦN MỀM
2.2.1. Đảm bảo chất lượng đặc tả
Chất lượng đặc tả
Đặc tả không có các hoạt động trước nó, và tất cả các hoạt động khác đều theo sau đặc tả. Vì vậy,
nếu đặc tả không tốt thì phân tích, thiết kế cũng sẽ không tốt, và dẫn tới phát triển, bảo trì của 1
phần mềm kém hơn, hoặc thậm chí một phần mềm lỗi, và công sức bỏ ra để đảm bảo chất lượng
thành lãng phí. Vì vậy, điều tối quan trọng là đặc tả phải đầy đủ và được định nghĩa tốt. Đặc tả
thường gồm 6 nội dung sau:
• Chức năng: đặc tả các chức năng nào sẽ được phát triển
• Phi chức năng:
(a) Khả năng chịu tải: đặc tả khả năng chịu tải của hệ thống (ví dụ: 100 người cùng
thao tác)
(b) Intended use: đặc tả yêu cầu hoặc các yêu cầu mà sản phẩm cần thoả mãn.
(c) Tính tin cậy: đặc tả thời gian mà sản phẩm có thể hoạt động tốt trước khi cần
bảo trì và phù hợp với yêu cầu của người dùng.
(d) Tính an toàn: đặc tả ngưỡng an toàn cho con người và đặc tính khi sử dụng phần
mềm
(e) Tính bảo mật: đặc tả các mối đe doạ mà sản phẩm cần chuẩn bị
Làm thế nào để đảm bảo đặc tả là đầy đủ và chính xác? Với đặc tả chức năng, người phân tích
nghiệp vụ, hoặc người phân tích hệ thống có thể đảm đương nhiệm vụ này. Với đặc tả phi chức
năng, cần xây dựng các chuẩn nội bộ hoặc áp dụng các chuẩn chuyên nghiệp.
Đảm bảo chất lượng đặc tả
Trong công nghiệp phần mềm, đặc tả được xem như là đặc tả của người dùng. Nghĩa là, người
dùng cuối coi đây như các yêu cầu của phần mềm mong muốn. Các tình huống sau có thể được
dùng để lấy đặc tả người dùng:
- Người phân tích nghiệp vụ tìm hiểu, viết báo cáo, xây dựng đặc tả. Họ cần:
• Gặp tất cả người dùng cuối để lấy các yêu cầu và lưu ý của họ
• Gặp tất cả người đứng đầu các bộ phận để lấy yêu cầu và lưu ý của họ
• Gặp người quản lý để lấy yêu cầu và lưu ý của họ
• Tổng hợp các yêu cầu và trình bày để người dùng cuối, người đứng đầu các bộ phận
và người quản lý phản hồi, nhận xét
• Chỉnh sửa theo phản hồi, nhận xét và xây dựng bản đặc tả chuẩn
- Có sẵn một bản yêu cầu người dùng như một phần của bản đề xuất
- Yêu cầu tham khảo một sản phẩm tương tự và cung cấp các tuỳ chỉnh riêng cho khách
hàng.
Căn cứ vào các tình huống trên, khi một đặc tả đã sẵn sàng, các hoạt động đảm bảo chất
lượng sẽ được thực hiện. Nhiệm vụ của bước đảm bảo chất lượng trong giai đoạn này là
41

## Trang 43

Chương 2: Đảm bảo chất lượng phần mềm
đảm bảo các đặc tả đã đầy đủ và phủ hết cả các yêu cầu chức năng và yêu cầu phi chức
năng.
Các công cụ có thể sử dụng để đảm bảo chất lượng cho đặc tả là:
- Tài liệu quy trình: chi tiết phương pháp để lấy, phát triển, phân tích và tổng hợp đặc tả
- Các chuẩn (standard), hướng dẫn (guideline), các biểu mẫu (template): xác định tập tối
thiểu các đặc tả cần phải xây dựng
- Danh sách kiểm tra (checklist): giúp phân tích để đảm bảo tính đầy đủ của đặc tả
Sử dụng các công cụ này, người phân tích có thể phát triển đặc tả đầy đủ và rõ ràng để sẵn sàng
cho hoạt động tiếp theo (phân tích, thiết kế) và đảm bảo chất lượng cho đặc tả.
Các công cụ cũng có thể được dùng để đảm bảo chất lượng đặc tả là rà soát chính thức và rà soát
ngang hàng.
2.2.2. Đảm bảo chất lượng phân tích thiết kế
Chất lượng phân tích, thiết kế
Nếu phân tích, thiết kế không tốt, sản phẩm sẽ lỗi thậm chí cả khi đặc tả được làm tốt. Phân tích
gồm xác định kiến trúc, chức năng, …, cách tiếp cận cho các yêu cầu về tính linh hoạt, tính di
động, tính bảo trì được,… Thiết kế gồm thiết kế cơ sở dữ liệu, thiết kế giao diện, báo cáo… Phân
tích, thiết kế gồm các thành phần sau:
1. Thiết kế chức năng
2. Kiến trúc phần mềm
3. Điều hướng (navigation)
4. Thiết kế cơ sở dữ liệu
5. Nền tảng phát triển
6. Nền tảng triển khai
7. Thiết kế giao diện người dùng
8. Thiết kế báo cáo
9. Bảo mật
10.Khả năng chịu lỗi
11.Khả năng chịu tải
12.Tính tin cậy
13.Tính bảo trì được
14.Tính hiệu quả và tính đồng thời
15.Kết nối
16.Đặc tả chương trình
17.Thiết kế kiểm thử
Ta cần người thiết kế có trình độ để đảm bảo thiết kế đúng đã được chọn và triển khai. Các chuẩn
thiết kế phần mềm là cần thiết, có thể là được xây dựng nội bộ, hoặc lấy từ một tổ chức chuyên
nghiệp. Các chuẩn này hỗ trợ người thiết kế để đạt được bản thiết kế tốt nhất có thể.
42

## Trang 44

Chương 2: Đảm bảo chất lượng phần mềm
Thông thường, đầu pha phân tích cần lựa chọn cách thức thiết kế và quyết định các yếu tố chung
như số lượng tầng, nền tảng kỹ thuật sử dụng, kết nối trong phần mềm… Bằng cách này, người
thiết kế có thể đưa ra giải pháp tốt nhất có thể cho dự án. Một bản mẫu thiết kế có thể được xây
dựng và đánh giá.
Ở cuối pha phân tích, cần bước đánh giá dựa trên các chuẩn sẵn có để đảm bảo phân tích đạt yêu
cầu của dự án. Bản phân tích cần được rà soát ngang hàng, rà soát từ chuyên gia, từ nhà quản lý
trước khi chuyển sang thiết kế chi tiết.
Đảm bảo chất lượng phân tích, thiết kế
Pha phân tích, thiết kế nhận đầu vào là sản phẩm của pha đặc tả, từ đó xây dựng tài liệu phân tích
thiết kế. Tài liệu này sẽ được lập trình viên sử dụng để lập trình ra phần mềm đặt yêu cầu.
Phân tích – còn gọi là thiết kế mức cao: đặc tả chức năng phần mềm, đặc tả yêu cầu phần mềm,
kiến trúc phần mềm. Ở bước này, kiến trúc tổng thể của phần mềm, bao gồm số tầng, số module,
cách tiếp cận để đạt được chức năng, thiết kế cơ sở dữ liệu, tính tin cậy, tính bảo mật, … sẽ được
xác định và tài liệu hoá. Tài liệu này được sử dụng cho pha thiết kế chi tiết.
Thiết kế - còn gọi là thiết kế chi tiết: chi tiết của từng đơn vị chương trình, màn hình, báo cáo,
bảng,… được xây dựng và lâp trình viên có thể sử dụng nó để lâp trình cho phần mềm.
Các công cụ để đảm bảo chất lượng phân tích, thiết kế gồm:
- Tài liệu quy trình: chi tiết phương thức để thiết kế được xem xét, tiêu chí để lựa chọn
các giải pháp cho dự án, cho pha phân tích
- Chuẩn, hướng dẫn, các biểu mẫu: xác định kiến trúc cùng với ưu, nhược của nó, phương
thức để có danh sách các lựa chọn thay thế,…
- Danh sách kiểm tra (Checklist): giúp người thiết kế đảm bảo thiết kế là đầy đủ và chính
xác
2.2.3. Đảm bảo chất lượng phát triển phần mềm (lâp trình)
Chất lượng lập trình
Thông thường, pha phát triển thường có các hoạt động sau:
- Tạo cơ sở dữ liệu và các bảng (table)
- Phát triển các thư viện kết nối động cho các hoạt động chung
- Phát triển giao diện
- Phát triển báo cáo
- Phát triển kế hoạch test đơn vị
- Phát triển các thành phần với các khía cạnh khác như bảo mật, tính hiệu quả, khả năng
chịu lỗi,..
Chất lượng phát triển tốt đạt được bằng cách cung cấp hướng dẫn lập trình cho ngôn ngôn
ngữ sử dụng. Hướng dẫn này cần chứa cách đặt tên, cấu trúc code, cách lập trình hiệu quả,
cách ngăn ngừa lỗi và giúp lập trình viên viết code đáng tin cậy và không mắc lỗi. Tất
nhiên, cần có các lập trình viên tốt.
43

## Trang 45

Chương 2: Đảm bảo chất lượng phần mềm
Đảm bảo chất lượng lập trình
Phát triển là bước xây dựng phần mềm tuân theo đặc tả. Trong pha này, mã nguồn được xây dựng
và kết nối với các thư viện có sẵn, để hoàn thành các yêu cầu lập trình cho sản phẩm. Mã nguồn
sẽ được dịch sang chương trình chạy được trên các phần cứng đã xác định trước. Đây cũng là
bước cơ sở dữ liệu được xây dựng, từ đó dữ liệu có thể được nạp và sử dụng trong phần mềm.
Làm thế nào để đảm bảo chất lượng pha phát triển? Ta có thể sử dụng các chuẩn nội bộ sẵn có về
chất lượng code, cũng như các hướng dẫn lập trình cho ngôn ngữ lựa chọn. Ngoài ra, những thay
đổi không được kiểm soát có thể dẫn tới lỗi. Vì vậy, quản lý thay đổi và quản lý cấu hình rất quan
trọng trong đảm bảo chất lượng code.
2.2.4. Kiểm thử phần mềm
a. Khái niệm
Có thể định nghĩa một cách dễ hiểu như sau: Kiểm thử phần mềm là quá trình thực thi một hệ
thống phần mềm để xác định xem phần mềm có đúng với đặc tả không và môi trường hoạt động
có đúng yêu cầu không.
Software testing objectives
Các mục tiêu trực tiếp
• Xác định và phát hiện nhiều lỗi nhất có thể trong phần mềm được kiểm thử
• Sau khi sửa chữa các lỗi đã xác định và kiểm tra lại, làm cho phần mềm đã được
kiểm thử đến một mức độ chấp nhận được về chất lượng.
• Thực hiện các yêu cầu kiểm thử cần thiết một cách hiệu quả và có hiệu quả, trong
phạm vi ngân sách và thời gian cho phép.
Các mục tiêu gián tiếp
Biên dịch một bản ghi về các lỗi phần mềm để sử dụng trong công tác phòng chống lỗi
(bằng các hành động khắc phục và ngăn ngừa).
b. Các mức độ kiểm thử
Các mức độ kiểm thử được xây dựng tương ứng với từng pha trong vòng đời phát triển phần
mềm.
44

## Trang 46

Chương 2: Đảm bảo chất lượng phần mềm
Hình 2.2: Các mức độ kiểm thử
Kiểm thử đơn vị là hoạt động kiểm thử nhỏ nhất. Kiểm thử thực hiện trên các hàm hay thành
phần riêng lẻ, cần hiểu biết về thiết kế chương trình và code. Kiểm thử đơn vị được thực hiện
bởi Lập trình viên (không phải kiểm thử viên)
Mục đích: Đảm bảo thông tin được xử lý đúng và có đầu ra chính xác trong mối tương quan giữa
dữ liệu nhập và chức năng của đơn vị.
Kiểm thử tích hợp: nhằm phát hiện lỗi giao tiếp xảy ra giữa các thành phần cũng như lỗi của bản
thân từng thành phần (nếu có). Thành phần có thể là: các module, các ứng dụng riêng lẻ, các
ứng dụng client/server trên một mạng
Kiểm thử hệ thống: là một mức của tiến trình kiểm thử phần mềm khi các module và tích hợp
các module đã được test.
Mục tiêu của kiểm thử hệ thống là để đánh giá phần mềm có tuân thủ theo các yêu cầu đã đưa ra
không, gồm cả yêu cầu chức năng và yêu cầu phi chức năng. Vì vậy, System Test lại gồm nhiều
loại kiểm thử khác nhau, cả kiểm thử chức năng và kiểm thử phi chức năng.
Kiểm thử chấp nhận: là một cấp độ trong tiến trình kiểm thử phần mềm nhằm kiểm thử hệ
thống về khả năng chấp nhận được. Mục tiêu của kiểm thử này là để đánh giá sự tuân thủ của hệ
thống với các yêu cầu nghiệp vụ và thẩm định xem đã có thể chấp nhận để bàn giao chưa. Kiểm
thử chấp nhận được khách hàng thực hiện (hoặc ủy quyền cho một nhóm thứ ba thực hiện).
45

![Trang 46 - img_p046_01.jpg|900x700](images/img_p046_01.jpg)

## Trang 47

Chương 2: Đảm bảo chất lượng phần mềm
2.3. CÁC KỸ THUẬT RÀ SOÁT
2.3.1. Mục tiêu của rà soát
Mục tiêu của rà soát
Định nghĩa
Định nghĩa của IEEE (1990), quá trình rà soát là:
“Một quá trình hoặc một cuộc họp mà trong đó một sản phẩm công việc hoặc một tập các sản
phẩm công việc được đưa ra tới toàn thể cá nhân tham gia vào dự án, các giám đốc, người dùng,
khách hàng và các bên quan tâm đến dự án nhằm lấy ý kiến phê bình và phê chuẩn”
Một số phương pháp dùng để xem xét lại tài liệu:
- Xem xét lại thiết kế hình thức (Formal design reviews)
- Xem xét lại ngang hàng (Peer reviews)
- Ý kiến chuyên gia
Mục tiêu
Mục đích được chia làm 2 loại: mục đích trực tiếp và gián tiếp.
Mục đích trực tiếp:
- Phát hiện lỗi phân tích và thiết kế.
- Xác định các rủi ro mới.
- Xác định sự sai lệch so với mẫu, các kiểu thủ tục và qui ước.
- Để phê chuẩn sản phẩm của phân tích hoặc thiết kế.
Mục đích gián tiếp:
- Nơi họp mặt không chính thức để trao đổi về những kiến thức chuyên môn.
- Ghi lại những lỗi phân tích và thiết kế sẽ hỗ trợ một cơ sở cho những hoạt động sửa chữa
lỗi trong tương lai.
2.3.2. Các hình thức rà soát
a. Rà soát chính thức
Ví dụ một số loại rà soát chính thức :
• DPR – Development Plan Review : Review kế hoạch phát triển
• SRSR – Software Requirement Specification Review : Review đặc tả yêu cầu phần mềm
46

## Trang 48

Chương 2: Đảm bảo chất lượng phần mềm
• PDR – Preliminary Design Review : Review thiết kế sơ bộ
• DBDR- Detailed Design Review : Review thiết kế chi tiết
• TPR – Test Plan Review : Review kế hoạch kiểm thử
• STPR – Software Test Procedure Review : Review thủ tục kiểm thử phần mềm
• VDR- Version Description Review : Review mô tả phiên bản
• OMR- Operator Manual Review : Review vận hành thủ công
• SMR- Support Manual Review :Review trợ giúp thủ công
• TRR- Test Readiness Review : Review sự sẵn sàng kiểm thử
• PRR- Product Release Review : Review bản phát hành sản phẩm
• IPR-Installation Plan Review : Review kế hoạch cài đặt
Các nhân tố ảnh hưởng tới DRs
• Những người tham gia
• Sự chuẩn bị trước
• Phiên DR
• Các hoạt động sau DR được đề xuất
Những người tham gia rà soát thiết kế
Gồm có Review leader và review team.
Review Leader :
• Có kiến thức và kinh nghiệm trong việc phát triển kiểu dự án được review
• Có thâm niên ở mức độ bằng với hoặc cao hơn của project leader
• Có mối quan hệ tốt với project leader và đội dự an
• Có vị trí bên ngoài đội dự án
Review team:
• Phần lớn không thuộc đội dự án
• Kích thước từ 3-5 người
• Đa dạng về kinh nghiệm và phương pháp
Sự chuẩn bị cho một phiên làm việc DR
Được hoàn thành bởi 3 thành viên: review leader, review team và development team..
47

## Trang 49

Chương 2: Đảm bảo chất lượng phần mềm
Chuẩn bị của Review leader
• Bổ nhiệm các thành viên nhóm
• Lập lịch các phiên review
• Phân chia tài liệu thiết kế cho các thành viên của nhóm
Chuẩn bị của Review team
• Xem lại tài liệu thiết kế
• Danh sách bình luận
Chuẩn bị của Development team
• Trình diễn ngắn tài liệu thiết kế
• Checklist các công việc review
Phiên DR
Một cuộc họp phiên DR thông thường gồm có :
1. Trình diễn ngắn gọn về tài liệu thiết kế
2. Các bình luận của các thành viên review team
3. Kiểm tra và xác nhận thảo luận mỗi bình luận
4. Các quyết định về tài liệu thiết kế để xác định tiến trình dự án. Các quyết định có thể có 3
loại :
• Phê duyệt đầy đủ
• Phê duyệt từng phần
• Từ chối phê duyệt
Các hoạt động hậu review
• Báo cáo Review
• Review leader thực hiện sau phiên review
• Bao gồm :
o Tổng kết các thảo luận review
o Quyết định về sự tiếp tục của dự án
o Danh sách các hoạt động cần thiết phải làm
o Tên thành viên chịu trách nhiệm theo sát việc hiệu chỉnh
48

## Trang 50

Chương 2: Đảm bảo chất lượng phần mềm
• Tiến trình theo dõi
o Review leader thực hiện
o Chắc rằng việc hiệu chỉnh được thực hiện đúng đắn
Việc theo dõi cần được ghi lại
b. Rà soát ngang hàng
Mục đích chính của peer review là xác định lỗi và độ lệch dựa vào các chuẩn.
Có hai phương pháp peer reviews:
• xét duyệt (inspection)
• kiểm tra từng bước (walkthrough).
Walkthrough phát hiện sai sót và ghi chú lên tài liệu.
Inspection phát hiện sai sót và kết hợp với nỗ lực để cải tiến.
Những người tham gia vào peer reviews
Một đội peer review tối ưu 3-5 người tham gia.
Tất cả những người tham gia nên là những người cùng địa vị của nhà thiết kế hệ thống phần
mềm.
Một đội peer review đề cử bao gồm:
• Một leader review.
• Một người thực thi (author).
• Các chuyên gia đặc biệt (specialized professionals).
Phân công trách nhiệm trong đội (team assignments)
Hai trong số các thành viên sẽ là:
• một người dẫn chương trình
• một người viết tài liệu trong cuộc thảo luận.
Chuẩn bị cho phiên peer review
• Leader:
o Xác định những đoạn trong tài liệu thiết kế sẽ đuợc review
o Lựa chọn thành viên nhóm
o Lập lịch cho những phiên review
49

## Trang 51

Chương 2: Đảm bảo chất lượng phần mềm
o Đưa tài liệu cho các thành viên trong đội trước phiên review
• Đội peer review: yêu cầu của inspection khá tỉ mỉ, còn walkthrough chỉ yêu cầu đơn giản.
o Inspection: Đọc & liệt kê chú thích của họ
o Walkth-rough : Đọc các đoạn sẽ được review
Phiên peer review
Inspection :
o Presenter đọc một đoạn tài liệu và thêm vào nếu cần thiết.
o Những người liên quan hoặc đưa ra chú thích, hoặc phản ứng với những lời
chú thích trong tài liệu.
Walkthrough:
o Bắt đầu bằng sự trình bày ngắn của author (thường ko phải là presenter) hoặc tổng
quan về dự án và những đoạn thiết kế sẽ được review.
o Ghi lại vị trí, mô tả, kiểu, đặc điểm (sai sót, những phần thiếu, những phần thêm vào)
của mỗi lỗi được chấp nhận.
Quy tắc thời gian: phiên không nên vượt quá 2 giờ, hoặc lập lịch không nhiều hơn 2 ngày.
Tài liệu sau mỗi phiên review:
o Báo cáo những phát hiện trong phiên inspection
o Báo cáo tóm tắt của phiên inspection
Các hoạt động sau peer review (post-peer review activities)
Inspection:
o Nhắc nhở, sửa chữa hiệu quả, làm lại tất cả các lỗi
o Chuyển giao các bản báo cáo inspection tới CAB để phân tích.
Hiệu quả của peer review (the efficency of peer reviews)
Một vài độ đo phổ biến ước lượng hiệu suất của peer review:
o Số giờ trung bình trên một lỗi.
o Mật độ phát hiện thiếu sót (Số thiếu sót trung bình trên một trang tài liệu thiết kế).
o Hiệu năng peer review bên trong.
o Peer review coverage: Là tỉ lệ nhỏ của tài liệu và toàn bộ code đã từng trải qua peer re-
view
c. Ý kiến chuyên gia
50

## Trang 52

Chương 2: Đảm bảo chất lượng phần mềm
Ý kiến của chuyên ra rất hữu ích trong những trường hợp sau:
o Thiếu sự hiểu biết đầy đủ về lĩnh vực nào đó.
o Tạm thời thiếu những người chuyên nghiệp để tham gia vào đội xem xét lại
o Các thành viên chuyên nghiệp cao cấp trong tổ chức không thống nhất được với nhau.
o Trong các tổ chức nhỏ số lượng ứng viên phù hợp cho đội xem xét lại là không đủ.
d. So sánh rà soát chính thức và rà soát ngang hàng
Để rõ hơn những đặc điểm của các phương pháp rà soát có thể tham khảo bảng so sánh giữa ba
phương pháp rà soát sau đây:
Bảng 2.1: So sánh các hình thức rà soát
Formal design
Thuộc tính Inspections Walkthroughs
reviews
Mục đích chính trực Phát hiện lỗi Phát hiện lỗi Phát hiện lỗi
tiếp
Xác định rủi ro mới Xác định sự sai lệch
so với tiêu chuẩn
Phê chuẩn tài liệu
thiết kế
Mục đích chính gián Trao đổi kiến thức Trao đổi kiến thức Trao đổi kiến thức
tiếp
Hỗ trợ hoạt động
sửa chữa
Lãnh đạo việc xem Người đứng đầu kỹ Người điều hành chỉ Người tổ chức
xét lại nghệ phần mềm đạo (ngang hàng)
hoặc là thành viên
cao cấp
Người tham gia Các thành viên cấp Những người ngang Những người ngang
cao và đại diện hàng hàng
khách hàng
Sự tham gia của Có Có Có, thông thường là khi
trưởng dự án bắt đầu xem xét lại
Thành viên chuyên Người thiết kế Người giám sát tiêu
gia trong đội chuẩn
Lập trình viên
- Chuyên gia bảo trì
- Người kiểm thử
- Đại diện người dùng
51

## Trang 53

Chương 2: Đảm bảo chất lượng phần mềm
Quá trình xem xét lại
Họp tổng quan Không Có Có
Sự chuẩn bị của Có – chuẩn bị kỹ Có – chuẩn bị kỹ Có – chuẩn bị tóm lược
những người tham lưỡng lưỡng
gia
Phiên xem xét lại Có Có Có
Bám sát việc sửa Có Có Có
chữa
Cơ sở hạ tầng
Đào tạo chính thức Không Có Không
cho người tham gia
Sử dụng checklist Không Có Không
Lỗi liên quan đế thu Không yêu cầu hình Yêu cầu hình thức Không yêu cầu hình
thập dữ liệu thức thức
Tài liệu hóa việc Báo cáo xem xét lại Báo cáo đánh giá Báo cáo đánh giá phiên
xem xét lại thiết kế hình thức phiên thanh tra walkthrough
Báo cáo tổng kết
phiên thanh tra
2.4. CÁC KỸ THUẬT KIỂM THỬ
2.4.1 Kỹ thuật kiểm thử hộp đen
Khái niệm:
Black-box testing là phương pháp kiểm thử mà không cần biết cài đặt của chương trình. Kiểm
thử hộp đen quan trọng trong công nghiệp
Chúng ta cần có một bản chương trình chạy được và đặc tả.
Test cases được công thức hoá là một cặp. Ví dụ, (input, output mong muốn)
Một số kỹ thuật thiết kế test: phân lớp tương đương, test biên, phân loại, kiểm thử theo cặp…
Kỹ thuật Phân lớp tương đương:
Phân lớp tương đương là một phương pháp kiểm thử hộp đen chia miền đầu vào của chương
trình thành các lớp dữ liệu, từ đó suy dẫn ra các ca kiểm thử. Lớp tương đương biểu thị cho tập
các trạng thái hợp lệ hay không hợp lệ đối với điều kiện vào.
Thiết kế Test-case bằng phân lớp tương đương tiến hành theo 2 bước:
52

## Trang 54

Chương 2: Đảm bảo chất lượng phần mềm
1. Xác định các lớp tương đương.
2. Xác định các ca kiểm thử.
Kỹ thuật Phân tích giá trị biên:
Kinh nghiệm cho thấy các ca kiểm thử mà khảo sát tỷ mỷ các điều kiện biên có tỷ lệ phần trăm
cao hơn các ca kiểm thử khác. Các điều kiện biên là những điều kiện mà các tình huống ngay tại,
trên và dưới các cạnh của các lớp tương đương đầu vào và các lớp tương đương đầu ra. Phân tích
các giá trị biên là phương pháp thiết kế ca kiểm thử bổ sung thêm cho phân lớp tương đương,
nhưng khác với phân lớp tương đương ở 2 khía cạnh:
• Phân tích giá trị biên không lựa chọn phần tử bất kỳ nào trong 1 lớp tương
đương là điển hình, mà nó yêu cầu là 1 hay nhiều phần tử được lựa chọn như
vậy mà mỗi cạnh của lớp tương đương đó chính là đối tượng kiểm tra.
• Ngoài việc chỉ tập trung chú ý vào các trạng thái đầu vào (không gian đầu
vào), các ca kiểm thử cũng nhận được bằng việc xem xét không gian kết quả
(các lớp tương đương đầu ra).
Kỹ thuật Bảng quyết định
• Miêu tả các qui tăc nghiẹp vụ phưc tap mà phần mềm phải thực hiẹn dươi dang dê đoc và
dê kiểm soát
• Ví dụ 1 chưc nang nhỏ cua cong ty bảo hiểm : khuyên mai cho nhưng chu xe nêu ho thỏa
ít nhất 1 trong 2 điều kiẹn: đa lâp gia đình / là sinh viên giỏi. Môi dư liẹu nhâp là 1 giá tri
luân lý, nên bảng quyêt đinh chi cần có 4 cọt, miêu tả 4 luât khác nhau :
Rule 1 Rule 2 Rule 3 Rule 4
Conditions
Married? Yes Yes No No
Good Student? Yes No Yes No
Actions 60 25 50 0
Discount ($)
Từ bảng quyêt đinh chuyển thành bảng các testcase trong đó môi cọt miêu tả 1 luât được chuyển
thành 1 đên n cọt miêu tả các testcase tưong ưng vơi luât đó.
Lược đồ chuyển trạng
• Là 1 công cụ rất hữu ích để đặc tả các yêu cầu phần mềm hoặc để đặc tả bảng thiết kế hệ
thống phần mềm.
53

## Trang 55

Chương 2: Đảm bảo chất lượng phần mềm
• Lược đồ chuyển trạng thái ghi nhận các sự kiện xảy ra, rồi được hệ thống xử lý cũng như
những đáp ứng của hệ thống.
• Khi hệ thống phải nhớ trạng thái trước đó của mình, hay phải biết trình tự các hoạt động
nào là hợp lệ, trình tự nào là không hợp lệ thì lược đồ chuyển trạng thái là rất thích hợp.
Kiểm thử theo cặp
Thực tế cho thấy hầu hết các lỗi đều được sinh ra từ sự kết hợp giá trị của các cặp tham số đầu
vào.
Để thực hiện kiểm thử theo cặp, ta cần:
• Lựa chọn tham số đầu vào và các giá trị tương ứng
• Lấy tổ hợp (pairwise) của các giá trị giữa 2 tham số
• Xây dựng bộ test sao cho bao phủ được tất cả các cặp xác định ở trên
2.4.2 Kỹ thuật kiểm thử hộp trắng
Khái niệm:
• Kiểm thử hộp trắng dựa vào thuât giải cụ thể, vào cấu truc dư liẹu bên trong cua module
cần kiểm thử để xác đinh module đó có thực hiẹn đung khong.
• Do đó ngươi Kiểm thử hộp trắng phải có ky nang, kiên thưc để có thể thong hiểu chi tiêt
về đoan code cần kiểm thử.
• Thương tôn rất nhiều thơi gian và cong sưc
Kiểm thử luồng điều khiển
Đương thi hành (Execution path) : là 1 kich bản thi hành đon vi phần mềm tưong ưng : danh sách
có thư tự các lẹnh được thi hành ưng vơi 1 lần chay cụ thể cua đon vi phần mềm, băt đầu từ điểm
nhâp cua đon vi phần mềm đên điểm kêt thuc cua đon vi phần mềm.
Mục tiêu cua phưong pháp kiểm thử luông điều khiển là đảm bảo moi đương thi hành cua đon vi
phần mềm cần kiểm thử đều chay đung. Rất tiêc trong thực tê, cong sưc và thơi gian để đat mục
tiêu trên đây là rất lơn, ngay cả trên nhưng đon vi phần mềm nhỏ.
Ta nên kiểm thử sô test case tôi thiểu mà kêt quả đọ tin cây tôi đa. Nhưng làm sao xác đinh được
sô test case tôi thiểu nào có thể đem lai kêt quả có đọ tin cây tôi đa ?
Phu kiểm thử (Coverage) : là ti lẹ các thành phần thực sự được kiểm thử so vơi tông thể sau khi
đa kiểm thử các test case được chon. Phu càng lơn thì đọ tin cây càng cao.
Thaành phần liên quan có thể là lẹnh, điểm quyêt đinh, điều kiẹn con, đương thi hành hay là sự
kêt hợp cua chung.
Các mức phủ kiểm thử:
54

## Trang 56

Chương 2: Đảm bảo chất lượng phần mềm
• Phu cấp 0 : kiểm thử nhưng gì có thể kiểm thử được, phần con lai để ngươi dung phát
hiẹn và báo lai sau. Đây là mưc đọ kiểm thử khong thực sự có trách nhiẹm.
• Phu cấp 1 : kiểm thử sao cho môi lẹnh được thực thi ít nhất 1 lần.
• Phu cấp 2 : kiểm thử sao cho môi điểm quyêt đinh đều được thực hiẹn ít nhất 1 lần cho
trương hợp TRUE lân FALSE. Ta goi mưc kiểm thử này là phu các nhánh (Branch
coverage). Phu các nhánh đảm bảo phu các lẹnh.
• Phu cấp 3 : kiểm thử sao cho môi điều kiẹn luân lý con (subcondition) cua từng điểm
quyêt đinh đều được thực hiẹn ít nhất 1 lần cho trương hợp TRUE lân FALSE. Ta goi mưc
kiểm thử này là phu các điều kiẹn con (subcondition coverage). Phu các điều kiẹn con
chưa chăc đảm bảo phu các nhánh.
• Phu cấp 4 : kiểm thử sao cho môi điều kiẹn luân lý con (subcondition) cua từng điểm
quyêt đinh đều được thực hiẹn ít nhất 1 lần cho trương hợp TRUE lân FALSE & điểm
quyêt đinh cung được kiểm thử cho cả 2 nhánh. Ta goi mưc kiểm thử này là phu các
nhánh & điều kiẹn con (branch & subcondition coverage).
2.5 CÂU HỎI ÔN TẬP
1. Khái niệm Đảm bảo chất lượng phần mềm?
2. Khái niệm V&V và IV&V?
3. Xác định đặc tả theo bộ tiêu chí MCCall? Lấy ví dụ minh hoạ?
4. Phân biệt các loại hoạt động review?
5. Nêu các level kiểm thử
6. Trình bày các kỹ thuật kiểm thử?
55
