from pathlib import Path
import re,json,hashlib,zipfile,collections
from docx import Document
from PIL import Image,ImageDraw,ImageFont
import pymupdf as fitz
W=Path(__file__).resolve().parent
S=W/'diagrams/vp_spec_week9';R=W/'diagrams/week9';A=W/'audit_week9'
results={'errors':[],'warnings':[],'diagrams':[]}
contracts={}
for p in S.glob('*.json'):
    s=json.loads(p.read_text(encoding='utf-8'));q=json.loads((R/(p.stem+'.quality.json')).read_text(encoding='utf-8'))
    proof=R/(p.stem+'.source.sha256')
    if not proof.exists() or proof.read_text().strip()!=hashlib.sha256(p.read_bytes()).hexdigest():results['errors'].append('stale render '+p.stem)
    results['diagrams'].append({'name':p.stem,'type':s['type'],'errors':q['errors'],'warnings':q['warnings'],'metrics':q['metrics']})
    results['errors'] += [p.stem+': '+x for x in q['errors']]
    results['warnings'] += [p.stem+': '+x for x in q['warnings']]
    for ext in ['png','svg','quality.json','layout.json']:
        if not (R/(p.stem+'.'+ext)).exists():results['errors'].append('missing '+p.stem+'.'+ext)
    for c in s.get('classes',[]):
        old=contracts.setdefault(c['name'],{})
        for op in c.get('ops',[]):
            m=re.fullmatch(r'[+\-#](\w+)\((.*?)\)\s*:\s*(.+)',op)
            if not m:results['errors'].append('signature '+c['name']+' '+op);continue
            name,args,ret=m.groups()
            if args and any(':' not in arg for arg in args.split(',')):results['errors'].append('untyped args '+op)
            if name in old and old[name]!=(args,ret):results['errors'].append('inconsistent '+c['name']+'.'+name)
            old[name]=(args,ret)
for p in S.glob('*.json'):
    s=json.loads(p.read_text(encoding='utf-8'))
    if s['type']=='sequence':
        participants={x['id']:x for x in s['participants']}
        for msg in s['messages']:
            if msg.get('kind')=='return':continue
            name=re.match(r'(\w+)\((.*?)\)',msg['text'])
            target=participants[msg['to']]['name']
            if not name or name[1] not in contracts.get(target,{}):results['errors'].append('undeclared '+p.stem+' '+target+' '+msg['text'])
            elif (len(name[2].split(',')) if name[2] else 0)!=(len(contracts[target][name[1]][0].split(',')) if contracts[target][name[1]][0] else 0):results['errors'].append('arity '+msg['text'])
    elif s['type']=='activity' and p.stem.startswith('h3_uc'):
        for n in s['nodes']:
            m=re.match(r'(\w+)\.(\w+)\(',n.get('name',''))
            if m and m[2] not in contracts.get(m[1],{}):results['errors'].append('undeclared activity '+n['name'])

old=W.parent/'OUTPUT/Bao_cao_tuan_8.docx'
results['week8_sha256']=hashlib.sha256(old.read_bytes()).hexdigest()
assert results['week8_sha256']=='fda5fd8388c2bbfd55c61272ec23287423eb6d4d0debdd127cc8deb8698bf885','week 8 changed'
files=['03_MO_DAU.md','03_CHUONG_1.md','03_CHUONG_2.md','03_CHUONG_3.md','03_KET_LUAN.md']
alltext='\n'.join((W/n).read_text(encoding='utf-8') for n in files)
blocks=re.findall(r'\[\[FIG\]\](.*?)\[\[/FIG\]\]',alltext,re.S)
figcaps=[];umlpaths=set()
for block in blocks:
    fields=dict(re.findall(r'^(path|caption):\s*(.*?)\s*$',block,re.M));figcaps.append(fields['caption'])
    p=W/fields['path']
    if not p.exists():results['errors'].append('missing figure '+str(p))
    if '/week9/' in fields['path'] and p.stem in {x.stem for x in S.glob('*.json')}:umlpaths.add(p.stem)
if len(umlpaths)!=len(list(S.glob('*.json'))):results['errors'].append('unreferenced UML '+str(set(p.stem for p in S.glob('*.json'))-umlpaths))
if len(figcaps)!=len(set(figcaps)):results['errors'].append('duplicate captions')
for token in ['[[FIG]]','[[/FIG]]','[[TABLE]]','[[/TABLE]]']:results[token]=alltext.count(token)

doc=Document(W.parent/'OUTPUT/Bao_cao_tuan_9.docx')
results['docx']={'paragraphs':len(doc.paragraphs),'images':len(doc.inline_shapes),'tables':len(doc.tables),'sections':len(doc.sections)}
with zipfile.ZipFile(W.parent/'OUTPUT/Bao_cao_tuan_9.docx') as z:
    if z.testzip():results['errors'].append('invalid zip')
    xml=z.read('word/document.xml').decode('utf-8')
    results['docx']['bookmarks']=xml.count('<w:bookmarkStart')
    results['docx']['page_refs']=xml.count('PAGEREF')
text='\n'.join(p.text for p in doc.paragraphs)
if re.search(r'^(source:|scale:|\[\[)',text,re.M):results['errors'].append('leaked source markup')
for t in doc.tables:
    if len(t.rows[0].cells)==2 and any('--mode' in c.text for row in t.rows for c in row.cells):
        results['cli_table']=[[c.text for c in row.cells] for row in t.rows]
        if not any('agent|replay|static' in c.text for row in t.rows for c in row.cells):results['errors'].append('CLI alternatives missing')

# Contact sheets are inspection aids; original PNG/SVG assets remain untouched.
font=ImageFont.truetype('C:/Windows/Fonts/arial.ttf',17)
paths=sorted(R.glob('*.png'))
for page in range(0,len(paths),9):
    sheet=Image.new('RGB',(1800,1800),'#eeeeee');dr=ImageDraw.Draw(sheet)
    for j,p in enumerate(paths[page:page+9]):
        im=Image.open(p).convert('RGB');im.thumbnail((570,540))
        x=(j%3)*600;y=(j//3)*600;sheet.paste(im,(x+(600-im.width)//2,y+35));dr.text((x+10,y+8),p.stem,font=font,fill='black')
    sheet.save(A/f'uml_contact_{page//9+1}.png')
(A/'verification.json').write_text(json.dumps(results,ensure_ascii=False,indent=2),encoding='utf-8')
print(json.dumps({k:v for k,v in results.items() if k not in ['diagrams','cli_table']},ensure_ascii=True,indent=2))
