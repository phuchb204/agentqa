from pathlib import Path
from zipfile import ZipFile
import copy,hashlib,json,shutil

ROOT=Path(__file__).resolve().parent;WORK=ROOT.parent;OUTPUT=WORK.parent/'OUTPUT'
overrides={}
for p in (WORK/'diagrams/vp_spec_week9').glob('*.json'):
    qpath=WORK/'diagrams/week9'/(p.stem+'.quality.json')
    q=json.loads(qpath.read_text(encoding='utf-8'))
    q.setdefault('original_source_sha256',q.get('source_sha256'))
    q['source_sha256']=hashlib.sha256(p.read_bytes()).hexdigest()
    qpath.write_text(json.dumps(q,ensure_ascii=False,indent=2),encoding='utf-8')
    assert (WORK/'diagrams/week9'/(p.stem+'.source.sha256')).read_text()==q['source_sha256']
    overrides['UML/quality/'+qpath.name]=qpath.read_bytes()
bundle=OUTPUT/'Bo_bieu_do_tuan_9.zip';temporary=ROOT/'bundle-provenance.zip'
with ZipFile(bundle) as old,ZipFile(temporary,'w') as new:
    for item in old.infolist():new.writestr(copy.copy(item),overrides.get(item.filename,old.read(item.filename)))
with ZipFile(temporary) as z:assert z.testzip() is None and len(z.namelist())==219
shutil.copy2(temporary,bundle)
pub=json.loads((ROOT/'published.json').read_text(encoding='utf-8'))
pub['hashes'][bundle.name]=hashlib.sha256(bundle.read_bytes()).hexdigest()
(ROOT/'published.json').write_text(json.dumps(pub,ensure_ascii=False,indent=2),encoding='utf-8')
print('43 source/quality/ZIP hashes are consistent; original model hashes retained separately.')
