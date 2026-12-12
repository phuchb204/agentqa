# Bố cục và nghiệm thu hình nhiều quan hệ

Đọc khi vẽ sơ đồ dày, sửa ảnh bị rối hoặc thay đổi bộ layout/routing. Các tệp `examples/*_dense.json`
là ca hồi quy thực tế; chúng bổ sung cho các mẫu nhỏ và ảnh VP gốc trong gallery.

## Chọn phương án bằng ảnh và số liệu

1. Ghi nhận số node, quan hệ, loại quan hệ, chiều và nhãn từ nguồn. Giữ bản gốc.
2. Chọn hướng đọc và nhóm nội dung: họ kế thừa, chuỗi UI/DAO/entity, chứng từ–chi tiết, nhóm UC theo actor.
3. Render phương án đầu. Với class/ERD từ 10 node trở lên, chế độ auto có thể thử native và Graphviz
   nếu có `dot` trên máy. Mọi phương án vẫn dùng cùng shape và renderer VP.
4. Đọc báo cáo chất lượng, xem PNG toàn cảnh rồi phóng lớn chỗ khó. Sửa nhóm hoặc cổng gây nghẽn;
   đừng tiếp tục thêm đường vòng quanh toàn hình để né từng lỗi riêng lẻ.
5. So sánh trước–sau trên cùng dữ liệu. Chọn phương án đọc rõ hơn, lưu JSON đã chọn và kiểm tra ở
   kích thước chèn cuối. Nếu chữ quá nhỏ, đổi khổ trình bày hoặc tạo các view liên quan thay vì bỏ node.

Không coi số lượng đường vuông góc là thước đo đầy đủ. Sơ đồ có thể toàn góc 90° nhưng vẫn rối vì
chung cổng, chung hành lang, nhãn đè nhau hoặc node chung đặt quá xa.

## Xử lý từng loại nghẽn

| Hiện tượng | Thay đổi nên thử |
|---|---|
| Nhiều đường cùng vào một cạnh hộp | Phân cổng và tách tuyến; tăng đúng hành lang bị quá tải. |
| Một lớp/bảng nối tới nhiều cụm | Đưa nó gần các hàng xóm hoặc giữa các cụm, rồi so sánh lại tổng thể. |
| Kế thừa xòe chéo | Căn hàng con, đặt cha phía trên/trái theo hướng đọc; dùng trunk chung cùng cha và cùng loại khi rõ nghĩa. |
| Đường kế thừa chung cắt nhóm khác | Đổi vị trí họ lớp hoặc hướng trunk; không gộp association/cardinality vào trunk kế thừa. |
| Đường FK trùng nhau | Mỗi quan hệ có cổng và làn riêng. Giữ tất cả đầu cardinality nhìn được. |
| Đường vòng ôm gần hết khung | Xem lại vị trí hai đầu và cụm trung gian trước khi kéo khung lớn thêm. |
| Communication có nhiều link cùng cặp | Một link vật lý chứa đủ thông điệp; giữ chiều của từng message theo `a`, `b`, `dir`. |
| Caption chen nhau | Đo độ rộng thật, thử vị trí khác trên cùng tuyến, đổi cạnh đặt nhãn hoặc tăng khoảng trống. |
| Tên CamelCase dài | Xuống dòng theo phần tên để trình bày; không đổi tên hoặc thu nhỏ font. |
| Header sequence đè nhau | Header nhiều dòng, tăng khoảng cách phù hợp hoặc dùng view tiếp nối; giữ thứ tự participant/message. |

## Chẩn đoán hiện có

`--quality-json` ghi lỗi, cảnh báo, số liệu và các phương án layout đã thử. `--strict` trả mã 2 khi có
lỗi cứng; PNG/SVG vẫn được xuất để xem và sửa.

| Mã | Ý nghĩa | Xử lý |
|---|---|---|
| `OVERLAP` | Hai node độc lập chồng nhau | Sửa vị trí hoặc kích thước. |
| `EDGE` | Connector xuyên node thứ ba | Sửa tuyến/nhóm/cổng; kiểm tra cả tên icon. |
| `TEXT` | Hộp chữ đo được chồng nhau | Sửa nhãn hoặc khoảng cách; xác nhận bằng ảnh. |
| `LABEL` | Bộ đặt caption không tìm được chỗ sạch | Tăng khoảng trống hoặc đổi tuyến. |
| `DIAGONAL` | Chế độ vuông góc sinh đoạn chéo | Lỗi hình học hoặc ràng buộc; phải sửa. |
| `ZERO` | Đoạn connector có độ dài bằng 0 | Sửa đường; không để mất marker hoặc self-loop. |
| `NOTE` | Note đè node | Dời note. |
| `SHARED` | Hai đường độc lập trùng đoạn | Tách tuyến. Trunk kế thừa có chủ đích được ghi riêng. |
| `CROSSING` | Hai đường cắt/chạm tại điểm có thể nhập nhằng | Giảm giao cắt; xem từng điểm còn lại trong PNG. |

Phép đo giao cắt gồm cả chạm tại góc hoặc nút chữ T giữa hai connector độc lập. Điểm chung thật tại
node và trunk kế thừa đã đăng ký không bị coi là giao cắt ngoài ý muốn. Số liệu được giữ nguyên ngay
cả khi dùng line jump; một gap nhìn rõ không biến một giao cắt thành số 0.

Hộp chữ là phép đo theo font, không phải so sánh ảnh pixel. Lint cũng không đánh giá đúng nghiệp vụ,
đủ use case hay quan hệ đúng giáo trình. Phải kiểm tra những nội dung đó với nguồn riêng.

## Ràng buộc hình học và tái tạo

- `at` là tâm node. Auto placement không kết hợp với việc pin riêng một vài `at`.
- `from_side`, `to_side`, `from_t`, `to_t` và `via` được viết tay là ràng buộc; tọa độ port nằm trong 0–1.
- `via` là các điểm tuyến phải đi qua. Renderer thêm góc nối để tuyến vuông góc; điểm nằm trong vật
  cản hoặc cạnh bị chặn sẽ gây lỗi thay vì tự bỏ ràng buộc.
- Gợi ý nội bộ do auto layout sinh được phép thay đổi khi router tìm phương án tốt hơn.
- `route: "straight"` giữ đường xiên chủ động. Khi có sides/waypoints, các ràng buộc này dùng tuyến
  vuông góc. Association UC đơn giản có thể xiên nếu không xuyên node hay caption.
- `--relayout` chỉ dùng khi được yêu cầu bố trí lại: bỏ hình học cũ, giữ dữ liệu nghiệp vụ. Nó giữ nguyên
  định nghĩa bảng trung gian dạng object của quan hệ many-to-many.
- `--resolved-spec` lưu vị trí đã chọn dưới `layout: "manual"`; bỏ cache nội bộ. Đọc lại tệp này để
  chỉnh tiếp hoặc tái tạo, không phải tự chạy lại chọn layout auto.

## Giao cắt còn lại và line jump

Ưu tiên 0 giao cắt. Nếu một giao cắt riêng lẻ vẫn là phương án rõ hơn một đường vòng rất dài, dùng
gap nhỏ tại giao điểm và kiểm tra trực tiếp. Không đặt gap tại junction thật, gần arrowhead hoặc sát
node. `line_jumps: "off"` tắt chức năng này. Nhiều giao cắt trong cùng vùng vẫn cần bố trí lại.

VP có các kiểu line jump Off, Arc, Gap và Square; renderer hiện hỗ trợ Off và Gap. Nguồn chính thức:
[Setting line jumps options](https://www.visual-paradigm.com/support/documents/vpuserguide/1283/33/6322_settinglinej.html).

## Kiểm tra sau khi sửa mã

Chạy `scripts/test_quality.py` và `scripts/selftest.py --out <thư_mục_riêng>`. Selftest không chỉ kiểm
tra render thành công: nó kiểm lỗi cứng, đoạn trùng ngoài ý muốn và ngân sách giao cắt của từng fixture.
Mặc định yêu cầu 0; hai fixture class/ERD dày cho phép tối đa một giao cắt đã xem ảnh, phải có line jump.
Không tăng ngân sách để làm một lần sửa bị xấu đi thành pass.

Xem ảnh của các loại renderer bị ảnh hưởng, kiểm số node/quan hệ/message và chiều marker. Với thay
đổi dùng chung, xem thêm hình đơn giản vốn đã tốt. Giữ số liệu và ảnh của từng vòng để phát hiện
lùi chất lượng; ảnh đẹp của một loại không chứng minh tất cả loại khác đã ổn.
