# Bản vẽ lại 43 biểu đồ bằng Visual Paradigm

Thư mục này chứa bản dựng lại **43 biểu đồ UML** của báo cáo tuần 9 bằng skill
`vp-diagram` (project `.vpp` thật của Visual Paradigm 18.1). Chưa chèn gì vào
báo cáo.

## Cấu trúc

```text
vp_redraw/
├─ vpp/                 ← 43 file .vpp, mỗi hình một file (mở file này để sửa)
├─ preview/             ← PNG xem nhanh sau khi dựng (chưa phải bản chèn báo cáo)
├─ specs/               ← spec JSON một hình, dùng để dựng lại nếu cần
├─ spec.json            ← spec gốc 43 hình (nguồn chuyển đổi)
├─ INDEX.md             ← bảng: Hình ↔ file .vpp ↔ loại biểu đồ
├─ figure_map.json      ← map máy đọc cho bước export/chèn báo cáo sau này
├─ contact_sheet_*.png  ← ảnh gom 9 hình/trang để rà nhanh
├─ build_spec.py        ← chuyển spec week9 cũ sang định dạng vp-diagram
└─ build_all_vpp.py     ← dựng 43 .vpp (chạy lại khi cần)
```

## Vì sao 43 file .vpp riêng?

Visual Paradigm tự đổi tên phần tử trùng trong **cùng một project** (`Run` →
`Run2`, `GDChayCa` → `GDChayCa2`). Báo cáo cần tên lớp đúng tuyệt đối, nên mỗi
hình là một project riêng. Khi sửa, mỗi hình vẫn là một cửa sổ VP độc lập.

## Cách sửa

1. Mở file trong `vpp/` (tên bắt đầu bằng `Hinh_<số hình>_...`).
2. Sửa layout/đường nối trực tiếp trong VP. Không đổi tên diagram (tên diagram
   đang là `Hình X.Y - ...` để lúc xuất ảnh map đúng vào báo cáo).
3. Lưu lại `.vpp` (Ctrl+S).
4. Khi xong, báo tao biết; tao sẽ export PNG từ chính các `.vpp` này rồi chèn
   vào đúng vị trí `[[FIG]]` trong báo cáo (chưa chèn ở bước này).

## Lưu ý kỹ thuật

- Project đã bật **PostgreSQL** làm DBMS để ERD hiện đúng `uuid`, `text`,
  `jsonb` (VP mặc định map các kiểu lạ thành `integer`).
- Watermark “Powered By Visual Paradigm Community Edition” là của VP CE, không
  chỉnh sửa/che.
- Layout hiện tại là **điểm xuất phát** (auto + vài chỗ đặt tay). Các chỗ cần
  sửa tay chủ yếu: use case overview (đường actor→usecase), state vòng đời
  (các nhánh cancel/failed/error), communication (nhãn và mũi tên message),
  vài biểu đồ lớp có dây đi xuyên hộp.
- Nếu cần thêm/bớt lớp, thuộc tính, thông điệp: sửa trong VP hoặc báo tao sửa
  ở spec rồi dựng lại file đó.

## Danh mục

Xem `INDEX.md`.
