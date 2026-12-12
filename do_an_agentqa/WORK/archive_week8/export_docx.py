# -*- coding: utf-8 -*-
"""Xuất file .docx nhiệm vụ tuần 4 (đầu quyển + Chương 1 + Chương 2 + Chương 3 + Kết luận) cho gói do_an_agentqa.

Cấu trúc: bìa (khung viền) → MỤC LỤC (TOC field) → DANH MỤC TỪ VIẾT TẮT →
DANH MỤC HÌNH VẼ → DANH MỤC BẢNG BIỂU → Chương 1–3 → Tài liệu tham khảo.
Đầu quyển đánh số la mã thường, nội dung đánh số Ả Rập từ 1.
Sau khi xuất, mở bằng Word và cập nhật field (Ctrl+A → F9) để mục lục có số trang.
Số trang hình/bảng lấy từ FIG_PAGE_MAP/TBL_PAGE_MAP — cập nhật khi nội dung đổi.

Cách dùng: python export_docx.py
Đầu vào: 03_CHUONG_1.md, 03_CHUONG_2.md, 03_CHUONG_3.md, diagrams/png/*.png
Đầu ra:  <gốc>/do_an_agentqa/OUTPUT/Báo_cáo_tuần_2.docx
"""
from __future__ import annotations

import re
import struct
import sys
from pathlib import Path

from docx import Document
from docx.enum.section import WD_SECTION
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement, parse_xml
from docx.oxml.ns import nsdecls, qn
from docx.shared import Cm, Mm, Pt, RGBColor

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

BASE = Path(__file__).resolve().parent
SLUG = BASE.parent
OUTPUT = SLUG / "OUTPUT" / "Bao_cao_AgentQA_2026.docx"

FONT = "Times New Roman"
BODY_SIZE = Pt(13)
TABLE_SIZE = Pt(12)
SMALL_SIZE = Pt(11)


def set_run_font(run, size=None, bold=None, italic=None, color=None):
    run.font.name = FONT
    run.font.size = size or BODY_SIZE
    if bold is not None:
        run.font.bold = bold
    if italic is not None:
        run.font.italic = italic
    if color is not None:
        run.font.color.rgb = color
    rpr = run._element.get_or_add_rPr()
    rfonts = rpr.get_or_add_rFonts()
    rfonts.set(qn("w:ascii"), FONT)
    rfonts.set(qn("w:hAnsi"), FONT)
    rfonts.set(qn("w:eastAsia"), FONT)
    rfonts.set(qn("w:cs"), FONT)


def style_font(style, size, bold, color=RGBColor(0, 0, 0)):
    style.font.name = FONT
    style.font.size = size
    style.font.bold = bold
    style.font.color.rgb = color
    rpr = style.element.get_or_add_rPr()
    rfonts = rpr.get_or_add_rFonts()
    for key in ("w:ascii", "w:hAnsi", "w:eastAsia", "w:cs"):
        rfonts.set(qn(key), FONT)


def add_page_number_footer(section, fmt="decimal", start=None):
    section.footer.is_linked_to_previous = False
    para = section.footer.paragraphs[0]
    para.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = para.add_run()
    set_run_font(run, size=Pt(11))
    begin = OxmlElement("w:fldChar")
    begin.set(qn("w:fldCharType"), "begin")
    instr = OxmlElement("w:instrText")
    instr.set(qn("xml:space"), "preserve")
    instr.text = "PAGE"
    end = OxmlElement("w:fldChar")
    end.set(qn("w:fldCharType"), "end")
    run._r.append(begin)
    run._r.append(instr)
    run._r.append(end)
    pg_num = OxmlElement("w:pgNumType")
    pg_num.set(qn("w:fmt"), fmt)
    if start is not None:
        pg_num.set(qn("w:start"), str(start))
    section._sectPr.append(pg_num)


def remove_page_border(section):
    sect_pr = section._sectPr
    for existing in sect_pr.findall(qn("w:pgBorders")):
        sect_pr.remove(existing)
    borders = OxmlElement("w:pgBorders")
    borders.set(qn("w:offsetFrom"), "page")
    for edge in ("top", "left", "bottom", "right"):
        element = OxmlElement(f"w:{edge}")
        element.set(qn("w:val"), "none")
        borders.append(element)
    pg_mar = sect_pr.find(qn("w:pgMar"))
    if pg_mar is not None:
        pg_mar.addnext(borders)
    else:
        sect_pr.append(borders)


def setup_document():
    doc = Document()
    normal = doc.styles["Normal"]
    style_font(normal, BODY_SIZE, bold=False)
    normal.paragraph_format.line_spacing = 1.3
    normal.paragraph_format.space_after = Pt(6)

    for name, size in (("Heading 1", Pt(15)), ("Heading 2", Pt(13.5)), ("Heading 3", Pt(13))):
        st = doc.styles[name]
        style_font(st, size, bold=True)
        st.paragraph_format.keep_with_next = True
        st.paragraph_format.space_before = Pt(12)
        st.paragraph_format.space_after = Pt(6)

    section = doc.sections[0]
    section.page_width = Cm(21)
    section.page_height = Cm(29.7)
    section.top_margin = Cm(2)
    section.bottom_margin = Cm(2)
    section.left_margin = Cm(3)
    section.right_margin = Cm(2)
    return doc


def add_centered(doc, text, size=Pt(14), bold=True, space_after=Pt(6)):
    para = doc.add_paragraph()
    para.alignment = WD_ALIGN_PARAGRAPH.CENTER
    para.paragraph_format.space_after = space_after
    run = para.add_run(text)
    set_run_font(run, size=size, bold=bold)
    return para


def add_cover(doc):
    logo = BASE / "diagrams" / "Slide-16_9-1.png"
    add_centered(doc, "HỌC VIỆN CÔNG NGHỆ BƯU CHÍNH VIỄN THÔNG", size=Pt(13), space_after=Pt(2))
    add_centered(doc, "KHOA CÔNG NGHỆ THÔNG TIN 1", size=Pt(13), space_after=Pt(12))
    logo_para = doc.add_paragraph()
    logo_para.alignment = WD_ALIGN_PARAGRAPH.CENTER
    logo_para.paragraph_format.space_after = Pt(14)
    logo_run = logo_para.add_run()
    logo_run.add_picture(str(logo), width=Cm(5.5))
    add_centered(doc, "ĐỒ ÁN TỐT NGHIỆP", size=Pt(42), space_after=Pt(12))
    add_centered(doc, "ĐỀ TÀI", size=Pt(13), space_after=Pt(6))
    add_centered(doc, "XÂY DỰNG NỀN TẢNG KIỂM THỬ WEB TỰ ĐỘNG", size=Pt(16), space_after=Pt(2))
    add_centered(doc, "BẰNG AI AGENT (AGENTQA)", size=Pt(16), space_after=Pt(20))
    add_centered(doc, "Giảng viên hướng dẫn: PGS. TS. Nguyễn Mạnh Hùng", size=Pt(13), space_after=Pt(16))
    add_centered(doc, "Sinh viên thực hiện:", size=Pt(13), space_after=Pt(6))
    add_centered(doc, "1. Hoàng Bảo Phúc  -  MSSV: B22DCCN626", size=Pt(13), space_after=Pt(4))
    add_centered(doc, "2. Hoàng Bình Minh  -  MSSV: B22DCCN530", size=Pt(13), space_after=Pt(4))
    add_centered(doc, "3. Đậu Ngọc Nghĩa  -  MSSV: B22DCCN602", size=Pt(13), space_after=Pt(10))
    add_centered(doc, "Khoá: 2022 – 2027", size=Pt(13), space_after=Pt(4))
    add_centered(doc, "Lớp: HTTT01", size=Pt(13), space_after=Pt(4))


def add_page_border(section):
    sect_pr = section._sectPr
    borders = OxmlElement("w:pgBorders")
    borders.set(qn("w:offsetFrom"), "page")
    for edge in ("top", "left", "bottom", "right"):
        element = OxmlElement(f"w:{edge}")
        element.set(qn("w:val"), "double")
        element.set(qn("w:sz"), "12")
        element.set(qn("w:space"), "24")
        element.set(qn("w:color"), "000000")
        borders.append(element)
    pg_mar = sect_pr.find(qn("w:pgMar"))
    if pg_mar is not None:
        pg_mar.addnext(borders)
    else:
        sect_pr.append(borders)


def add_cover_footer(doc):
    section = doc.sections[0]
    section.footer_distance = Cm(1.5)
    footer = section.footer
    footer.is_linked_to_previous = False
    para = footer.paragraphs[0]
    para.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = para.add_run("Hà Nội 2026")
    set_run_font(run, size=Pt(13))


def add_inline_runs(paragraph, text, size=BODY_SIZE):
    parts = re.split(r"\*\*(.+?)\*\*", text)
    for index, part in enumerate(parts):
        if not part:
            continue
        part = part.replace("`", "")
        run = paragraph.add_run(part)
        set_run_font(run, size=size, bold=(index % 2 == 1))


def add_paragraph(doc, text, size=BODY_SIZE, indent_cm=None):
    para = doc.add_paragraph()
    para.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    if indent_cm is not None:
        para.paragraph_format.left_indent = Cm(indent_cm)
    add_inline_runs(para, text, size=size)
    return para


def png_size_mm(path: Path):
    with open(path, "rb") as handle:
        head = handle.read(33)
    width_px, height_px = struct.unpack(">II", head[16:24])
    dpi = 150.0
    return width_px / dpi * 25.4, height_px / dpi * 25.4


def add_figure(doc, block_lines):
    data = {}
    for line in block_lines:
        if line.lower().startswith("path:"):
            data["path"] = line.split(":", 1)[1].strip()
        elif line.lower().startswith("caption:"):
            data["caption"] = line.split(":", 1)[1].strip()
        elif line.lower().startswith("source:"):
            data["source"] = line.split(":", 1)[1].strip()
        elif line.lower().startswith("scale:"):
            data["scale"] = float(line.split(":", 1)[1].strip())
    image_path = BASE / data["path"]
    width_mm, height_mm = png_size_mm(image_path)
    max_w, max_h = 150.0, 100.0
    scale = min(max_w / width_mm, max_h / height_mm, 1.6) * data.get("scale", 1.0)
    para = doc.add_paragraph()
    para.alignment = WD_ALIGN_PARAGRAPH.CENTER
    para.paragraph_format.keep_with_next = True
    run = para.add_run()
    run.add_picture(str(image_path), width=Mm(width_mm * scale))
    caption = doc.add_paragraph()
    caption.alignment = WD_ALIGN_PARAGRAPH.CENTER
    caption.paragraph_format.keep_together = True
    add_inline_runs(caption, data.get("caption", ""), size=TABLE_SIZE)
    caption.paragraph_format.space_after = Pt(10)


def _no_split_rows(table):
    for idx, row in enumerate(table.rows):
        tr_pr = row._tr.find(qn("w:trPr"))
        if tr_pr is None:
            tr_pr = OxmlElement("w:trPr")
            row._tr.insert(0, tr_pr)
        tr_pr.append(OxmlElement("w:cantSplit"))
        if idx == 0:
            tr_pr.append(OxmlElement("w:tblHeader"))


def add_table(doc, block_lines):
    caption = ""
    source = ""
    widths = None
    size = TABLE_SIZE
    rows = []
    for line in block_lines:
        if line.lower().startswith("caption:"):
            caption = line.split(":", 1)[1].strip()
        elif line.lower().startswith("source:"):
            source = line.split(":", 1)[1].strip()
        elif line.lower().startswith("widths:"):
            widths = [float(x) for x in line.split(":", 1)[1].split(",")]
        elif line.lower().startswith("size:"):
            size = Pt(float(line.split(":", 1)[1]))
        elif line.strip().startswith("|"):
            cells = [c.strip() for c in line.strip().strip("|").split("|")]
            if all(set(c) <= set("-: ") for c in cells):
                continue
            rows.append(cells)
    if caption:
        cap = doc.add_paragraph()
        cap.paragraph_format.keep_with_next = True
        add_inline_runs(cap, caption, size=TABLE_SIZE)
    table = doc.add_table(rows=len(rows), cols=len(rows[0]))
    table.style = "Table Grid"
    table.alignment = 1
    for i, row in enumerate(rows):
        for j, value in enumerate(row):
            cell = table.cell(i, j)
            cell.text = ""
            para = cell.paragraphs[0]
            run = para.add_run(value.replace("`", ""))
            set_run_font(run, size=size, bold=(i == 0))
    if widths and len(widths) == len(rows[0]):
        table.autofit = False
        layout = OxmlElement("w:tblLayout")
        layout.set(qn("w:type"), "fixed")
        table._tbl.tblPr.append(layout)
        for row in table.rows:
            for j, cell in enumerate(row.cells):
                cell.width = Cm(widths[j])
        for j, width in enumerate(widths):
            table.columns[j].width = Cm(width)
    _no_split_rows(table)


def read_block(lines, start):
    """Trả về (loại, nội dung, chỉ số dòng kế tiếp) cho một khối [[FIG]]/[[TABLE]]."""
    kind = lines[start].strip()[2:-2]
    body = []
    index = start + 1
    closing = f"[[/{kind}]]"
    while index < len(lines) and lines[index].strip() != closing:
        body.append(lines[index])
        index += 1
    return kind, body, index + 1


def render_markdown(doc, md_text, title_as_centered=False):
    lines = md_text.splitlines()
    index = 0
    while index < len(lines):
        raw = lines[index]
        line = raw.strip()
        if not line:
            index += 1
            continue
        if line.startswith("[[FIG]]"):
            kind, body, index = read_block(lines, index)
            add_figure(doc, body)
            continue
        if line.startswith("[[TABLE]]"):
            kind, body, index = read_block(lines, index)
            add_table(doc, body)
            continue
        if line.startswith(">"):
            index += 1
            continue
        if line.startswith("[[OL"):
            level = int(line[4])
            text = line[7:].strip()
            para = doc.add_paragraph()
            para.paragraph_format.left_indent = Cm(0.5 * level)
            para.paragraph_format.space_after = Pt(2)
            size = BODY_SIZE if level <= 1 else TABLE_SIZE
            add_inline_runs(para, text, size=size)
            if level <= 1:
                for run in para.runs:
                    run.font.bold = True
            index += 1
            continue
        if line.startswith("### "):
            doc.add_heading(line[4:].strip(), level=3)
            index += 1
            continue
        if line.startswith("## "):
            doc.add_heading(line[3:].strip(), level=(3 if title_as_centered else 2))
            index += 1
            continue
        if line.startswith("# "):
            if title_as_centered:
                add_centered(doc, line[2:].strip(), size=Pt(14))
            else:
                doc.add_page_break()
                doc.add_heading(line[2:].strip(), level=1)
            index += 1
            continue
        if line.startswith("- "):
            para = doc.add_paragraph(style="List Bullet")
            add_inline_runs(para, line[2:].strip())
            index += 1
            continue
        if re.match(r"^\d+\.\s", line):
            para = doc.add_paragraph()
            para.paragraph_format.left_indent = Cm(0.75)
            add_inline_runs(para, line)
            index += 1
            continue
        add_paragraph(doc, line)
        index += 1


ABBREVIATIONS = [
    ("AC", "Acceptance Criterion (Ti\u00eau chu\u1ea9n nghi\u1ec7m thu)"),
    ("AI", "Artificial Intelligence (Tr\u00ed tu\u1ec7 nh\u00e2n t\u1ea1o)"),
    ("API", "Application Programming Interface (Giao di\u1ec7n l\u1eadp tr\u00ecnh \u1ee9ng d\u1ee5ng)"),
    ("CDP", "Chrome DevTools Protocol (Giao th\u1ee9c \u0111i\u1ec1u khi\u1ec3n tr\u00ecnh duy\u1ec7t Chromium)"),
    ("CI", "Continuous Integration (T\u00edch h\u1ee3p li\u00ean t\u1ee5c)"),
    ("CLI", "Command-Line Interface (Giao di\u1ec7n d\u00f2ng l\u1ec7nh)"),
    ("DOM", "Document Object Model (M\u00f4 h\u00ecnh \u0111\u1ed1i t\u01b0\u1ee3ng t\u00e0i li\u1ec7u)"),
    ("E2E", "End-to-End (Ki\u1ec3m th\u1eed \u0111\u1ea7u-cu\u1ed1i)"),
    ("FR", "Functional Requirement (Y\u00eau c\u1ea7u ch\u1ee9c n\u0103ng)"),
    ("JSON", "JavaScript Object Notation (\u0110\u1ecbnh d\u1ea1ng trao \u0111\u1ed5i d\u1eef li\u1ec7u)"),
    ("LLM", "Large Language Model (M\u00f4 h\u00ecnh ng\u00f4n ng\u1eef l\u1edbn)"),
    ("NFR", "Non-Functional Requirement (Y\u00eau c\u1ea7u phi ch\u1ee9c n\u0103ng)"),
    ("PTTK", "Ph\u00e2n t\u00edch v\u00e0 thi\u1ebft k\u1ebf (h\u1ec7 th\u1ed1ng ph\u1ea7n m\u1ec1m)"),
    ("RLS", "Row-Level Security (B\u1ea3o m\u1eadt c\u1ea5p d\u00f2ng trong CSDL)"),
    ("RQ", "Research Question (C\u00e2u h\u1ecfi nghi\u00ean c\u1ee9u: RQ1, RQ2, RQ3)"),
    ("UI", "User Interface (Giao di\u1ec7n ng\u01b0\u1eddi d\u00f9ng)"),
    ("YAML", "YAML Ain't Markup Language (\u0110\u1ecbnh d\u1ea1ng t\u1ec7p c\u1ea5u h\u00ecnh ca ki\u1ec3m th\u1eed)"),
]

FIGURES_TITLES = [
    ("Hình 1.1", "Hình 1.1. Vị trí kiểm thử E2E trong quy trình phát triển phần mềm"),
    ("Hình 1.2", "Hình 1.2. Kiến trúc giải pháp AgentQA"),
    ("Hình 2.1", "Hình 2.1. Kiến trúc Transformer lược giản"),
    ("Hình 2.2", "Hình 2.2. Vòng lặp ReAct: suy luận xen kẽ hành động"),
    ("Hình 2.3", "Hình 2.3. Vòng lặp quan sát – quyết định – hành động – kiểm chứng của AgentQA"),
    ("Hình 2.4", "Hình 2.4. Luồng fan-out và cascade Jev – LLM"),
    ("Hình 2.5", "Hình 2.5. Kiến trúc Playwright"),
    ("Hình 3.1", "Hình 3.1. Sơ đồ ca sử dụng của nền tảng AgentQA"),
    ("Hình 3.2", "Hình 3.2. Kiến trúc tổng thể nền tảng AgentQA"),
    ("Hình 3.3", "Hình 3.3. Biểu đồ lớp tổng thể nền tảng AgentQA"),
    ("Hình 3.4", "Hình 3.4. Sơ đồ trạng thái vòng đời một lần chạy (mô tả vòng đời thực thể Run)"),
    ("Hình 3.5", "Hình 3.5. Biểu đồ lớp chức năng tác giả ca (UC-01)"),
    ("Hình 3.6", "Hình 3.6. Sơ đồ hoạt động UC-01 (người dùng và AgentQA)"),
    ("Hình 3.7", "Hình 3.7. Biểu đồ lớp chức năng chạy ca (UC-02)"),
    ("Hình 3.8", "Hình 3.8. Sơ đồ hoạt động UC-02 (người dùng và AgentQA)"),
    ("Hình 3.9", "Hình 3.9. Biểu đồ lớp chức năng xem bản ghi và vật chứng (UC-03)"),
    ("Hình 3.10", "Hình 3.10. Sơ đồ hoạt động UC-03 (người dùng và AgentQA)"),
    ("Hình 3.11", "Hình 3.11. Biểu đồ lớp chức năng cấu hình chính sách và quan sát (UC-04)"),
    ("Hình 3.12", "Hình 3.12. Sơ đồ hoạt động UC-04 (người dùng và AgentQA)"),
    ("Hình 3.13", "Hình 3.13. Biểu đồ lớp chức năng sinh biến thể và đánh giá phục hồi (UC-05)"),
    ("Hình 3.14", "Hình 3.14. Sơ đồ hoạt động UC-05 (người dùng và AgentQA)"),
    ("Hình 3.15", "Hình 3.15. Biểu đồ lớp chức năng chạy ma trận thí nghiệm (UC-06)"),
    ("Hình 3.16", "Hình 3.16. Sơ đồ hoạt động UC-06 (người dùng và AgentQA)"),
    ("Hình 3.17", "Hình 3.17. Biểu đồ lớp chức năng phân tích và recompute bundle (UC-07)"),
    ("Hình 3.18", "Hình 3.18. Sơ đồ hoạt động UC-07 (người dùng và AgentQA)"),
    ("Hình 3.19", "Hình 3.19. Trình soạn ca với tám bước, validation schema và revision đã promote (UC-01)"),
    ("Hình 3.20", "Hình 3.20. Kết luận lượt chạy với verdict, gate và bảng assertion độc lập (UC-02)"),
    ("Hình 3.21", "Hình 3.21. Theo dõi trực tiếp chuỗi sự kiện theo run_seq của một lượt chạy (UC-02, UC-03)"),
    ("Hình 3.22", "Hình 3.22. Cấu hình bốn route mô hình theo hai cặp dự phòng (UC-04)"),
    ("Hình 3.23", "Hình 3.23. Bản ghi phục hồi định vị kèm guard check và postcondition (UC-05)"),
    ("Hình 3.24", "Hình 3.24. Kết quả một lần chạy ma trận thí nghiệm theo arm và khoảng oracle (UC-06)"),
    ("Hình 3.25", "Hình 3.25. So sánh hai lượt chạy, khác biệt cấu hình hiển thị trước metrics (UC-07)"),
    ("Hình 3.26", "Hình 3.26. Kết quả RQ1: tỉ lệ hoàn thành hybrid so với vision-first kèm khoảng bất định"),
    ("Hình 3.27", "Hình 3.27. Kết quả RQ2: phục hồi đúng, từ chối và phục hồi sai theo arm"),
    ("Hình 3.28", "Hình 3.28. Kết quả RQ3: oracle so với product pass theo arm và false pass của baseline"),
]

TABLES_TITLES = [
    ("B\u1ea3ng 0.1", "B\u1ea3ng 0.1. Ph\u00e2n c\u00f4ng th\u1ef1c hi\u1ec7n c\u1ee7a nh\u00f3m"),
    ("B\u1ea3ng 1.1", "B\u1ea3ng 1.1. T\u1ed5ng h\u1ee3p c\u00e1c web agent v\u00e0 b\u1ed9 d\u1eef li\u1ec7u \u0111\u00e1nh gi\u00e1 ti\u00eau bi\u1ec3u"),
    ("B\u1ea3ng 1.2", "B\u1ea3ng 1.2. T\u1ed5ng h\u1ee3p c\u00e1c h\u01b0\u1edbng ph\u1ee5c h\u1ed3i \u0111\u1ecbnh v\u1ecb ph\u1ea7n t\u1eed"),
    ("B\u1ea3ng 2.1", "B\u1ea3ng 2.1. So s\u00e1nh ba ch\u1ebf \u0111\u1ed9 quan s\u00e1t trang web"),
    ("B\u1ea3ng 2.2", "B\u1ea3ng 2.2. Ba primitive c\u00e2u h\u1ecfi c\u1ee7a Jev"),
    ("B\u1ea3ng 2.3", "B\u1ea3ng 2.3. So s\u00e1nh Selenium, Cypress v\u00e0 Playwright"),
    ("B\u1ea3ng 2.4", "B\u1ea3ng 2.4. C\u00f4ng ngh\u1ec7 s\u1eed d\u1ee5ng trong AgentQA v\u00e0 vai tr\u00f2"),
    ("B\u1ea3ng 3.1", "B\u1ea3ng 3.1. Y\u00eau c\u1ea7u ch\u1ee9c n\u0103ng c\u1ee7a n\u1ec1n t\u1ea3ng AgentQA"),
    ("B\u1ea3ng 3.2", "B\u1ea3ng 3.2. Y\u00eau c\u1ea7u phi ch\u1ee9c n\u0103ng c\u1ee7a n\u1ec1n t\u1ea3ng AgentQA"),
    ("B\u1ea3ng 3.3", "B\u1ea3ng 3.3. T\u00e1c nh\u00e2n v\u00e0 ca s\u1eed d\u1ee5ng ch\u00ednh"),
    ("B\u1ea3ng 3.4", "B\u1ea3ng 3.4. H\u1ee3p \u0111\u1ed3ng d\u1eef li\u1ec7u v\u00e0 port d\u00f9ng chung"),
    ("B\u1ea3ng 3.5", "B\u1ea3ng 3.5. C\u00e1c bi\u1ebfn m\u00f4i tr\u01b0\u1eddng c\u1ea5u h\u00ecnh ch\u00ednh"),
    ("B\u1ea3ng 3.6", "B\u1ea3ng 3.6. Tham s\u1ed1 ch\u1ea1y v\u00e0 m\u00e3 tho\u00e1t"),
    ("B\u1ea3ng 3.7", "B\u1ea3ng 3.7. Ba \u1ee9ng d\u1ee5ng benchmark"),
    ("B\u1ea3ng 3.8", "B\u1ea3ng 3.8. Ma tr\u1eadn th\u1ef1c nghi\u1ec7m v\u00e0 ch\u1ec9 s\u1ed1 \u0111o"),
    ("B\u1ea3ng 3.9", "B\u1ea3ng 3.9. K\u1ebft qu\u1ea3 RQ1"),
    ("B\u1ea3ng 3.10", "B\u1ea3ng 3.10. K\u1ebft qu\u1ea3 RQ2"),
    ("B\u1ea3ng 3.11", "B\u1ea3ng 3.11. K\u1ebft qu\u1ea3 RQ3 v\u00e0 hi\u1ec7u chu\u1ea9n"),
]

# Số trang đầu quyển của hình/bảng, tính từ bản render trước;
# phải cập nhật lại khi nội dung hoặc định dạng làm thay đổi phân trang.
FIG_PAGE_MAP = {}

TBL_PAGE_MAP = {}


def add_toc(doc):
    p_toc = doc.add_paragraph()
    p_toc.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_toc.paragraph_format.space_before = Pt(12)
    p_toc.paragraph_format.space_after = Pt(12)
    run_toc = p_toc.add_run("MỤC LỤC")
    set_run_font(run_toc, size=Pt(15), bold=True)

    p_fld = doc.add_paragraph()
    r_fld = p_fld.add_run()
    r_fld._r.append(parse_xml(f'<w:fldChar {nsdecls("w")} w:fldCharType="begin"/>'))
    r_fld._r.append(
        parse_xml(
            f'<w:instrText {nsdecls("w")} xml:space="preserve"> TOC \\o "1-3" \\h \\z \\u </w:instrText>'
        )
    )
    r_fld._r.append(parse_xml(f'<w:fldChar {nsdecls("w")} w:fldCharType="separate"/>'))
    r_fld._r.append(parse_xml(f'<w:fldChar {nsdecls("w")} w:fldCharType="end"/>'))


def add_abbreviations(doc):
    doc.add_page_break()
    doc.add_heading("DANH MỤC TỪ VIẾT TẮT", level=1)
    table = doc.add_table(rows=len(ABBREVIATIONS) + 1, cols=2)
    table.style = "Table Grid"
    table.alignment = 1
    hdr = table.rows[0].cells
    hdr[0].paragraphs[0].add_run("Từ viết tắt")
    set_run_font(hdr[0].paragraphs[0].runs[0], size=TABLE_SIZE, bold=True)
    hdr[1].paragraphs[0].add_run("Thuật ngữ đầy đủ và giải nghĩa")
    set_run_font(hdr[1].paragraphs[0].runs[0], size=TABLE_SIZE, bold=True)
    for i, (abbr, meaning) in enumerate(ABBREVIATIONS, start=1):
        cells = table.rows[i].cells
        cells[0].paragraphs[0].add_run(abbr)
        set_run_font(cells[0].paragraphs[0].runs[0], size=TABLE_SIZE, bold=True)
        cells[1].paragraphs[0].add_run(meaning)
        set_run_font(cells[1].paragraphs[0].runs[0], size=TABLE_SIZE, bold=False)
    for row in table.rows:
        row.cells[0].width = Cm(3.5)
        row.cells[1].width = Cm(12.5)
    table.autofit = False
    layout = OxmlElement("w:tblLayout")
    layout.set(qn("w:type"), "fixed")
    table._tbl.tblPr.append(layout)
    _no_split_rows(table)


def add_dotted_entry(doc, title, page_text):
    para = doc.add_paragraph()
    pPr = para._p.get_or_add_pPr()
    pPr.append(
        parse_xml(
            f'<w:tabs {nsdecls("w")}><w:tab w:val="right" w:leader="dot" w:pos="9072"/></w:tabs>'
        )
    )
    para.paragraph_format.space_after = Pt(3)
    para.paragraph_format.line_spacing = 1.15
    run_title = para.add_run(title)
    set_run_font(run_title, size=TABLE_SIZE, bold=False)
    run_tab = para.add_run("\t")
    set_run_font(run_tab, size=TABLE_SIZE, bold=False)
    run_page = para.add_run(page_text)
    set_run_font(run_page, size=TABLE_SIZE, bold=False)
    return para


def add_figures_list(doc, fig_pages):
    doc.add_page_break()
    doc.add_heading("DANH MỤC HÌNH VẼ", level=1)
    for key, title in FIGURES_TITLES:
        add_dotted_entry(doc, title, str(fig_pages.get(key, "")))


def add_tables_list(doc, tbl_pages):
    doc.add_page_break()
    doc.add_heading("DANH MỤC BẢNG BIỂU", level=1)
    for key, title in TABLES_TITLES:
        add_dotted_entry(doc, title, str(tbl_pages.get(key, "")))


def render_chapter_markdown(doc, md_text, is_first=False):
    lines = md_text.splitlines()
    index = 0
    while index < len(lines):
        line = lines[index].strip()
        if not line:
            index += 1
            continue
        if line.startswith("[[FIG]]"):
            kind, body, index = read_block(lines, index)
            add_figure(doc, body)
            continue
        if line.startswith("[[TABLE]]"):
            kind, body, index = read_block(lines, index)
            add_table(doc, body)
            continue
        if line.startswith(">"):
            index += 1
            continue
        if line.startswith("### "):
            doc.add_heading(line[4:].strip(), level=3)
            index += 1
            continue
        if line.startswith("## "):
            doc.add_heading(line[3:].strip(), level=2)
            index += 1
            continue
        if line.startswith("# "):
            title = line[2:].strip().replace("ĐỀ XUẤT", "ĐỀ\u00A0XUẤT")
            heading = doc.add_heading(title, level=1)
            heading.alignment = WD_ALIGN_PARAGRAPH.CENTER
            if not is_first:
                heading.paragraph_format.page_break_before = True
            index += 1
            continue
        if line.startswith("- "):
            para = doc.add_paragraph(style="List Bullet")
            para.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
            para.paragraph_format.right_indent = Cm(0)
            add_inline_runs(para, line[2:].strip())
            index += 1
            continue
        if re.match(r"^\d+\.\s", line):
            para = doc.add_paragraph()
            para.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
            para.paragraph_format.left_indent = Cm(0.75)
            para.paragraph_format.right_indent = Cm(0)
            add_inline_runs(para, line)
            index += 1
            continue
        add_paragraph(doc, line)
        index += 1


REFERENCES = [
    ("Tài liệu tiếng Anh", [
        "Abuelsaad, T., Akkil, D., Kokku, R., et al. (2024). Agent-E: From autonomous web navigation to foundational design principles in agentic systems. arXiv preprint arXiv:2407.13032. (Emergence AI)",
        "Brown, T. B., Mann, B., Ryder, N., et al. (2020). Language models are few-shot learners. Advances in Neural Information Processing Systems 33 (NeurIPS 2020), pages 1877–1901.",
        "Deng, X., Gu, Y., Zheng, B., Chen, S., Stevens, S., Wang, B., Sun, H., and Su, Y. (2023). Mind2Web: Towards a generalist agent for the web. Advances in Neural Information Processing Systems 36 (NeurIPS 2023), pages 28091–28114.",
        "Greshake, K., Abdelnabi, S., Mishra, S., Endres, C., Holz, T., and Fritz, M. (2023). Not what you've signed up for: Compromising real-world LLM-integrated applications with indirect prompt injection. Proceedings of the 16th ACM Workshop on Artificial Intelligence and Security (AISec '23).",
        "He, H., Yao, W., Ma, K., Yu, W., Dai, Y., Zhang, H., Lan, Z., and Yu, D. (2024). WebVoyager: Building an end-to-end web agent with large multimodal models. Proceedings of the 62nd Annual Meeting of the Association for Computational Linguistics (ACL 2024). arXiv:2401.13919.",
        "Jia, Y., and Harman, M. (2011). An analysis and survey of the development of mutation testing. IEEE Transactions on Software Engineering, 37(5), pages 649–678.",
        "Kertusha, I., Assres, G., Duman, O., and Arcuri, A. (2026). A survey on web testing: On the rise of AI and applications in industry. Science of Computer Programming, volume 253, article 103473.",
        "Leotta, M., Clerissi, D., Ricca, F., and Tonella, P. (2016). Robula+: An algorithm for generating robust XPath locators for web testing. Journal of Software: Evolution and Process, 28(3), pages 177–204.",
        "Nass, M., Alégroth, E., Feldt, R., Leotta, M., and Ricca, F. (2023). Similarity-based web element localization for robust test automation. ACM Transactions on Software Engineering and Methodology, 32(3), article 75, 30 pages.",
        "Nass, M., Alégroth, E., and Feldt, R. (2024). Improving web element localization by using a large language model. Software Testing, Verification and Reliability, article e1893. DOI: 10.1002/stvr.1893.",
        "Nguyen, V., To, T., and Diep, G.-H. (2021). Generating and selecting resilient and maintainable locators for web automated testing. Software Testing, Verification and Reliability, 31(3), article e1760.",
        "Parry, O., Kapfhammer, G. M., Hilton, M., and McMinn, P. (2021). A survey of flaky tests. ACM Transactions on Software Engineering and Methodology, 31(1), article 17.",
        "Vaswani, A., Shazeer, N., Parmar, N., Uszkoreit, J., Jones, L., Gomez, A. N., Kaiser, Ł., and Polosukhin, I. (2017). Attention is all you need. Advances in Neural Information Processing Systems 30 (NIPS 2017), pages 5998–6008.",
        "Xue, T., Qi, W., Shi, T., Song, C. H., Gou, B., Song, D., Sun, H., and Su, Y. (2025). An illusion of progress? Assessing the current state of web agents. arXiv preprint arXiv:2504.01382.",
        "Yandrapally, R., and Mesbah, A. (2021). Mutation analysis for assessing end-to-end web tests. 2021 IEEE International Conference on Software Maintenance and Evolution (ICSME), pages 183–194. DOI: 10.1109/ICSME52107.2021.00023.",
        "Yao, S., Zhao, J., Yu, D., Du, N., Shafran, I., Narasimhan, K., and Cao, Y. (2023). ReAct: Synergizing reasoning and acting in language models. The Eleventh International Conference on Learning Representations (ICLR 2023). arXiv:2210.03629.",
        "Zheng, B., Gou, B., Kil, J., Sun, H., and Su, Y. (2024). GPT-4V(ision) is a generalist web agent, if grounded. arXiv preprint arXiv:2401.01614.",
        "Zhou, S., Xu, F. F., Zhu, H., Zhou, X., Lo, R., Sridhar, A., Cheng, X., Ou, T., Bisk, Y., Fried, D., Alon, U., and Neubig, G. (2024). WebArena: A realistic web environment for building autonomous agents. The Twelfth International Conference on Learning Representations (ICLR 2024). arXiv:2307.13854.",
    ]),
    ("Tài liệu tiếng Việt", [
        "Vũ Công Minh. Kiểm thử ứng dụng trên nền Web bằng công cụ Selenium. Đồ án tốt nghiệp, Trường Đại học Quản lý và Công nghệ Hải Phòng. Lưu trữ tại: https://lib.hpu.edu.vn/jspui/bitstream/123456789/30602/1/Vu-Cong-Minh-CT1801.pdf",
        "Thủ tướng Chính phủ (2021). Quyết định số 127/QĐ-TTg ngày 26/01/2021 ban hành Chiến lược quốc gia về nghiên cứu, phát triển và ứng dụng trí tuệ nhân tạo đến năm 2030. Hà Nội.",
    ]),
    ("Các trang web", [
        "Anthropic (2024). Introducing computer use, a new Claude 3.5 Sonnet, and Claude 3.5 Haiku. https://www.anthropic.com/news/3-5-models-and-computer-use",
        "browser-use (2024). Browser Use — GitHub repository. https://github.com/browser-use/browser-use",
        "Cypress (n.d.). Why Cypress? https://docs.cypress.io/guides/overview/why-cypress",
        "FPT Software (2024). FPT Software included in The Continuous Automation and Testing Services Landscape Report by Leading Independent Research Firm. Business Wire, 24/01/2024. https://www.businesswire.com/news/home/20240124795877/en/",
        "Katalon (n.d.). Self-healing test automation: A practical guide. https://katalon.com/resources-center/blog/self-healing-test-automation",
        "Micco, J. (2016). Flaky tests at Google and how we mitigate them. Google Testing Blog. https://testing.googleblog.com/2016/05/flaky-tests-at-google-and-how-we.html",
        "Microsoft (n.d.). Playwright documentation. https://playwright.dev/docs/intro",
        "OpenAI (2025). Computer-Using Agent. https://openai.com/index/computer-using-agent",
        "OpenRouter (2026). Jev documentation — TypeSafe decision model via OpenCode Zen. https://opencode.ai/zen",
        "Selenium (n.d.). The Selenium browser automation project. https://www.selenium.dev/documentation/",
        "TMA Solutions (n.d.). How AI is reshaping the future of automation testing. https://www.tmasolutions.com/insights/how-ai-is-reshaping-the-future-of-automation-testing",
        "Testing.vn (n.d.). Playwright là gì? Trợ thủ đắc lực cho kiểm thử tự động. https://www.testing.vn/playwright-la-gi",
        "TypeSafe (2026). Jev documentation. https://docs.typesafe.ai",
    ]),
]


def add_references(doc):
    heading = doc.add_heading("TÀI LIỆU THAM KHẢO", level=1)
    heading.alignment = WD_ALIGN_PARAGRAPH.CENTER
    heading.paragraph_format.page_break_before = True
    number = 1
    for group_name, entries in REFERENCES:
        para = doc.add_paragraph()
        para.paragraph_format.space_before = Pt(10)
        run = para.add_run(group_name)
        set_run_font(run, size=BODY_SIZE, bold=True, italic=False)
        for entry in entries:
            p = doc.add_paragraph()
            p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
            p.paragraph_format.left_indent = Cm(0.75)
            p.paragraph_format.first_line_indent = Cm(-0.75)
            p.paragraph_format.space_after = Pt(3)
            add_inline_runs(p, f"{number}. {entry}", size=TABLE_SIZE)
            number += 1


def main():
    doc = setup_document()
    add_cover(doc)
    add_page_border(doc.sections[0])
    add_cover_footer(doc)

    front_section = doc.add_section(WD_SECTION.NEW_PAGE)
    front_section.page_width = Cm(21)
    front_section.page_height = Cm(29.7)
    front_section.top_margin = Cm(2)
    front_section.bottom_margin = Cm(2)
    front_section.left_margin = Cm(3)
    front_section.right_margin = Cm(2)
    remove_page_border(front_section)
    add_page_number_footer(front_section, fmt="lowerRoman", start=1)

    add_toc(doc)
    add_abbreviations(doc)
    add_figures_list(doc, FIG_PAGE_MAP)
    add_tables_list(doc, TBL_PAGE_MAP)

    main_section = doc.add_section(WD_SECTION.NEW_PAGE)
    main_section.page_width = Cm(21)
    main_section.page_height = Cm(29.7)
    main_section.top_margin = Cm(2)
    main_section.bottom_margin = Cm(2)
    main_section.left_margin = Cm(3)
    main_section.right_margin = Cm(2)
    remove_page_border(main_section)
    add_page_number_footer(main_section, fmt="decimal", start=1)

    mo_md = (BASE / "03_MO_DAU.md").read_text(encoding="utf-8")
    ch1_md = (BASE / "03_CHUONG_1.md").read_text(encoding="utf-8")
    ch2_md = (BASE / "03_CHUONG_2.md").read_text(encoding="utf-8")
    ch3_md = (BASE / "03_CHUONG_3.md").read_text(encoding="utf-8")
    kl_md = (BASE / "03_KET_LUAN.md").read_text(encoding="utf-8")

    render_chapter_markdown(doc, mo_md, is_first=True)
    render_chapter_markdown(doc, ch1_md, is_first=False)
    render_chapter_markdown(doc, ch2_md, is_first=False)
    render_chapter_markdown(doc, ch3_md, is_first=False)
    render_chapter_markdown(doc, kl_md, is_first=False)
    add_references(doc)

    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    doc.save(str(OUTPUT))

    check = Document(str(OUTPUT))
    headings = [p.text for p in check.paragraphs if p.style.name.startswith("Heading")]
    images = len(check.inline_shapes)
    tables = len(check.tables)
    print(f"OUTPUT: {OUTPUT}")
    print(f"Kích thước: {OUTPUT.stat().st_size} bytes")
    print(f"Số đoạn: {len(check.paragraphs)} | Số hình: {images} | Số bảng: {tables}")
    print(f"Số heading: {len(headings)}")
    for h in headings:
        print("  -", h)


if __name__ == "__main__":
    main()
