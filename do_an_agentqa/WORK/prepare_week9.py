from pathlib import Path
import shutil, json, re, ast, difflib
from docx import Document
import fitz

W=Path(__file__).resolve().parent
ARCH=W/'archive_week8'
ARCH.mkdir(exist_ok=True)
for p in W.glob('*'):
    if p.is_file() and p.name != Path(__file__).name and not (ARCH/p.name).exists():
        shutil.copy2(p,ARCH/p.name)
if not (ARCH/'vp_spec').exists():shutil.copytree(W/'diagrams/vp_spec',ARCH/'vp_spec')
A=W/'audit_week9';A.mkdir(exist_ok=True)
d=Document(W.parent/'OUTPUT/Bao_cao_tuan_8.docx')
(A/'word_week8.txt').write_text('\n'.join(f'{i}: {p.text}' for i,p in enumerate(d.paragraphs))+'\n\n'+'\n\n'.join('\n'.join(' | '.join(c.text for c in r.cells) for r in t.rows) for t in d.tables),encoding='utf-8')
pdf=Path('D:/WORK/PTTK/TÀI LIỆU MÔN HỌC/BG HP TTTN 2 CNPM 2020 final.pdf')
if pdf.exists():
    doc=fitz.open(pdf)
    (A/'giao_trinh_tr72_113.txt').write_text('\n'.join(f'\nTRANG PDF {i+1}\n'+doc[i].get_text() for i in range(71,113)),encoding='utf-8')
repo=Path('D:/WORK/AgentQA')
signatures=[]
for p in (repo/'src/agentqa').rglob('*.py'):
    try:tree=ast.parse(p.read_text(encoding='utf-8'))
    except (SyntaxError,UnicodeError):continue
    for c in ast.walk(tree):
        if isinstance(c,ast.ClassDef):
            for f in c.body:
                if isinstance(f,(ast.FunctionDef,ast.AsyncFunctionDef)) and not f.name.startswith('__'):
                    signatures.append({'class':c.name,'method':f.name,'args':ast.unparse(f.args),'returns':ast.unparse(f.returns) if f.returns else None,'source':str(p.relative_to(repo)).replace('\\','/'),'line':f.lineno})
(A/'repo_signatures.json').write_text(json.dumps(signatures,ensure_ascii=False,indent=2),encoding='utf-8')
print('Snapshot, extraction PDF/Word, AST:',len(signatures),'methods')
