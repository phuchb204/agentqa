from pathlib import Path
from zipfile import ZipFile
from io import BytesIO
import copy,json,hashlib
from lxml import etree as E
from PIL import Image

ROOT=Path(__file__).resolve().parent
out=ROOT/'report';out.mkdir(exist_ok=True)
rows=json.loads((ROOT/'inventory.json').read_text(encoding='utf-8'))
quality=json.loads((ROOT/'after-metrics.json').read_text(encoding='utf-8'))
assert len(quality)==43 and all(not r['errors'] and r['semantic_equal'] and r['roundtrip_equal'] for r in quality.values())
assert all(r['metrics'][k]==0 for r in quality.values() for k in ('turnbacks','endpoint_gaps','text_collisions','crossing_pairs','unintentional_overlap_pairs'))
ns={'w':'http://schemas.openxmlformats.org/wordprocessingml/2006/main',
    'wp':'http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing',
    'a':'http://schemas.openxmlformats.org/drawingml/2006/main',
    'pic':'http://schemas.openxmlformats.org/drawingml/2006/picture'}
replacements={};geometry=[]
with ZipFile(ROOT/'backup/Bao_cao_tuan_9.docx') as z:
    doc=E.fromstring(z.read('word/document.xml'));body=doc.find('w:body',ns)
    children=list(body)
    inlines=doc.findall('.//wp:inline',ns);assert len(inlines)==56
    for row,inline in zip(rows,inlines):
        if not row['uml']:continue
        name=row['uml'];blob=(ROOT/'after'/(name+'.png')).read_bytes();replacements[row['media']]=blob
        im=Image.open(BytesIO(blob));width,height=im.size
        parent=inline
        while parent.getparent() is not body:parent=parent.getparent()
        index=children.index(parent)
        section=next((node.find('w:pPr/w:sectPr',ns) for node in children[index:]
                      if node.find('w:pPr/w:sectPr',ns) is not None),body.find('w:sectPr',ns))
        size=section.find('w:pgSz',ns);margins=section.find('w:pgMar',ns)
        attr=lambda node,key:int(node.get('{'+ns['w']+'}'+key))
        usable_w=(attr(size,'w')-attr(margins,'left')-attr(margins,'right'))*635
        usable_h=(attr(size,'h')-attr(margins,'top')-attr(margins,'bottom'))*635-25*36000
        scale=min(usable_w/width,usable_h/height,.1443*36000)
        cx,cy=round(width*scale),round(height*scale)
        for ext in (inline.find('wp:extent',ns),inline.find('.//pic:spPr/a:xfrm/a:ext',ns)):
            ext.set('cx',str(cx));ext.set('cy',str(cy))
        geometry.append({'index':row['index'],'uml':name,'width_mm':round(cx/36000,2),'height_mm':round(cy/36000,2),
                         'section_width_mm':round(usable_w/36000,2),'section_height_mm':round((usable_h+25*36000)/36000,2)})
    replacements['word/document.xml']=E.tostring(doc,encoding='UTF-8',xml_declaration=True,standalone=True)
    destination=out/'Bao_cao_tuan_9.docx'
    with ZipFile(destination,'w') as target:
        for item in z.infolist():target.writestr(copy.copy(item),replacements.get(item.filename,z.read(item.filename)))
    with ZipFile(destination) as target:
        assert target.testzip() is None
        assert all(target.read(n)==z.read(n) for n in z.namelist() if n not in replacements)
(out/'geometry.json').write_text(json.dumps(geometry,ensure_ascii=False,indent=2),encoding='utf-8')
print(json.dumps({'staged':str(destination),'replaced':len(geometry),'other_media_unchanged':13}))
