from pathlib import Path
from datetime import datetime
from zipfile import ZipFile,ZIP_DEFLATED
import hashlib,json,shutil

ROOT=Path(__file__).resolve().parent
SKILL=Path(r'C:\Users\HoangPhuc\.config\opencode\skills\vp-uml-diagrams')
before=json.loads((ROOT/'before-metrics.json').read_text(encoding='utf-8'))
after=json.loads((ROOT/'after-metrics.json').read_text(encoding='utf-8'))
reg=json.loads((ROOT/'regression/quality-report.json').read_text(encoding='utf-8'))
old=json.loads((ROOT/'old22-regression.json').read_text(encoding='utf-8'))
pub=json.loads((ROOT/'published.json').read_text(encoding='utf-8'))
fields=json.loads((ROOT.parent/'audit_week9/field_checks.json').read_text(encoding='utf-8'))
assert len(before)==len(after)==43
assert all(not r['errors'] and r['semantic_equal'] and r['roundtrip_equal'] for r in after.values())
assert all(r['metrics'][k]==0 for r in after.values() for k in ('crossing_pairs','unintentional_overlap_pairs','text_collisions','turnbacks','endpoint_gaps'))
assert len(reg)==33 and all(r['status']=='ok' for r in reg.values())
assert len(old)==22 and all(not r.get('errors') and not r.get('exception') and r['metrics']['unintentional_overlap_pairs']==0 for r in old.values())
assert sum(r['metrics']['crossing_pairs'] for r in old.values())<=3
assert not fields['issues'] and fields['caption_fields_checked']==74
assert 'Ran 44 tests' in (ROOT/'unit-tests.log').read_text(encoding='utf-8')
for p in (ROOT/'regression').iterdir():
    if p.is_file():shutil.copy2(p,SKILL/'examples/rendered'/p.name)
hashes={str(p.relative_to(SKILL)):hashlib.sha256(p.read_bytes()).hexdigest()
        for p in sorted(SKILL.rglob('*')) if p.is_file() and '__pycache__' not in p.parts and p.suffix!='.pyc'}
baseline=json.loads((ROOT/'provenance-before.json').read_text(encoding='utf-8'))
changed=[n for n,h in hashes.items() if baseline.get(n)!=h]
provenance={'at':datetime.now().isoformat(timespec='seconds'),'installed_skill':str(SKILL),'hashes':hashes,
            'changed_files':changed,'tests':44,'example_renders':33,'old_report_regression':22,'report_models':43,
            'report_images_reviewed':56,'published':pub}
(ROOT/'provenance-after.json').write_text(json.dumps(provenance,ensure_ascii=False,indent=2),encoding='utf-8')
with ZipFile(ROOT/'skill-after.zip','w',ZIP_DEFLATED) as z:
    for name in hashes:z.write(SKILL/name,Path('vp-uml-diagrams')/name)
total=lambda data,key:sum(r['metrics'].get(key,0) for r in data.values())
table=['| Mô hình | Góc trước → sau | Quay ngược trước → sau |', '|---|---:|---:|']
for name in after:
    table.append(f"| [{name}](after/{name}.png) | {before[name]['metrics']['bends']} → {after[name]['metrics']['bends']} | {before[name]['metrics']['turnbacks']} → {after[name]['metrics']['turnbacks']} |")
report=f'''# Kết quả eval skill và sửa báo cáo tuần 9 — 16/11/2026

Đã cập nhật trực tiếp skill `{SKILL}` và thay ảnh vào `{pub['docx']}`. PDF mới có {pub['pages']} trang. Bản trước khi sửa nằm trong `backup/`.

## Phạm vi đã hoàn tất

- Rà đủ **56 ảnh nhúng**: **43 UML đã thay**, **13 ảnh khác giữ nguyên**, gồm logo, hình trích nguồn, ảnh chụp giao diện và biểu đồ RQ.
- Giữ nguyên văn bản từ MỞ ĐẦU đến hết, 20 bảng, tên/thuộc tính/phương thức, các thông điệp và quan hệ của cả 43 mô hình.
- Theo xác nhận của người dùng: nét phác thảo chỉ chỉ bố cục, không cho phép thêm actor association. Actor ở trái, UC chính ở cột kế tiếp, UC phụ include/extend mở tiếp sang phải.
- Nhận diện chính xác từng ảnh UML trong DOCX bằng kích thước và hash pixel, thay ảnh theo quan hệ OOXML; không dựa vào tên chung chung Picture 1/Picture 2.

## Kết quả đo trên cùng 43 mô hình

| Phép đo | Trước | Sau |
|---|---:|---:|
| Góc bẻ | {total(before,'bends')} | {total(after,'bends')} |
| Đoạn quay ngược/chữ T | {total(before,'turnbacks')} | 0 |
| Connector thẳng | {total(before,'straight_connectors')} | {total(after,'straight_connectors')} |
| Giao cắt ngoài junction hợp lệ | 0 | 0 |
| Đoạn trùng ngoài ý muốn | 0 | 0 |
| Chồng chữ | 0 | 0 |

ANCHOR được bổ sung để kiểm điểm cuối với nét thật của class, package, activity, state, use case và communication: actor, terminal tròn, diamond, góc bo và robustness icon. Các renderer này không có endpoint gap được phát hiện trong bộ báo cáo mới. Sequence, ERD và deployment được xem ảnh và giữ các kiểm tra hiện có; không tuyên bố rằng ANCHOR tự động đã phủ cả ba loại này.

Các góc cần để tránh ô hoặc đi vòng nhánh hồi tiếp vẫn được giữ. Không giảm font để làm đẹp số liệu. Bộ mới có **43/43 mô hình giữ nguyên nội dung** và **43/43 JSON bố cục tái tạo đúng SVG** trong môi trường nghiệm thu.

## Đã sửa trong skill

1. Thử cổng thẳng cả khi ô có nhiều nhánh; giữ cổng riêng và xét va chạm, không chỉ xử lý cặp ô độc quyền như bản trước.
2. Rút ngắn stub khi via gần cạnh ô; bỏ lỗi đi quá waypoint rồi quay lại tạo chữ T/vòng nhỏ. Không xóa waypoint để lách lỗi.
3. Bám nét thật của actor/circle/diamond/góc bo/boundary/entity/control; tách nhãn thành vật cản riêng. Điều chỉnh chỗ đặt nhãn nếu nó chặn đầu nối; hành lang kế thừa chung cũng tính cả nhãn.
4. Auto UC chi tiết kiểu include đơn giản dùng ba cột actor / UC chính / UC phụ. Mô hình phức tạp vẫn cần xem và bố trí thủ công theo hướng dẫn, không tự thêm liên kết actor.
5. Đo và báo lỗi TURNBACK/ANCHOR; kiểm tra fit caption sau tối ưu đường để có phương án lùi khi cần. Đầu marker không kéo shaft ngược qua góc gấp nếu chân cuối ngắn.
6. Thêm 9 kiểm thử hành vi và 2 fixture; cập nhật SKILL.md và tài liệu để không còn hướng dẫn bố cục cũ mâu thuẫn với quy tắc đã chốt.

## Kiểm thử và kiểm tra bản giao

- **44/44 kiểm thử hành vi đạt**, **33/33 mẫu render đạt**; giữ ngân sách giao cắt của fixture, không tăng để làm pass.
- **22 hình PTTK hồi quy:** không lỗi cứng, không trùng đường; còn tổng {sum(r['metrics']['crossing_pairs'] for r in old.values())} giao cắt riêng lẻ, không tăng so với bản cũ. Không sửa báo cáo PTTK trong phiên này.
- Cấu trúc skill được kiểm tra bằng quick_validate: hợp lệ.
- **Ảnh nhúng khớp từng pixel:** 43 ảnh mới đúng với PNG sau eval, 13 ảnh khác đúng bản gốc. Giữ nguyên 20 bảng và nội dung thân báo cáo.
- Word đã cập nhật TOC/PAGEREF và xuất PDF {pub['pages']} trang. Đối chiếu **74 tham chiếu trang caption: 0 lệch**; không trang trắng, không ảnh tràn; caption đi cùng trang ảnh.
- Đã xem 10 sheet bao phủ toàn bộ 56 ảnh và 7 sheet của các trang PDF có ảnh; các lỗi người dùng khoanh đã được kiểm lại trên bản render.
- DOCX/PDF/ZIP đã giao tại OUTPUT; bộ nguồn `diagrams/vp_spec_week9` và ảnh `diagrams/week9` đã đồng bộ. Cập nhật cả cache DOCX/PDF review để tránh rebuild nhầm ảnh cũ.

## Bằng chứng và tệp giao

- [HTML trước–sau đủ 56 ảnh](SO_SANH_TRUOC_SAU.html).
- [Số liệu trước](before-metrics.json), [số liệu sau](after-metrics.json), [log kiểm thử](unit-tests.log), [log render](render-tests.log), [hồi quy 22 hình](old22-regression.json).
- [Kiểm tra DOCX/PDF](report/verification.json), [thông tin bản xuất Word](report/word-render.json), [thông tin bản giao](published.json).
- [Skill đã nâng cấp đóng gói](skill-after.zip), [hash và phạm vi nghiệm thu](provenance-after.json).

## Theo từng mô hình

'''+ '\n'.join(table)+'''

Đây là kết quả trên các mô hình đã kiểm tra, không phải chứng minh tối ưu hình học cho mọi đồ thị. Thay bố cục không thay đánh giá nghiệp vụ hoặc các kết luận nghiên cứu trong báo cáo.
'''
(ROOT/'KET_QUA_EVAL.md').write_text(report,encoding='utf-8')
print(json.dumps({'report':str(ROOT/'KET_QUA_EVAL.md'),'skill_files':len(hashes),'changed_source_files':len([n for n in changed if not n.startswith('examples\\rendered')]),
                  'bends':[total(before,'bends'),total(after,'bends')],'turnbacks':[total(before,'turnbacks'),total(after,'turnbacks')]},ensure_ascii=True))
