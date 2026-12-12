from pathlib import Path
import html,json,math
from PIL import Image,ImageDraw,ImageFont

ROOT=Path(__file__).resolve().parent
rows=json.loads((ROOT/'inventory.json').read_text(encoding='utf-8'))
old=json.loads((ROOT/'before-metrics.json').read_text(encoding='utf-8'))
new=json.loads((ROOT/'after-metrics.json').read_text(encoding='utf-8'))
font=ImageFont.truetype('C:/Windows/Fonts/arial.ttf',18)
cards=[]
for r in rows:
    i=r['index'];n=r['uml'];caption=r['caption'] if i!=1 else 'Logo trang bìa'
    before=f'before_docx/figure_{i:02d}.png';after=f'after/{n}.png' if n else before
    metrics='Giữ nguyên ảnh gốc; đã rà soát hiển thị.'
    if n:
        b,a=old[n]['metrics'],new[n]['metrics']
        metrics=f"Góc bẻ: {b['bends']} → {a['bends']} · Quay ngược: {b['turnbacks']} → {a['turnbacks']} · Giao cắt: {a['crossing_pairs']} · Trùng đường: {a['unintentional_overlap_pairs']} · Đầu nối hở: {a['endpoint_gaps']}"
    cards.append(f'<section data-kind="{"uml" if n else "other"}"><h2>{i}. {html.escape(caption)}</h2><p>{metrics}</p><div class="pair"><figure><figcaption>Trước</figcaption><a href="{before}"><img loading="lazy" src="{before}"></a></figure><figure><figcaption>Sau</figcaption><a href="{after}"><img loading="lazy" src="{after}"></a></figure></div></section>')
page='''<!doctype html><html lang="vi"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Tuần 9: đối chiếu đủ 56 ảnh</title>
<style>body{margin:0;background:#edf1f5;color:#16324a;font:16px/1.5 Arial}main{max-width:1600px;margin:auto;padding:25px}section{background:white;padding:20px;margin:25px 0;border-radius:10px}h2{font-size:20px}.pair{display:grid;grid-template-columns:1fr 1fr;gap:20px}figure{margin:0}figcaption{font-weight:bold}img{width:100%;height:620px;object-fit:contain}a{color:#006086}nav{position:sticky;top:0;background:#edf1f5;padding:15px 0}button{padding:10px 16px;margin-right:10px;cursor:pointer}@media(max-width:800px){.pair{grid-template-columns:1fr}}</style><main>
<h1>Báo cáo tuần 9 — đối chiếu toàn bộ 56 ảnh</h1><p>43 UML đã sửa; 13 ảnh khác giữ nguyên. Nhấp ảnh để xem đầy đủ. Giữ nguyên tên, lớp, thông điệp và quan hệ gốc; bố cục actor/UC không làm phát sinh quan hệ mới.</p>
<p><a href="../../OUTPUT/Bao_cao_tuan_9.docx">Báo cáo Word</a> · <a href="../../OUTPUT/Bao_cao_tuan_9.pdf">PDF</a> · <a href="KET_QUA_EVAL.md">Báo cáo nghiệm thu</a></p>
<nav><button data-filter="all">Cả 56 ảnh</button><button data-filter="uml">43 UML</button><button data-filter="other">13 ảnh khác</button></nav>
'''+''.join(cards)+'''</main><script>document.querySelectorAll('button').forEach(b=>b.onclick=()=>document.querySelectorAll('section').forEach(s=>s.hidden=b.dataset.filter!=='all'&&s.dataset.kind!==b.dataset.filter))</script></html>'''
(ROOT/'SO_SANH_TRUOC_SAU.html').write_text(page,encoding='utf-8')
for start in range(0,len(rows),6):
    sheet=Image.new('RGB',(1800,1340),'#e8edf2');draw=ImageDraw.Draw(sheet)
    for j,r in enumerate(rows[start:start+6]):
        path=ROOT/'after'/(r['uml']+'.png') if r['uml'] else ROOT/'before_docx'/f"figure_{r['index']:02d}.png"
        im=Image.open(path).convert('RGB');im.thumbnail((580,595));x=j%3*600;y=j//3*670
        sheet.paste(im,(x+(600-im.width)//2,y+58+(595-im.height)//2))
        label=r['uml'] or f"Ảnh {r['index']} — giữ nguyên"
        draw.text((x+10,y+10),f"{r['index']}: {label}",font=font,fill='#16324a')
    sheet.save(ROOT/f'review-all-{start//6+1:02d}.jpg',quality=94)
print('56-image gallery and 10 review sheets written')
