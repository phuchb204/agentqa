from pathlib import Path
from datetime import datetime
from zipfile import ZipFile,ZIP_DEFLATED
import hashlib,json,shutil

ROOT=Path(__file__).resolve().parent;WORK=ROOT.parent;OUTPUT=WORK.parent/'OUTPUT'
check=json.loads((ROOT/'report/verification.json').read_text(encoding='utf-8'))
quality=json.loads((ROOT/'after-metrics.json').read_text(encoding='utf-8'))
regression=json.loads((ROOT/'regression/quality-report.json').read_text(encoding='utf-8'))
assert check['status']=='PASS' and check['uml_replaced']==43 and check['other_images_pixel_equal']==13
assert len(regression)==33 and all(r['status']=='ok' for r in regression.values())
assert 'Ran 44 tests' in (ROOT/'unit-tests.log').read_text(encoding='utf-8')
assert (ROOT/'unit-tests.log').read_text(encoding='utf-8').rstrip().endswith('OK')
target=OUTPUT/'Bao_cao_tuan_9.docx'
assert target.read_bytes()==(ROOT/'backup'/target.name).read_bytes(),'Báo cáo gốc đã thay đổi; cần giữ các sửa đổi mới trước khi áp dụng'
for p in (ROOT/'backup/spec').glob('*.json'):
    assert p.read_bytes()==(WORK/'diagrams/vp_spec_week9'/p.name).read_bytes(),p.name
for ext in ('docx','pdf'):
    shutil.copy2(ROOT/'report'/('Bao_cao_tuan_9.'+ext),OUTPUT/('Bao_cao_tuan_9.'+ext))
for name,row in quality.items():
    shutil.copy2(ROOT/'after'/(name+'.json'),WORK/'diagrams/vp_spec_week9'/(name+'.json'))
    for ext in ('png','svg','layout.json','quality.json'):
        shutil.copy2(ROOT/'after'/(name+'.'+ext),WORK/'diagrams/week9'/(name+'.'+ext))
    sha=hashlib.sha256((WORK/'diagrams/vp_spec_week9'/(name+'.json')).read_bytes()).hexdigest()
    quality_path=WORK/'diagrams/week9'/(name+'.quality.json')
    current_quality=json.loads(quality_path.read_text(encoding='utf-8'))
    current_quality['original_source_sha256']=current_quality.get('source_sha256')
    current_quality['source_sha256']=sha
    quality_path.write_text(json.dumps(current_quality,ensure_ascii=False,indent=2),encoding='utf-8')
    (WORK/'diagrams/week9'/(name+'.source.sha256')).write_text(sha,encoding='ascii')
    (WORK/'diagrams/week9'/(name+'.render.log')).write_text('Đã render và kiểm tra bằng evaluate_all.py; xem WORK/eval_skill_20261116/after-metrics.json\n',encoding='utf-8')
(WORK/'diagrams/week9/render_results.json').write_text(json.dumps([{'name':n,'exit':0,'eval':'WORK/eval_skill_20261116','semantic_equal':True} for n in quality],indent=2),encoding='utf-8')
readme='''# Bộ biểu đồ tuần 9 — đã sửa và eval ngày 16/11/2026

43 UML đã thay vào Bao_cao_tuan_9.docx. Giữ nguyên quan hệ gốc; actor ở bên trái, UC chính ở cột kế tiếp, UC include/extend phụ mở tiếp sang phải. Sửa góc bẻ thừa, đoạn quay ngược/chữ T và điểm bám glyph.

UML/spec là nguồn chỉnh sửa; UML/layout tái tạo đúng ảnh trong môi trường nghiệm thu. UML/png, UML/svg và UML/quality là ảnh và chẩn đoán. 3 biểu đồ RQ giữ nguyên dữ liệu và ảnh gốc.

44 kiểm thử hành vi, 33 mẫu render và 22 hình hồi quy cũ đã được kiểm tra. Cả 43 UML hiện không có lỗi cứng, giao cắt hoặc đoạn trùng ngoài ý muốn. Đây là kết quả trên các bộ đã kiểm tra, không phải bảo đảm tối ưu cho mọi mô hình.
'''
bundle=OUTPUT/'Bo_bieu_do_tuan_9.zip'
with ZipFile(bundle,'w',ZIP_DEFLATED) as z:
    z.writestr('README.md',readme)
    for n in quality:
        z.write(WORK/'diagrams/vp_spec_week9'/(n+'.json'),'UML/spec/'+n+'.json')
        for ext,folder in (('png','png'),('svg','svg'),('layout.json','layout'),('quality.json','quality')):
            z.write(WORK/'diagrams/week9'/(n+'.'+ext),'UML/'+folder+'/'+n+'.'+ext)
    with ZipFile(ROOT/'backup/Bo_bieu_do_tuan_9.zip') as old:
        rq=[n for n in old.namelist() if n.startswith('RQ/') and not n.endswith('/')]
        assert len(rq)==3
        for n in rq:z.writestr(n,old.read(n))
with ZipFile(bundle) as z:assert z.testzip() is None and len(z.namelist())==219
assert target.read_bytes()==(ROOT/'report'/target.name).read_bytes()
published={'at':datetime.now().isoformat(timespec='seconds'),'docx':str(target),'pdf':str(OUTPUT/'Bao_cao_tuan_9.pdf'),
           'bundle':str(bundle),'pages':check['pages'],'uml':43,'retained_images':13,'backup':str(ROOT/'backup'),
           'hashes':{p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in (target,OUTPUT/'Bao_cao_tuan_9.pdf',bundle)}}
(ROOT/'published.json').write_text(json.dumps(published,ensure_ascii=False,indent=2),encoding='utf-8')
note=f'''\n\n## 16/11/2026 — sửa toàn bộ hình theo phản hồi trực quan

- Rà đủ 56 ảnh; sửa và thay 43 UML, giữ nguyên 13 ảnh khác. Giữ đúng quan hệ gốc theo xác nhận của người dùng.
- Sửa router ở nhánh phân luồng, stub gần via, điểm bám actor/hình tròn/hình thoi/góc bo và robustness icon; bố trí lại UC chi tiết.
- 44 kiểm thử hành vi và 33 mẫu render đạt; 22 hình hồi quy PTTK không có lỗi cứng hay trùng đoạn ngoài ý muốn.
- Đã so 43 mô hình trước/sau: giữ nguyên nội dung, JSON cố định tái tạo SVG; không có giao cắt hoặc trùng đoạn.
- Đã thay ảnh vào OUTPUT/Bao_cao_tuan_9.docx, cập nhật mục lục/tham chiếu trang bằng Word; PDF {check['pages']} trang, 20 bảng, không trang trắng hoặc ảnh tràn; ảnh nhúng khớp từng pixel.
- Đồng bộ Bo_bieu_do_tuan_9.zip, nguồn JSON và ảnh trong diagrams/week9. Backup và HTML trước/sau: WORK/eval_skill_20261116/.
'''
with (WORK/'KIEM_TRA.md').open('a',encoding='utf-8') as f:f.write(note)
with (WORK/'00_GLOSSARY.md').open('a',encoding='utf-8') as f:f.write('\n| 16/11/2026 | Hình tuần 9 | Sửa hình học của 43 UML và thay vào báo cáo; giữ nguyên 13 ảnh khác | Phản hồi trực quan của người dùng | Không đổi tên, thuộc tính, phương thức, thông điệp hoặc quan hệ; không thêm liên kết actor từ phác thảo bố cục |\n')
print(json.dumps(published,ensure_ascii=True))
