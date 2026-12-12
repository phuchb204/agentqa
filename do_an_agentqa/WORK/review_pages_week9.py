from pathlib import Path
import re,json
import pymupdf as fitz
from PIL import Image,ImageDraw,ImageFont
W=Path(__file__).resolve().parent;R=W/'review_week9';A=W/'audit_week9'
d=fitz.open(R/'Bao_cao_tuan_9.pdf')
font=ImageFont.truetype('C:/Windows/Fonts/arial.ttf',18)
pages=[];issues=[]
for i,p in enumerate(d):
    t=p.get_text();ims=p.get_image_info();lines=[s for s in t.splitlines() if s.strip()]
    if len(t.strip())<5 and not ims:issues.append({'empty_page':i+1})
    for im in ims:
        x0,y0,x1,y1=im['bbox']
        if min(x0,y0)<0 or x1>p.rect.width+.5 or y1>p.rect.height+.5:issues.append({'image_outside':i+1,'bbox':im['bbox']})
    for block in p.get_text('dict')['blocks']:
        if block['type']!=0:continue
        for line in block['lines']:
            for span in line['spans']:
                x0,y0,x1,y1=span['bbox']
                if x0<-.5 or y0<-.5 or x1>p.rect.width+.5 or y1>p.rect.height+.5:issues.append({'text_outside':i+1,'text':span['text']})
    pages.append({'physical':i+1,'page_number':lines[0] if lines else '', 'landscape':p.rect.width>p.rect.height,'images':len(ims),'text_chars':len(t),'image_bboxes':[x['bbox'] for x in ims]})

alltext='\n'.join((W/n).read_text(encoding='utf-8') for n in ['03_MO_DAU.md','03_CHUONG_1.md','03_CHUONG_2.md','03_CHUONG_3.md','03_KET_LUAN.md'])
captions=[x.strip() for x in re.findall(r'^caption:\s*(Hình[^\n]+)',alltext,re.M)]
def norm(t):return re.sub(r'\s+','',t)
page_text=[norm(p.get_text()) for p in d]
caption_pages={}
for c in captions:
    matches=[i+1 for i,t in enumerate(page_text) if i>=8 and norm(c) in t]
    actual=[i for i in matches if pages[i-1]['images']]
    if not actual:issues.append({'caption_missing_or_separated':c,'matches':matches})
    caption_pages[c]=actual
for start in range(0,len(d),12):
    sheet=Image.new('RGB',(1800,1800),'#eeeeee');dr=ImageDraw.Draw(sheet)
    for j in range(min(12,len(d)-start)):
        i=start+j;pix=d[i].get_pixmap(matrix=fitz.Matrix(.65,.65),alpha=False)
        im=Image.frombytes('RGB',[pix.width,pix.height],pix.samples);im.thumbnail((430,555))
        x=(j%4)*450;y=(j//4)*600;sheet.paste(im,(x+(450-im.width)//2,y+30));dr.text((x+8,y+4),f'PDF {i+1}',font=font,fill='black')
    sheet.save(R/f'pages_contact_{start//12+1}.png')
for n in [1,2,5,38,42,43,46,50,52,57,66,73,len(d)-1]:
    if n<len(d):d[n].get_pixmap(matrix=fitz.Matrix(1.1,1.1),alpha=False).save(R/f'page_{n+1:03}.png')
report={'actual_pdf_pages':len(d),'issues':issues,'caption_pages':caption_pages,'pages':pages}
(A/'pdf_review.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
print(json.dumps({'actual_pdf_pages':len(d),'issues':issues,'figures_with_caption':len(caption_pages)},ensure_ascii=True))
