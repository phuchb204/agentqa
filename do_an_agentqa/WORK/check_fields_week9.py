from pathlib import Path
from docx import Document
import pymupdf as fitz
import re,json
W=Path(__file__).resolve().parent
d=fitz.open(W/'review_week9/Bao_cao_tuan_9.pdf')
doc=Document(W.parent/'OUTPUT/Bao_cao_tuan_9.docx')
text='\n'.join((W/n).read_text(encoding='utf-8') for n in ['03_MO_DAU.md','03_CHUONG_1.md','03_CHUONG_2.md','03_CHUONG_3.md','03_KET_LUAN.md'])
caps=[x.strip() for x in re.findall(r'^caption:\s*((?:Hình|Bảng)[^\n]+)',text,re.M)]
def norm(t):return re.sub(r'\s+','',t)
page_text=[norm(p.get_text()) for p in d]
main_start=next(i for i,p in enumerate(d) if i>5 and 'MỞ ĐẦU' in p.get_text())
footers=[];issues=[]
for i,p in enumerate(d):
    raw=p.get_text(clip=fitz.Rect(0,p.rect.height-60,p.rect.width,p.rect.height)).strip()
    match=re.search(r'^\s*(\d+)[ \t]*$',raw,re.M)
    f=match.group(1) if match else raw
    footers.append(f)
    if i>=main_start and f!=str(i-main_start+1):issues.append({'page_number':i+1,'actual':f,'expected':str(i-main_start+1)})
list_entries={}
for p in doc.paragraphs:
    t=p.text
    for cap in caps:
        if t.startswith(cap) and t!=cap:
            tail=t[len(cap):].strip()
            if re.fullmatch(r'\d+',tail):list_entries[cap]=int(tail)
checks=[]
for cap in caps:
    pages=[i for i,t in enumerate(page_text) if i>=main_start and norm(cap) in t]
    actual=next((i-main_start+1 for i in pages if str(i-main_start+1)==footers[i]),None)
    cached=list_entries.get(cap)
    checks.append({'caption':cap,'cached_page':cached,'actual_page':actual})
    if cached!=actual:issues.append({'caption_field':cap,'cached':cached,'actual':actual})
report={'pages':len(d),'main_start_physical':main_start+1,'body_and_references_pages':len(d)-main_start,'caption_fields_checked':len(checks),'issues':issues,'checks':checks}
(W/'audit_week9/field_checks.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
print(json.dumps({k:v for k,v in report.items() if k!='checks'},ensure_ascii=True))
