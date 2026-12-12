# Quy tắc vẽ biểu đồ UML và đưa vào báo cáo

Tài liệu này ghi lại các lỗi đã gặp khi vẽ lại toàn bộ biểu đồ tuần 10 bằng Visual Paradigm
và cách tránh. Đọc trước khi vẽ biểu đồ mới hoặc thay ảnh trong quyển báo cáo.

## 1. Bố cục biểu đồ lớp

- Khoảng cách tối thiểu giữa hai lớp:
  - 50–60 px (khoảng 1,3–1,6 cm) nếu đường nối có nhãn quan hệ.
  - 20 px chỉ dùng khi đường nối không có nhãn và không có multiplicity.
- Đường nối ngang có nhãn dài (`kichHoat`, `capNhat`, `cauHinh`) phải dài ít nhất 60 px.
  Ngắn hơn thì nhãn và multiplicity bị đẩy ra ngoài khung hoặc đè lên lớp bên cạnh.
- Đường nối từ hàng trên xuống hàng dưới phải đi qua một hành lang trống 40–60 px
  giữa hai cột, không đi vòng qua mép canvas.
- Chừa lề 30 px ở trên, dưới và phải để multiplicity không bị cắt.
- Không xếp lớp sát nhau chỉ để hình gọn. Hình gọn nhưng nhãn tràn ra ngoài là lỗi nặng hơn.
- Với lớp có nhiều quan hệ, đặt lớp ở rìa và cho các đường đi ra cùng một phía.
- Hàng chuẩn: biên ở trên, điều khiển ở giữa, thực thể ở dưới.
  `«dataType»`, `«enumeration»`, DAO đặt cạnh lớp dùng chúng.

## 2. Bố cục biểu đồ hoạt động

- Nút bắt đầu ở trên cùng, nút kết thúc ở dưới cùng.
- Không kéo đường từ hành động cuối ngược lên nút kết thúc ở đầu hình.
  Đặt nút kết thúc ngay dưới hành động cuối và nối bằng một đường ngắn đi xuống.
- Nhánh lặp đặt bên phải; nhánh kết thúc đi thẳng xuống.
- Mỗi hành động ghi rõ `Lớp.phươngThức(thamSố)`.
- Decision ghi câu hỏi; guard ghi `[điều kiện]`.
- Dùng đường vuông góc, không dùng đường chéo cắt qua hộp.

## 3. Nội dung UML

- Gắn stereotype cho đúng loại lớp: `«boundary»`, `«control»`, `«entity»`, `«dao»`,
  `«dataType»`, `«enumeration»`.
- Không dùng ký hiệu class cho dữ liệu; dùng `«dataType»`.
- Hàm tầng điều khiển phải có đủ tham số vào và kiểu trả về.
- Mọi kiểu xuất hiện trong chữ ký phải có hộp khai báo trong cùng hình, hoặc có câu dẫn
  tới hình định nghĩa.
- Thuộc tính khóa ngoài phải khớp với quan hệ hợp thành:
  `Run.revisionId` tương ứng `Run *-- Revision`.
- Tên hàm và kiểu phải thống nhất giữa các hình. Không để `run_once` ở hình này và
  `runOnce` ở hình khác; không để `status: String` ở hình tổng thể nhưng
  `status: ExecutionStatus` ở hình ca sử dụng.
- Mọi lớp xuất hiện trong biểu đồ hoạt động hoặc tuần tự phải có trong biểu đồ lớp
  của cùng ca hoặc trong biểu đồ lớp tổng thể.
- Mỗi ca sử dụng tối thiểu có:
  - thiết kế tĩnh: biểu đồ lớp;
  - thiết kế động: biểu đồ hoạt động.
  Chỉ thêm biểu đồ tuần tự khi giáo viên yêu cầu; không trộn nhiều loại biểu đồ động
  cho cùng một chức năng.

## 4. Bẫy khi thao tác Visual Paradigm qua MCP

- `addClass` với stereotype biên/điều khiển/thực thể mặc định vẽ **icon tròn**.
  Phải gọi `addStereotypeToClasses(..., robustnessIcon: "false")` để có hộp lớp.
- `addClass` có thể tạo **lớp mới trùng tên** nếu lớp cũ nằm ở package khác.
  Đọc kỹ phản hồi: `existing class ... drawn again` là dùng lại;
  `Added class` là tạo mới. Nếu tạo mới thì phải thêm thuộc tính và phương thức.
- `setElementBounds` từ chối vị trí chồng lấn và tự dời sang chỗ khác.
  Muốn xếp lại toàn bộ:
  1. chuyển tất cả sang vùng tạm (`y = 5000`, mỗi lớp cách nhau 400 px);
  2. đặt từng lớp về vị trí cuối.
- `autoLayoutDiagram` xóa bố cục đặt tay. Không dùng cho hình đã căn.
- `addAttribute` và `addOperation` làm hộp phình ra.
  Gọi `getDiagramGeometry` lại sau mỗi cụm để kiểm tra chồng lấn.
- `exportDiagramImage` luôn có watermark. Chừa 20–30 px đáy hoặc chấp nhận chữ cuối
  đè nhẹ lên watermark.
- `renameElement` không nhận tên rỗng. Muốn bỏ nhãn nút kết thúc thì dùng nhãn ngắn.
- `removeRelationship` với biểu đồ hoạt động dùng `relationshipType: ""`
  để xóa mọi connector giữa hai node.
- Trước khi sửa: gọi `getDiagramGeometry` và `getRelationshipDetails`.
  Sau khi sửa: export PNG và mở ảnh kiểm tra bằng mắt, không tin tọa độ tuyệt đối.

## 5. Đưa ảnh vào DOCX

- Thay bytes của ảnh qua `rId`, không chèn thêm ảnh mới, để giữ bố cục.
- Chiều rộng tối đa 16 cm; chiều cao tính theo tỉ lệ ảnh.
- Chiều cao ảnh nên nằm trong khoảng 8–14 cm.
  Ảnh cao hơn 14 cm dễ đẩy sang trang mới và tạo khoảng trắng chết.
- Với ảnh cao trên 12 cm, đặt đoạn mô tả `Hoạt động (Hình ...)` ngay trước ảnh
  để lấp phần trống của trang.
- Ảnh giữ `keep_with_next` với caption; caption không giữ `keep_with_next`.
- Sau khi render, quét các trang có nội dung kết thúc dưới 62% chiều cao.
  Nếu có, giảm chiều cao ảnh 0,5–1 cm hoặc dời ảnh.
- Không để ảnh đứng một mình giữa trang khi trang trước còn hơn 30% trống.

## 6. Mục lục và số trang

- Không gõ tay số trang.
- Quy trình đúng:
  1. render DOCX ra PDF;
  2. tìm trang thật của từng heading và caption;
  3. ghi số trang vào mục lục và danh mục;
  4. render lại và kiểm tra chéo.
- Khi tìm heading, chỉ tìm trong phần thân, bỏ qua các trang mục lục.
- Khi tìm caption hình/bảng, bắt đầu từ trang 5 để không khớp với chính trang
  danh mục hình/bảng.
- Tab phải của mục lục đặt tại 9040 twips (vùng chữ rộng khoảng 9071 twips).
  Để 8800 twips thì các dòng dài bị mất dấu chấm dẫn và dính số trang.
- Cập nhật số trang **sau cùng**, sau mọi thay đổi hình, bảng và ngắt trang.
- Kiểm tra: 100% mục trong mục lục, danh mục hình, danh mục bảng khớp trang thực;
  số trang chạy liên tục, không trùng, không thiếu.

## 7. Checklist trước khi nộp

- [ ] Mọi hình có caption và đánh số đúng thứ tự.
- [ ] Không có nhãn quan hệ hoặc multiplicity nằm ngoài khung hình.
- [ ] Không có trang trống quá 35%.
- [ ] Mục lục, danh mục hình, danh mục bảng khớp 100%.
- [ ] Số trang liên tục.
- [ ] Mỗi ca sử dụng có đủ biểu đồ lớp và biểu đồ hoạt động.
- [ ] Hàm tầng điều khiển có đủ tham số vào và kiểu trả về.
- [ ] Không còn ghi chú kiểu “giả định”, “được khai báo trong Hình ...”, “char(36)”.
- [ ] Phần kết luận dài ít nhất một trang A4.
- [ ] Bìa: tiêu đề 42 pt; bìa và mục lục nằm trên hai trang khác nhau.
- [ ] Bảng ba cột: hai cột đầu hẹp, cột nội dung rộng.

## 8. Lỗi đã gặp và cách tránh

| Lỗi | Hậu quả | Cách tránh |
|---|---|---|
| Đặt lớp cách nhau 20 px | Nhãn `goi`, `co`, `tao`, `trace` tràn ra ngoài | Giữ khoảng cách 50–60 px |
| Đường nối vòng qua mép canvas | Multiplicity bị cắt, nhãn `doc` nằm ngoài hình | Dành hành lang giữa các cột, chừa lề 30 px |
| Nút kết thúc đặt trên đỉnh | Phải kéo một đường dài ngược lên | Đặt nút kết thúc dưới hành động cuối |
| `addClass` tạo lớp mới trùng tên | Lớp trắng, không có thuộc tính | Đọc phản hồi và thêm thành viên nếu là lớp mới |
| `autoLayoutDiagram` sau khi căn tay | Hình cao, đường nối rối | Không dùng; dùng `setElementBounds` |
| Ảnh cao 19–20 cm | Trang gần trống, ảnh đơn độc | Giới hạn chiều cao 12–14 cm |
| Gõ tay số trang mục lục | Lệch hàng loạt sau khi sửa hình | Render PDF rồi tính lại toàn bộ |
| Tab mục lục 8800 twips | Dòng dài mất dấu chấm, dính số trang | Đặt tab 9040 twips |
| Tìm caption từ trang 1 | Khớp chính trang danh mục, ra số 2 | Bắt đầu tìm từ trang 5 |

## 9. Bổ sung sau vòng sửa tuần 10

- **Khung bìa**: LibreOffice bỏ qua `w:pgBorders` khi xuất PDF. Dùng hai hình chữ nhật VML
  neo theo trang (`mso-position-horizontal-relative:page`,
  `mso-position-vertical-relative:page`), mỗi hình một `w:pict` riêng, lồng nhau 20 pt và 24 pt.
  Kiểm tra bằng `page.get_drawings()` sau khi render.
- **Actor trong biểu đồ tuần tự**: `addLifeline` kiểu `actor` của MCP luôn vẽ đầu hộp chữ nhật.
  Nếu giáo viên yêu cầu hình người, post-process PNG: xoá hộp đầu (vùng 95×38 px), vẽ
  hình người bằng PIL tại đúng tâm lifeline, đặt nhãn sang bên phải. Giữ lại file PNG gốc
  để đối chiếu.
- **Nhãn decision dài**: câu hỏi dài (trên 10 ký tự) bị VP đặt lơ lửng phía trên đường nối.
  Đổi thành câu ngắn (`Hợp lệ?`, `Khớp?`) hoặc bỏ tên decision, chỉ giữ guard.
- **Guard bị cắt `...`**: độ rộng hộp caption phụ thuộc khoảng trống cạnh đường nối.
  Nới khoảng cách giữa hai nhánh hoặc rút ngắn guard; kiểm tra bằng
  `getDiagramGeometry` (caption width) và xem ảnh export.
- **Đường nối sát mép trái**: VP cắt canvas theo phần tử trái nhất, nên đường nối nằm
  ở x=0 sẽ bị mất nửa nét. Thêm 12–14 px trắng vào PNG bằng `ImageOps.expand`.
- **Xếp lại toàn bộ hình**: chuyển tất cả shape sang vùng tạm `y=5000` rồi đặt về vị trí
  cuối; nếu đặt trực tiếp, `setElementBounds` sẽ từ chối vì chồng lấn tạm thời.
- **Quét trang trống**: chỉ quét text sẽ báo sai các trang chỉ có hình. Luôn mở ảnh
  trang để xác nhận trước khi kết luận.
