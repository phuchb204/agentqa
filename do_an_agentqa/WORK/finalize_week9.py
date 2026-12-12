from pathlib import Path
import json,re,shutil,zipfile,hashlib,difflib
from docx import Document
from docx.oxml.ns import qn
W=Path(__file__).resolve().parent
def norm(t):return re.sub(r'\s+',' ',t).strip()
src=W.parent/'OUTPUT/Bao_cao_tuan_9.docx';updated=W/'review_week9/Bao_cao_tuan_9_fields.docx'
a=Document(src);b=Document(updated)
start='MỞ ĐẦU'
def body(d):
    pars=[p.text for p in d.paragraphs]
    i=pars.index(start)
    return [norm(t) for t in pars[i:] if norm(t)]
diff=list(difflib.unified_diff(body(a),body(b),fromfile='authored',tofile='office_fields'))
(W/'audit_week9/final_body_diff.txt').write_text('\n'.join(diff),encoding='utf-8')
assert not diff,'Office conversion changed body paragraphs: inspect final_body_diff.txt'
assert [[norm(c.text) for row in t.rows for c in row.cells] for t in a.tables]==[[norm(c.text) for row in t.rows for c in row.cells] for t in b.tables],'Table content changed'
assert len(b.inline_shapes)==56
with zipfile.ZipFile(updated) as z:
    xml=z.read('word/document.xml').decode('utf-8')
    assert 'TOC ' in xml and 'PAGEREF ' in xml
shutil.copy2(updated,src)

g=W/'00_GLOSSARY.md';s=g.read_text(encoding='utf-8')
marker='\n## 6. Chuẩn tuần 9'
if marker in s:s=s.split(marker)[0]
contracts=json.loads((W/'audit_week9/model_contracts.json').read_text(encoding='utf-8'))
extra='''
## 6. Chuẩn tuần 9 — 15/11/2026

- Các lớp GD, DAO và phương thức tiếng Việt là **giả định thiết kế**, không đồng nhất với lớp Python as-built. Chuẩn chữ ký mô hình là audit_week9/model_contracts.json và diagrams/vp_spec_week9; từng view của cùng lớp phải dùng đúng chữ ký đó.
- Tên thật đã đối chiếu: RunService.submit(request: SubmitRequest): SubmitOutcome; RunWorker.run_once(): WorkerSummary hoặc None; RunWorker.run_until_idle(max_jobs: int = 10): list[WorkerSummary]; AgentRunner.run(): AgentRunOutcome; IdentityPort.resolve/rank theo contracts/ports.py.
- ExecutionStatus là trạng thái thực thi; Verdict là kết luận kiểm chứng; GateResult là kết quả cổng. Không dùng passed/failed của verdict thay enum thực thi. Các trạng thái cuối vẫn được lưu, không có chuyển trạng thái tự xóa record.
- UML dùng String/Float/Boolean và [] làm ký pháp mô hình; khi đối chiếu Python tương ứng str/float/bool và list. None nghĩa là không trả dữ liệu; UUID là định danh. Không thêm tham số giả cho hàm không nhận tham số.
- RunTrace có id và runId; một Run có tối đa một RunTrace tổng hợp trong view rút gọn. ERD dùng unique(runId), quan hệ 0..1. Một TestCase mới có thể chưa có Revision, vì vậy quan hệ 0..*.
- RQ1: sản phẩm đạt hybrid 7/25 = 0,28, vision-first 6/25 = 0,24; oracle 16/25 và 19/25. Chênh lệch sản phẩm 0,04; không đồng nhất với estimate 0,2 trên 5 khóa oracle. Không kết luận tương đương/không kém hơn từ phép ghép cặp bị ghi đè lượt lặp.
- RQ2: bốn nhánh × 15 slot = 60; ba nhánh có phục hồi mỗi nhánh 5 đúng, 5 từ chối, 0 sai; strict_replay không thử phục hồi. Twins tổng 20 slot, 5 mỗi nhánh. RQ3: năm nhánh × 10 slot; giữ riêng product và oracle.
- 43 UML gồm đủ 41 hình cũ và hai view lớp bổ sung 3.7a/3.13a; 3 biểu đồ RQ vẽ từ dữ liệu gốc. Hình chụp thật và hai hình công nghệ trích nguồn không biến thành UML.

### Danh mục lớp và phương thức mô hình

| Lớp | Phương thức chuẩn |
|---|---|
'''
for name,(attrs,ops) in contracts.items():extra+='| '+name+' | '+('; '.join('`'+x.replace('|','hoặc')+'`' for x in ops) if ops else 'Dữ liệu/giá trị')+' |\n'
extra+='''
### Changelog tuần 9

| Ngày | Phần | Thay đổi | Lý do | Ảnh hưởng |
|---|---|---|---|---|
| 15/11/2026 | Toàn quyển | Sửa nhận xét tuần 8; xuất riêng tuần 9 | Người dùng yêu cầu và duyệt kế hoạch | Giữ nguyên file OUTPUT tuần 8 |
| 15/11/2026 | UML | Bổ sung chữ ký, xử lý trước trả về, sửa vai trò/quan hệ, vẽ lại 43 view bằng skill cập nhật | Nhận xét thầy và kiểm tra mô hình | Đồng bộ Ch3, giao tiếp, hoạt động, tuần tự |
| 15/11/2026 | RQ1–RQ3/Kết luận | Sửa chỉ số, mẫu số, diễn giải, biểu đồ và hạn chế | Đếm độc lập 160 slot, đọc thuật toán ghép cặp | Không chạy lại live hoặc sửa repo AgentQA |
| 15/11/2026 | Xuất bản | Sửa bảng escape, danh mục đủ caption, TOC/PAGEREF, số trang qua trang ngang | Kiểm tra Word và PDF phân trang | Bản cuối có field cập nhật sẵn |
'''
g.write_text(s+'\n'+extra,encoding='utf-8')

readme='''# Bộ biểu đồ báo cáo tuần 9

43 biểu đồ UML được dựng bằng bản vp-uml-diagrams đã cập nhật; đây là PNG/SVG kiểu Visual Paradigm và JSON chỉnh sửa được, không phải tệp dự án .vpp.

- UML/spec: mô hình JSON đã chọn.
- UML/png và UML/svg: ảnh xuất.
- UML/layout và UML/quality: bố trí đã giải quyết và chẩn đoán chất lượng.
- RQ: ba biểu đồ thống kê vẽ từ metrics.json của bundle đã đối chiếu; không phải UML.

Không có lỗi cứng, giao cắt hoặc đoạn chồng ngoài ý muốn trong bộ quality cuối. Chữ ký mô hình phải giữ đồng bộ giữa các view. Các lớp GD/DAO tiếng Việt là giả định thiết kế theo Chương 3, không khẳng định có lớp cùng tên trong mã Python.
'''
out=W.parent/'OUTPUT/Bo_bieu_do_tuan_9.zip'
with zipfile.ZipFile(out,'w',zipfile.ZIP_DEFLATED) as z:
    z.writestr('README.md',readme.encode('utf-8'))
    for p in sorted((W/'diagrams/vp_spec_week9').glob('*.json')):
        z.write(p,'UML/spec/'+p.name)
        for ext,folder in [('png','png'),('svg','svg'),('layout.json','layout'),('quality.json','quality')]:
            f=W/'diagrams/week9'/(p.stem+'.'+ext);z.write(f,'UML/'+folder+'/'+f.name)
    for p in (W/'diagrams/week9').glob('h3_*_rq*.png'):z.write(p,'RQ/'+p.name)
with zipfile.ZipFile(out) as z:assert z.testzip() is None
(W/'audit_week9/output_hashes.json').write_text(json.dumps({p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in [src,out]},indent=2),encoding='utf-8')
print('Updated field-cached report, glossary and diagram archive; body/table content unchanged by Office.')
