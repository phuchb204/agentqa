from pathlib import Path
from zipfile import ZipFile
from io import BytesIO
import hashlib,json
from PIL import Image
from lxml import etree as E

ROOT=Path(__file__).resolve().parent
ns={'w':'http://schemas.openxmlformats.org/wordprocessingml/2006/main',
    'a':'http://schemas.openxmlformats.org/drawingml/2006/main',
    'r':'http://schemas.openxmlformats.org/officeDocument/2006/relationships',
    'wp':'http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing'}
def fingerprint(blob):
    im=Image.open(BytesIO(blob)).convert('RGB')
    return (im.size,hashlib.sha256(im.tobytes()).hexdigest())
names={p.stem for p in (ROOT/'backup/spec').glob('*.json')}
by_digest={fingerprint((ROOT/'backup/rendered'/(name+'.png')).read_bytes()):name for name in names}
out=ROOT/'before_docx';out.mkdir(exist_ok=True)
rows=[]
with ZipFile(ROOT/'backup/Bao_cao_tuan_9.docx') as z:
    d=E.fromstring(z.read('word/document.xml'))
    rels={x.get('Id'):x.get('Target') for x in E.fromstring(z.read('word/_rels/document.xml.rels'))}
    for i,inline in enumerate(d.findall('.//wp:inline',ns),1):
        blip=inline.find('.//a:blip',ns);target=rels[blip.get('{'+ns['r']+'}embed')]
        media='word/'+target if not target.startswith('/') else target.lstrip('/')
        blob=z.read(media)
        para=next(x for x in inline.iterancestors() if x.tag=='{'+ns['w']+'}p')
        nextp=para.getnext()
        while nextp is not None and not ''.join(nextp.itertext()).strip():nextp=nextp.getnext()
        caption=''.join(nextp.xpath('.//w:t/text()',namespaces=ns)) if nextp is not None else ''
        name=by_digest.get(fingerprint(blob))
        (out/f'figure_{i:02d}.png').write_bytes(blob)
        rows.append({'index':i,'caption':caption,'media':media,'uml':name,
                     'old_sha256':hashlib.sha256(blob).hexdigest()})
assert len(rows)==56
assert {r['uml'] for r in rows if r['uml']}==names
assert len([r for r in rows if r['uml']])==43
(ROOT/'inventory.json').write_text(json.dumps(rows,ensure_ascii=False,indent=2),encoding='utf-8')
print(json.dumps({'figures':len(rows),'uml':43,'other':13,'captions':all(r['caption'].startswith('Hình') for r in rows)}))
