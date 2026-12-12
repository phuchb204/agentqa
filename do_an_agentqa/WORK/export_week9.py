"""Export reviewed text sources; preserve week-8 output and use real caption page references."""
from pathlib import Path
import importlib.util,re,json
from PIL import Image
from docx import Document
from docx.shared import Mm,Pt,Cm
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.section import WD_SECTION,WD_ORIENT
from docx.oxml import OxmlElement
from docx.oxml.ns import qn

W=Path(__file__).resolve().parent
s=importlib.util.spec_from_file_location('base_export',W/'export_docx.py');m=importlib.util.module_from_spec(s);s.loader.exec_module(m)
m.OUTPUT=W.parent/'OUTPUT/Bao_cao_tuan_9.docx'
FILES=['03_MO_DAU.md','03_CHUONG_1.md','03_CHUONG_2.md','03_CHUONG_3.md','03_KET_LUAN.md']
TEXT='\n'.join((W/n).read_text(encoding='utf-8') for n in FILES)
captions=[x.strip() for x in re.findall(r'^caption:\s*((?:Hình|Bảng)\s+\S+.*)$',TEXT,re.M)]
CAPS={c:('cap_'+str(i),i+500) for i,c in enumerate(captions)}

def caption(doc,text):
    p=doc.add_paragraph();p.alignment=WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.keep_together=True;p.paragraph_format.space_after=Pt(8)
    key,ident=CAPS[text]
    a=OxmlElement('w:bookmarkStart');a.set(qn('w:id'),str(ident));a.set(qn('w:name'),key);p._p.append(a)
    m.add_inline_runs(p,text,size=Pt(12))
    b=OxmlElement('w:bookmarkEnd');b.set(qn('w:id'),str(ident));p._p.append(b)
    return p

def figure(doc,lines):
    data={k.strip():v.strip() for line in lines if ':' in line for k,v in [line.split(':',1)]}
    path=W/data['path'];width,height=Image.open(path).size
    uml=(W/'diagrams/vp_spec_week9'/(path.stem+'.json')).exists()
    # Full-page figures may grow vertically; the week-8 100 mm cap made the letters tiny.
    max_w=160.0;max_h=211.0 if uml else 120.0
    use_landscape=uml and width>1500 and width>height*1.12
    if use_landscape:
        sec=doc.add_section(WD_SECTION.NEW_PAGE)
        sec.orientation=WD_ORIENT.LANDSCAPE;sec.page_width=Cm(29.7);sec.page_height=Cm(21)
        sec.left_margin=Cm(3);sec.right_margin=Cm(2);sec.top_margin=Cm(2);sec.bottom_margin=Cm(2)
        pg=sec._sectPr.find(qn('w:pgNumType'))
        if pg is not None:pg.attrib.pop(qn('w:start'),None)
        max_w,max_h=247.0,145.0
    ratio=min(max_w/width,max_h/height)
    if uml:ratio=min(ratio,0.1443) # 22 px PNG glyphs become approximately 9 pt in the document.
    # Do not enlarge screenshots or original technology pictures without need.
    if not uml:ratio=min(ratio,25.4/120)
    p=doc.add_paragraph();p.alignment=WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.keep_with_next=True;p.paragraph_format.space_after=Pt(2)
    p.paragraph_format.space_before=Pt(0);p.paragraph_format.line_spacing=1
    p.add_run().add_picture(str(path),width=Mm(width*ratio))
    caption(doc,data['caption'])
    if use_landscape:
        sec=doc.add_section(WD_SECTION.NEW_PAGE);sec.orientation=WD_ORIENT.PORTRAIT
        sec.page_width=Cm(21);sec.page_height=Cm(29.7)
        sec.left_margin=Cm(3);sec.right_margin=Cm(2);sec.top_margin=Cm(2);sec.bottom_margin=Cm(2)
        pg=sec._sectPr.find(qn('w:pgNumType'))
        if pg is not None:pg.attrib.pop(qn('w:start'),None)

def table(doc,lines):
    rows=[];cap='';widths=None;size=Pt(11)
    for line in lines:
        if line.startswith('caption:'):cap=line.split(':',1)[1].strip()
        elif line.startswith('size:'):size=Pt(float(line.split(':',1)[1]))
        elif line.startswith('widths:'):widths=[float(x) for x in line.split(':',1)[1].split(',')]
        elif line.strip().startswith('|'):
            cells=[re.sub(r'\\\|','|',c.strip()) for c in re.split(r'(?<!\\)\|',line.strip().strip('|'))]
            if all(set(c)<=set('-: ') for c in cells):continue
            rows.append(cells)
    assert rows and all(len(r)==len(rows[0]) for r in rows),(cap,rows)
    p=caption(doc,cap);p.paragraph_format.keep_with_next=True
    t=doc.add_table(rows=len(rows),cols=len(rows[0]));t.style='Table Grid';t.alignment=1;t.autofit=False
    # Normalize inherited widths to the actual 16 cm body width.
    if not widths or len(widths)!=len(rows[0]):widths=[16/len(rows[0])]*len(rows[0])
    else:widths=[x*16/sum(widths) for x in widths]
    for i,row in enumerate(rows):
        for j,value in enumerate(row):
            cell=t.cell(i,j);cell.width=Cm(widths[j]);p=cell.paragraphs[0]
            p.paragraph_format.space_after=Pt(2);p.paragraph_format.line_spacing=1.05
            r=p.add_run(value.replace('`',''));m.set_run_font(r,size=size,bold=i==0)
    for j,width in enumerate(widths):t.columns[j].width=Cm(width)
    m._no_split_rows(t)

def page_field(p,key):
    r=p.add_run();m.set_run_font(r,size=Pt(11))
    a=OxmlElement('w:fldChar');a.set(qn('w:fldCharType'),'begin');r._r.append(a)
    ins=OxmlElement('w:instrText');ins.set(qn('xml:space'),'preserve');ins.text=' PAGEREF '+key+' \\h ';r._r.append(ins)
    a=OxmlElement('w:fldChar');a.set(qn('w:fldCharType'),'separate');r._r.append(a)
    t=OxmlElement('w:t');t.text='0';r._r.append(t)
    a=OxmlElement('w:fldChar');a.set(qn('w:fldCharType'),'end');r._r.append(a)

def list_caps(doc,prefix,title):
    doc.add_page_break();doc.add_heading(title,level=1)
    for c in captions:
        if c.startswith(prefix):
            p=m.add_dotted_entry(doc,c,'');page_field(p,CAPS[c][0])

m.add_figure=figure;m.add_table=table
m.add_figures_list=lambda doc,pages:list_caps(doc,'Hình','DANH MỤC HÌNH VẼ')
m.add_tables_list=lambda doc,pages:list_caps(doc,'Bảng','DANH MỤC BẢNG BIỂU')
refs=[]
for block in (W/'04_TAI_LIEU_THAM_KHAO.md').read_text(encoding='utf-8').split('## ')[1:]:
    lines=[x for x in block.splitlines() if x.strip()];refs.append((lines[0],lines[1:]))
m.REFERENCES=refs
def toc(doc):
    p=doc.add_paragraph();p.alignment=WD_ALIGN_PARAGRAPH.CENTER
    m.set_run_font(p.add_run('MỤC LỤC'),size=Pt(15),bold=True)
    p=doc.add_paragraph()
    a=OxmlElement('w:bookmarkStart');a.set(qn('w:id'),'9999');a.set(qn('w:name'),'toc_anchor');p._p.append(a)
    b=OxmlElement('w:bookmarkEnd');b.set(qn('w:id'),'9999');p._p.append(b)
m.add_toc=toc
if __name__=='__main__':
    # The only final path this entry point can write is the new week-9 report.
    m.main()
    d=Document(m.OUTPUT)
    # Heading styles inherited Office theme fonts that override their explicit Times New Roman.
    for fonts in d.styles._element.xpath('.//w:rFonts')+d._element.xpath('.//w:rFonts'):
        for key in list(fonts.attrib):
            if key.endswith('Theme'):fonts.attrib.pop(key)
    # Empty intermediary portrait sections between consecutive landscape figures add blank pages.
    content=False;had_break=False
    for elem in list(d._element.body):
        if elem.tag==qn('w:p'):
            visible=bool(elem.xpath('.//w:t') or elem.xpath('.//w:drawing'))
            content=content or visible
            sect=elem.find(qn('w:pPr'))
            sect=None if sect is None else sect.find(qn('w:sectPr'))
            if sect is not None:
                if had_break and not content:d._element.body.remove(elem)
                else:had_break=True
                content=False
        elif elem.tag==qn('w:tbl'):content=True
    # The legacy exporter appends pgNumType instead of replacing it. Normalize duplicates.
    for i,sec in enumerate(d.sections):
        for pg in list(sec._sectPr.findall(qn('w:pgNumType'))):sec._sectPr.remove(pg)
        if i:
            pg=OxmlElement('w:pgNumType');pg.set(qn('w:fmt'),'lowerRoman' if i==1 else 'decimal')
            if i in [1,2]:pg.set(qn('w:start'),'1')
            sec._sectPr.append(pg)
    st=OxmlElement('w:updateFields');st.set(qn('w:val'),'true');d.settings._element.append(st)
    d.save(m.OUTPUT)
    print('Caption bookmarks:',len(CAPS),'references:',sum(len(e) for _,e in refs))
