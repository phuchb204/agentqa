from pathlib import Path
from io import BytesIO
from zipfile import ZipFile
import json,re,unicodedata
from lxml import etree as E
from PIL import Image,ImageChops,ImageDraw,ImageFont
from docx import Document
import pymupdf as fitz

HERE=Path(__file__).resolve().parent;ROOT=HERE.parent
rows=json.loads((ROOT/'inventory.json').read_text(encoding='utf-8'))
old=ROOT/'backup/Bao_cao_tuan_9.docx';new=HERE/'Bao_cao_tuan_9.docx'
ns={'a':'http://schemas.openxmlformats.org/drawingml/2006/main','r':'http://schemas.openxmlformats.org/officeDocument/2006/relationships','wp':'http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing'}
with ZipFile(new) as z:
    assert z.testzip() is None
    doc=E.fromstring(z.read('word/document.xml'))
    rels={x.get('Id'):x.get('Target') for x in E.fromstring(z.read('word/_rels/document.xml.rels'))}
    inlines=doc.findall('.//wp:inline',ns);assert len(inlines)==56
    for row,inline in zip(rows,inlines):
        target=rels[inline.find('.//a:blip',ns).get('{'+ns['r']+'}embed')]
        media='word/'+target if not target.startswith('/') else target.lstrip('/')
        current=Image.open(BytesIO(z.read(media))).convert('RGB')
        expected=ROOT/'after'/(row['uml']+'.png') if row['uml'] else ROOT/'before_docx'/f"figure_{row['index']:02d}.png"
        expected=Image.open(expected).convert('RGB')
        assert current.size==expected.size and ImageChops.difference(current,expected).getbbox() is None,row
od,nd=Document(old),Document(new)
norm=lambda text:re.sub(r'\s+',' ',unicodedata.normalize('NFC',text)).strip()
def body(d):
    ps=[norm(p.text) for p in d.paragraphs]
    return [s for s in ps[ps.index('MỞ ĐẦU'):] if s]
assert body(od)==body(nd),'Nội dung thân báo cáo bị thay đổi'
assert [[norm(c.text) for row in t.rows for c in row.cells] for t in od.tables]==[[norm(c.text) for row in t.rows for c in row.cells] for t in nd.tables]
assert len(nd.tables)==20
print('DOCX PASS: 43 UML and 13 retained images pixel-exact; body and 20 tables unchanged',flush=True)
pdf=fitz.open(HERE/'Bao_cao_tuan_9.pdf')
word=json.loads((HERE/'word-render.json').read_text(encoding='utf-8-sig'))
assert len(pdf)==word['pages'],(len(pdf),word['pages'])
texts=[norm(p.get_text()).replace(' ','') for p in pdf]
caption_pages={}
for r in rows[1:]:
    cap=norm(r['caption']).replace(' ','')
    hits=[i for i,t in enumerate(texts) if cap in t and pdf[i].get_images()]
    assert hits,('Thiếu caption hoặc caption không cùng trang ảnh',r['caption'])
    caption_pages[str(r['index'])]=[i+1 for i in hits]
blank=[i+1 for i,p in enumerate(pdf) if not re.sub(r'[\d\s]+','',p.get_text()) and not p.get_images()]
assert not blank,blank
image_pages=[]
for i,p in enumerate(pdf):
    images=p.get_image_info()
    if images:image_pages.append(i)
    for im in images:
        rect=fitz.Rect(im['bbox'])
        assert rect.x0>=-1 and rect.y0>=-1 and rect.x1<=p.rect.width+1 and rect.y1<=p.rect.height+1,('Ảnh tràn trang',i+1,rect)
result={'status':'PASS','pages':len(pdf),'images':56,'uml_replaced':43,'other_images_pixel_equal':13,
        'body_unchanged':True,'tables_unchanged':20,'blank_pages':blank,'caption_pages':caption_pages}
(HERE/'verification.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8')
font=ImageFont.truetype('C:/Windows/Fonts/arial.ttf',18)
for start in range(0,len(image_pages),8):
    sheet=Image.new('RGB',(2000,1600),'#e8edf2');draw=ImageDraw.Draw(sheet)
    for j,idx in enumerate(image_pages[start:start+8]):
        p=pdf[idx];pix=p.get_pixmap(matrix=fitz.Matrix(.8,.8));im=Image.frombytes('RGB',[pix.width,pix.height],pix.samples);im.thumbnail((480,740))
        x=j%4*500;y=j//4*800;sheet.paste(im,(x+(500-im.width)//2,y+40));draw.text((x+10,y+10),f'Trang {idx+1}',font=font,fill='#16324a')
    sheet.save(HERE/f'pages-{start//8+1:02d}.jpg',quality=93)
print(json.dumps({k:v for k,v in result.items() if k!='caption_pages'},ensure_ascii=True))
