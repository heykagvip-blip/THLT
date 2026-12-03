"""
Sinh tệp báo cáo Microsoft Word (.docx) với bố cục 4 chương độc lập,
chuẩn thể thức văn bản học thuật đại học Việt Nam (Times New Roman 13pt, A4, lề 3-2-2-2 cm),
nội dung và ví dụ thiết kế riêng bám sát mã nguồn dự án, không trùng lặp với báo cáo mẫu.
"""

from __future__ import annotations

import os
import docx
from docx import Document
from docx.enum.section import WD_SECTION
from docx.enum.table import WD_ALIGN_VERTICAL, WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement, parse_xml
from docx.oxml.ns import nsdecls, qn
from docx.shared import Cm, Pt, RGBColor

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
ASSETS_DIR = os.path.join(BASE_DIR, "report_assets")
OUTPUT_DOCX = os.path.join(BASE_DIR, "Bao_Cao_Chu_De_2_NFA_Epsilon.docx")

FONT_BODY = "Times New Roman"
FONT_CODE = "Consolas"
BLACK = RGBColor(0, 0, 0)
DARK_GRAY = RGBColor(45, 55, 72)


# =========================================================================
# Định dạng OOXML chuẩn học thuật
# =========================================================================

def set_run_font(run, font_name: str = FONT_BODY, size_pt: float = 13,
                 bold: bool = False, italic: bool = False,
                 color: RGBColor = BLACK) -> None:
    run.font.name = font_name
    run.font.size = Pt(size_pt)
    run.bold = bold
    run.italic = italic
    run.font.color.rgb = color
    rPr = run._element.get_or_add_rPr()
    rFonts = rPr.find(qn("w:rFonts"))
    if rFonts is None:
        rFonts = OxmlElement("w:rFonts")
        rPr.insert(0, rFonts)
    for attr in ("w:ascii", "w:hAnsi", "w:cs", "w:eastAsia"):
        rFonts.set(qn(attr), font_name)


def set_cell_shading(cell, hex_color: str) -> None:
    tcPr = cell._tc.get_or_add_tcPr()
    shd = parse_xml(f'<w:shd {nsdecls("w")} w:fill="{hex_color}"/>')
    tcPr.append(shd)


def set_cell_margins(cell, top: int = 90, bottom: int = 90, left: int = 130, right: int = 130) -> None:
    tcPr = cell._tc.get_or_add_tcPr()
    tcMar = OxmlElement("w:tcMar")
    for m, val in (("top", top), ("bottom", bottom), ("left", left), ("right", right)):
        node = OxmlElement(f"w:{m}")
        node.set(qn("w:w"), str(val))
        node.set(qn("w:type"), "dxa")
        tcMar.append(node)
    tcPr.append(tcMar)


def add_cover_page_border(section) -> None:
    sectPr = section._sectPr
    pgBorders = parse_xml(
        f'<w:pgBorders {nsdecls("w")} w:offsetFrom="text">'
        '<w:top w:val="thinThickSmallGap" w:sz="12" w:space="18" w:color="000000"/>'
        '<w:left w:val="thinThickSmallGap" w:sz="12" w:space="18" w:color="000000"/>'
        '<w:bottom w:val="thinThickSmallGap" w:sz="12" w:space="18" w:color="000000"/>'
        '<w:right w:val="thinThickSmallGap" w:sz="12" w:space="18" w:color="000000"/>'
        '</w:pgBorders>'
    )
    sectPr.append(pgBorders)


def remove_page_border(section) -> None:
    sectPr = section._sectPr
    existing = sectPr.find(qn("w:pgBorders"))
    if existing is not None:
        sectPr.remove(existing)


def add_header_bottom_border(paragraph) -> None:
    pPr = paragraph._p.get_or_add_pPr()
    pBdr = parse_xml(
        f'<w:pBdr {nsdecls("w")}>'
        '<w:bottom w:val="single" w:sz="4" w:space="4" w:color="666666"/>'
        '</w:pBdr>'
    )
    pPr.append(pBdr)


def add_page_number_field(run) -> None:
    fldChar1 = parse_xml(r'<w:fldChar %s w:fldCharType="begin"/>' % nsdecls("w"))
    instrText = parse_xml(r'<w:instrText %s xml:space="preserve"> PAGE </w:instrText>' % nsdecls("w"))
    fldChar2 = parse_xml(r'<w:fldChar %s w:fldCharType="separate"/>' % nsdecls("w"))
    fldChar3 = parse_xml(r'<w:fldChar %s w:fldCharType="end"/>' % nsdecls("w"))
    run._r.append(fldChar1)
    run._r.append(instrText)
    run._r.append(fldChar2)
    run._r.append(fldChar3)


def restart_page_numbering(section, start_at: int = 1) -> None:
    sectPr = section._sectPr
    pgNumType = OxmlElement("w:pgNumType")
    pgNumType.set(qn("w:start"), str(start_at))
    sectPr.append(pgNumType)


class ReportBuilder:
    def __init__(self) -> None:
        self.doc = Document()
        self._configure_base_styles()

    def _configure_base_styles(self) -> None:
        sec = self.doc.sections[0]
        sec.page_width = Cm(21.0)
        sec.page_height = Cm(29.7)
        sec.top_margin = Cm(2.0)
        sec.bottom_margin = Cm(2.0)
        sec.left_margin = Cm(3.0)
        sec.right_margin = Cm(2.0)

        normal = self.doc.styles["Normal"]
        normal.font.name = FONT_BODY
        normal.font.size = Pt(13)
        rPr = normal.element.get_or_add_rPr()
        rFonts = OxmlElement("w:rFonts")
        for attr in ("w:ascii", "w:hAnsi", "w:cs", "w:eastAsia"):
            rFonts.set(qn(attr), FONT_BODY)
        rPr.insert(0, rFonts)

    def add_centered_line(self, text: str, size_pt: float = 13, bold: bool = False,
                          italic: bool = False, space_before: float = 0,
                          space_after: float = 4) -> None:
        p = self.doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        pf = p.paragraph_format
        pf.space_before = Pt(space_before)
        pf.space_after = Pt(space_after)
        pf.line_spacing = 1.3
        r = p.add_run(text)
        set_run_font(r, size_pt=size_pt, bold=bold, italic=italic)

    def add_chapter_heading(self, chapter_num: str, title: str, page_break_before: bool = True) -> None:
        if page_break_before:
            self.doc.add_page_break()
        if chapter_num:
            p_num = self.doc.add_paragraph()
            p_num.alignment = WD_ALIGN_PARAGRAPH.CENTER
            p_num.paragraph_format.space_before = Pt(4)
            p_num.paragraph_format.space_after = Pt(2)
            p_num.paragraph_format.keep_with_next = True
            rn = p_num.add_run(chapter_num)
            set_run_font(rn, size_pt=14, bold=True)

        p = self.doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        pf = p.paragraph_format
        pf.space_before = Pt(2 if chapter_num else 6)
        pf.space_after = Pt(12)
        pf.line_spacing = 1.3
        pf.keep_with_next = True
        r = p.add_run(title)
        set_run_font(r, size_pt=15, bold=True)

    def add_h1(self, text: str) -> None:
        p = self.doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.LEFT
        pf = p.paragraph_format
        pf.space_before = Pt(10)
        pf.space_after = Pt(6)
        pf.line_spacing = 1.35
        pf.keep_with_next = True
        r = p.add_run(text)
        set_run_font(r, size_pt=13.5, bold=True)

    def add_h2(self, text: str) -> None:
        p = self.doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.LEFT
        pf = p.paragraph_format
        pf.space_before = Pt(8)
        pf.space_after = Pt(4)
        pf.line_spacing = 1.35
        pf.keep_with_next = True
        r = p.add_run(text)
        set_run_font(r, size_pt=13, bold=True, italic=True)

    def add_para(self, text: str, indent: bool = True, align=WD_ALIGN_PARAGRAPH.JUSTIFY,
                 space_after: float = 6) -> docx.text.paragraph.Paragraph:
        p = self.doc.add_paragraph()
        p.alignment = align
        pf = p.paragraph_format
        if indent:
            pf.first_line_indent = Cm(1.0)
        pf.space_before = Pt(0)
        pf.space_after = Pt(space_after)
        pf.line_spacing = 1.35
        if text:
            r = p.add_run(text)
            set_run_font(r, size_pt=13)
        return p

    def add_bullet(self, parts: list[tuple]) -> None:
        p = self.doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
        pf = p.paragraph_format
        pf.left_indent = Cm(1.0)
        pf.first_line_indent = Cm(-0.45)
        pf.space_before = Pt(0)
        pf.space_after = Pt(4)
        pf.line_spacing = 1.35
        r_bullet = p.add_run("–  ")
        set_run_font(r_bullet, size_pt=13)
        for item in parts:
            txt = item[0]
            b = item[1] if len(item) > 1 else False
            it = item[2] if len(item) > 2 else False
            fn = item[3] if len(item) > 3 else FONT_BODY
            sz = item[4] if len(item) > 4 else 13
            r = p.add_run(txt)
            set_run_font(r, font_name=fn, size_pt=sz, bold=b, italic=it)

    def add_formula_line(self, formula_text: str) -> None:
        p = self.doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        pf = p.paragraph_format
        pf.space_before = Pt(4)
        pf.space_after = Pt(6)
        pf.line_spacing = 1.3
        r = p.add_run(formula_text)
        set_run_font(r, size_pt=13, italic=True)

    def add_code_block(self, code_text: str, caption: str | None = None) -> None:
        tbl = self.doc.add_table(rows=1, cols=1)
        tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
        cell = tbl.cell(0, 0)
        set_cell_shading(cell, "F6F8FA")
        set_cell_margins(cell, top=110, bottom=110, left=160, right=160)
        tcPr = cell._tc.get_or_add_tcPr()
        borders = parse_xml(
            f'<w:tcBorders {nsdecls("w")}>'
            '<w:top w:val="single" w:sz="4" w:space="0" w:color="D0D7DE"/>'
            '<w:left w:val="single" w:sz="12" w:space="0" w:color="334155"/>'
            '<w:bottom w:val="single" w:sz="4" w:space="0" w:color="D0D7DE"/>'
            '<w:right w:val="single" w:sz="4" w:space="0" w:color="D0D7DE"/>'
            '</w:tcBorders>'
        )
        tcPr.append(borders)

        p = cell.paragraphs[0]
        p.alignment = WD_ALIGN_PARAGRAPH.LEFT
        pf = p.paragraph_format
        pf.space_before = Pt(0)
        pf.space_after = Pt(0)
        pf.line_spacing = 1.15
        r = p.add_run(code_text.strip("\n"))
        set_run_font(r, font_name=FONT_CODE, size_pt=9.5, color=DARK_GRAY)

        if caption:
            cp = self.doc.add_paragraph()
            cp.alignment = WD_ALIGN_PARAGRAPH.CENTER
            cp.paragraph_format.space_before = Pt(4)
            cp.paragraph_format.space_after = Pt(8)
            cr = cp.add_run(caption)
            set_run_font(cr, size_pt=12, italic=True)
        else:
            sp = self.doc.add_paragraph()
            sp.paragraph_format.space_before = Pt(0)
            sp.paragraph_format.space_after = Pt(4)

    def add_figure(self, filename: str, caption: str, width_cm: float = 14.5) -> None:
        img_path = os.path.join(ASSETS_DIR, filename)
        p_img = self.doc.add_paragraph()
        p_img.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p_img.paragraph_format.space_before = Pt(6)
        p_img.paragraph_format.space_after = Pt(4)
        p_img.paragraph_format.keep_with_next = True
        run_img = p_img.add_run()
        run_img.add_picture(img_path, width=Cm(width_cm))

        p_cap = self.doc.add_paragraph()
        p_cap.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p_cap.paragraph_format.space_before = Pt(2)
        p_cap.paragraph_format.space_after = Pt(10)
        r_cap = p_cap.add_run(caption)
        set_run_font(r_cap, size_pt=12, italic=True)

    def add_styled_table(self, title_above: str | None, headers: list[str],
                         rows: list[list[str]], col_widths_cm: list[float] | None = None,
                         center_cols: set[int] | None = None) -> None:
        if title_above:
            p_title = self.doc.add_paragraph()
            p_title.alignment = WD_ALIGN_PARAGRAPH.CENTER
            p_title.paragraph_format.space_before = Pt(6)
            p_title.paragraph_format.space_after = Pt(4)
            p_title.paragraph_format.keep_with_next = True
            rt = p_title.add_run(title_above)
            set_run_font(rt, size_pt=12, italic=True)

        tbl = self.doc.add_table(rows=len(rows) + 1, cols=len(headers))
        tbl.style = "Table Grid"
        tbl.alignment = WD_TABLE_ALIGNMENT.CENTER

        hdr_row = tbl.rows[0]
        trPr_h = hdr_row._tr.get_or_add_trPr()
        trPr_h.append(OxmlElement("w:tblHeader"))
        trPr_h.append(OxmlElement("w:cantSplit"))

        for idx, h_text in enumerate(headers):
            c = hdr_row.cells[idx]
            set_cell_shading(c, "EAEEF3")
            set_cell_margins(c, top=90, bottom=90, left=110, right=110)
            c.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
            if col_widths_cm:
                c.width = Cm(col_widths_cm[idx])
            p = c.paragraphs[0]
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            p.paragraph_format.space_before = Pt(2)
            p.paragraph_format.space_after = Pt(2)
            p.paragraph_format.line_spacing = 1.2
            r = p.add_run(h_text)
            set_run_font(r, size_pt=12, bold=True)

        c_set = center_cols or set()
        for r_idx, row_data in enumerate(rows):
            row = tbl.rows[r_idx + 1]
            trPr = row._tr.get_or_add_trPr()
            trPr.append(OxmlElement("w:cantSplit"))
            for c_idx, val in enumerate(row_data):
                c = row.cells[c_idx]
                set_cell_margins(c, top=80, bottom=80, left=110, right=110)
                c.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
                if col_widths_cm:
                    c.width = Cm(col_widths_cm[c_idx])
                p = c.paragraphs[0]
                p.alignment = WD_ALIGN_PARAGRAPH.CENTER if c_idx in c_set else WD_ALIGN_PARAGRAPH.LEFT
                p.paragraph_format.space_before = Pt(2)
                p.paragraph_format.space_after = Pt(2)
                p.paragraph_format.line_spacing = 1.2
                r = p.add_run(val)
                set_run_font(r, size_pt=12)

        sp = self.doc.add_paragraph()
        sp.paragraph_format.space_before = Pt(0)
        sp.paragraph_format.space_after = Pt(6)

    def add_toc_entry(self, label: str, page_hint: str, level: int = 0) -> None:
        p = self.doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.LEFT
        pf = p.paragraph_format
        pf.left_indent = Cm(level * 0.7)
        pf.space_before = Pt(3 if level == 0 else 1)
        pf.space_after = Pt(2)
        pf.line_spacing = 1.25

        pPr = p._p.get_or_add_pPr()
        tabs = OxmlElement("w:tabs")
        tab = OxmlElement("w:tab")
        tab.set(qn("w:val"), "right")
        tab.set(qn("w:leader"), "dot")
        tab.set(qn("w:pos"), str(int(15.8 * 567)))
        tabs.append(tab)
        pPr.append(tabs)

        r1 = p.add_run(label + "\t" + page_hint)
        set_run_font(r1, size_pt=13, bold=(level == 0))


# =========================================================================
# Xây dựng nội dung báo cáo 4 chương độc lập
# =========================================================================

def build_report() -> None:
    rb = ReportBuilder()
    doc = rb.doc

    # ---------------------------------------------------------------------
    # SECTION 1: TRANG BÌA
    # ---------------------------------------------------------------------
    cover_sec = doc.sections[0]
    add_cover_page_border(cover_sec)

    rb.add_centered_line("[TÊN CƠ QUAN CHỦ QUẢN / ĐẠI HỌC]", size_pt=13, bold=True, space_before=8, space_after=2)
    rb.add_centered_line("[TÊN TRƯỜNG / KHOA CÔNG NGHỆ THÔNG TIN]", size_pt=13.5, bold=True, space_after=24)
    rb.add_centered_line("─────────  *  ─────────", size_pt=12, space_after=40)

    rb.add_centered_line("TIỂU LUẬN / BÁO CÁO ĐỒ ÁN MÔN HỌC", size_pt=14, bold=True, space_after=4)
    rb.add_centered_line("LÝ THUYẾT TÍNH TOÁN (TIN HỌC LÝ THUYẾT)", size_pt=13.5, bold=True, space_after=36)

    rb.add_centered_line("ĐỀ TÀI – CHỦ ĐỀ 2", size_pt=13.5, bold=True, space_after=8)
    rb.add_centered_line(
        "XÂY DỰNG ÔTÔMAT HỮU HẠN KHÔNG ĐƠN ĐỊNH\nCÓ DỊCH CHUYỂN ε (NFA-ε) VÀ KIỂM TRA\nBÀI TOÁN THUỘC NGÔN NGỮ CỦA CHUỖI",
        size_pt=16, bold=True, space_after=42
    )

    # Khối thông tin giảng viên & sinh viên thực hiện căn giữa gọn gàng
    info_tbl = doc.add_table(rows=4, cols=2)
    info_tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    info_rows = [
        ("Giảng viên hướng dẫn:", "[Học hàm, học vị – Họ và tên giảng viên]"),
        ("Sinh viên / Nhóm thực hiện:", "1. [Họ và tên SV 1] – MSSV: [...........]"),
        ("", "2. [Họ và tên SV 2] – MSSV: [...........]"),
        ("Lớp / Học phần:", "[Mã lớp học phần]"),
    ]
    for idx, (k, v) in enumerate(info_rows):
        row = info_tbl.rows[idx]
        c0, c1 = row.cells[0], row.cells[1]
        c0.width = Cm(5.4)
        c1.width = Cm(8.6)
        for c in (c0, c1):
            set_cell_margins(c, top=55, bottom=55, left=60, right=60)
        p0 = c0.paragraphs[0]
        p0.paragraph_format.space_after = Pt(2)
        r0 = p0.add_run(k)
        set_run_font(r0, size_pt=13, bold=True)
        p1 = c1.paragraphs[0]
        p1.paragraph_format.space_after = Pt(2)
        r1 = p1.add_run(v)
        set_run_font(r1, size_pt=13)

    rb.add_centered_line("[Địa danh], năm 2026", size_pt=13, italic=True, space_before=66, space_after=0)

    # ---------------------------------------------------------------------
    # SECTION 2: NỘI DUNG BÁO CÁO
    # ---------------------------------------------------------------------
    main_sec = doc.add_section(WD_SECTION.NEW_PAGE)
    main_sec.page_width = Cm(21.0)
    main_sec.page_height = Cm(29.7)
    main_sec.top_margin = Cm(2.0)
    main_sec.bottom_margin = Cm(2.0)
    main_sec.left_margin = Cm(3.0)
    main_sec.right_margin = Cm(2.0)
    remove_page_border(main_sec)
    main_sec.header.is_linked_to_previous = False
    main_sec.footer.is_linked_to_previous = False
    restart_page_numbering(main_sec, start_at=1)

    # Header mảnh gọn
    hp = main_sec.header.paragraphs[0]
    hp.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    hr = hp.add_run("Chủ đề 2: Xây dựng NFA-ε và kiểm tra chuỗi thuộc ngôn ngữ")
    set_run_font(hr, size_pt=10.5, italic=True, color=DARK_GRAY)
    add_header_bottom_border(hp)

    # Footer đánh số trang
    fp = main_sec.footer.paragraphs[0]
    fp.alignment = WD_ALIGN_PARAGRAPH.CENTER
    fr = fp.add_run("Trang ")
    set_run_font(fr, size_pt=11)
    fr_num = fp.add_run()
    set_run_font(fr_num, size_pt=11)
    add_page_number_field(fr_num)

    # --- MỤC LỤC & DANH MỤC ---
    rb.add_chapter_heading("", "MỤC LỤC", page_break_before=False)
    toc = [
        ("LỜI MỞ ĐẦU", "2", 0),
        ("CHƯƠNG 1. TỔNG QUAN BÀI TOÁN VÀ CƠ SỞ LÝ THUYẾT", "3", 0),
        ("1.1. Bối cảnh bài toán và mục tiêu thực hiện", "3", 1),
        ("1.2. Mô hình toán học của ôtômat hữu hạn có dịch chuyển rỗng (NFA-ε)", "3", 1),
        ("1.3. Phép toán bao đóng ε và điều kiện đoán nhận chuỗi", "4", 1),
        ("1.4. Phương pháp biên dịch biểu thức chính quy sang NFA-ε của Thompson", "6", 1),
        ("CHƯƠNG 2. PHÂN TÍCH VÀ THIẾT KẾ GIẢI THUẬT", "8", 0),
        ("2.1. Kiến trúc mô-đun và cấu trúc dữ liệu biểu diễn ôtômat", "8", 1),
        ("2.2. Giải thuật tính bao đóng ε khử chu trình và mô phỏng vết trạng thái", "9", 1),
        ("2.3. Giải thuật phân tích cú pháp biểu thức chính quy và dựng mảnh Thompson", "11", 1),
        ("2.4. Thiết kế tệp đặc tả văn bản và kiểm soát lỗi dữ liệu đầu vào", "12", 1),
        ("CHƯƠNG 3. CÀI ĐẶT GIAO DIỆN VÀ TRỰC QUAN HOÁ ĐỒ THỊ", "14", 0),
        ("3.1. Bố cục không gian làm việc trên Tkinter", "14", 1),
        ("3.2. Giải thuật xếp tầng DAG và định tuyến đường cong Bézier tránh chồng cạnh", "14", 1),
        ("3.3. Cơ chế kéo thả đỉnh, điều khiển chạy từng bước và kiểm tra theo lô", "16", 1),
        ("CHƯƠNG 4. THỰC NGHIỆM, KIỂM THỬ VÀ KẾT LUẬN", "18", 0),
        ("4.1. Kịch bản kiểm thử thực nghiệm và kiểm thử đơn vị tự động", "18", 1),
        ("4.2. Thảo luận kết quả đạt được và giới hạn thực tế", "20", 1),
        ("4.3. Kết luận và hướng phát triển", "20", 1),
        ("TÀI LIỆU THAM KHẢO", "21", 0),
    ]
    for lbl, pg, lvl in toc:
        rb.add_toc_entry(lbl, pg, level=lvl)

    rb.add_h1("Danh mục hình vẽ và bảng biểu")
    sub_list = [
        ("Hình 1.1. NFA-ε nhận dạng hằng số nguyên nhị phân có dấu tuỳ chọn (+|-|ε)(0|1)+", "5"),
        ("Hình 1.2. Bốn quy tắc ghép mảnh cơ sở trong thuật toán Thompson", "7"),
        ("Hình 2.1. Kiến trúc tách tầng giữa lõi giải thuật, giao diện và bộ kiểm thử", "8"),
        ("Hình 3.1. Đồ thị NFA-ε sinh từ biểu thức (a+b)*abb và tập trạng thái sau chuỗi 'abb'", "16"),
        ("Hình 3.2. Đồ thị NFA-ε 6 trạng thái nạp từ tệp nfa_demo.txt khi kiểm tra chuỗi 'abc'", "17"),
        ("Bảng 1.1. Bảng hàm chuyển δ và tập ε-closure(q) của ôtômat Hình 1.1", "5"),
        ("Bảng 4.1. Tổng hợp kết quả kiểm thử xây dựng mô hình và bắt lỗi cú pháp", "18"),
        ("Bảng 4.2. Đối chiếu kết quả lý thuyết và thực nghiệm bài toán kiểm tra chuỗi", "19"),
    ]
    for lbl, pg in sub_list:
        rb.add_toc_entry(lbl, pg, level=1)

    # --- LỜI MỞ ĐẦU ---
    rb.add_chapter_heading("", "LỜI MỞ ĐẦU", page_break_before=True)
    rb.add_para(
        "Trong chương trình đào tạo ngành Khoa học máy tính và Công nghệ thông tin, Lý thuyết tính toán (hay Tin học lý thuyết) "
        "cung cấp nền tảng toán học để trả lời câu hỏi những lớp bài toán nào có thể giải được bằng thuật toán và cần mô hình máy "
        "trừu tượng nào để nhận dạng chúng. Ở tầng đầu tiên của phân cấp Chomsky – lớp ngôn ngữ chính quy – mối quan hệ tương đương "
        "giữa biểu thức chính quy, ôtômat hữu hạn đơn định (DFA) và ôtômat hữu hạn không đơn định (NFA, NFA-ε) không chỉ mang ý nghĩa "
        "chứng minh lý thuyết mà còn là cơ sở trực tiếp của các bộ phân tích từ vựng (lexer) và các thư viện đối sánh mẫu văn bản."
    )
    rb.add_para(
        "Khi làm bài tập trên giấy với các ôtômat kích thước nhỏ từ ba đến năm trạng thái, người học có thể dễ dàng nhìn bằng mắt "
        "để tìm bao đóng rỗng ε-closure và lần theo các cung chuyển. Tuy nhiên, khi xây dựng NFA-ε từ một biểu thức chính quy có nhiều "
        "phép hợp và phép lặp Kleene lồng nhau, số trạng thái tăng lên hơn một chục đỉnh kèm theo nhiều chu trình ε đan chéo; việc tính "
        "tay rất dễ bỏ sót nhánh hoặc nhầm lẫn giữa tập trạng thái trước và sau khi lấy bao đóng. Chính từ nhu cầu trực quan hoá quá trình "
        "biến đổi tập trạng thái đó, nhóm lựa chọn thực hiện Chủ đề 2: xây dựng chương trình mô phỏng việc khởi tạo NFA-ε và kiểm tra "
        "một chuỗi ký tự có thuộc ngôn ngữ của NFA-ε đã cho hay không."
    )
    rb.add_para(
        "Thay vì phụ thuộc vào các gói vẽ đồ thị ngoại vi đòi hỏi cài đặt phức tạp trên máy người dùng, nhóm tự cài đặt toàn bộ từ tầng "
        "cấu trúc dữ liệu ôtômat, bộ phân tích biểu thức chính quy, bộ đọc tệp văn bản đặc tả cho tới thuật toán sắp xếp toạ độ đỉnh và "
        "vẽ cung cong trực tiếp trên thư viện giao diện chuẩn Tkinter của Python. Báo cáo dưới đây trình bày chi tiết từng bước từ cơ sở "
        "toán học tới thiết kế giải thuật và kết quả kiểm chứng thực nghiệm của chương trình."
    )

    # ---------------------------------------------------------------------
    # CHƯƠNG 1
    # ---------------------------------------------------------------------
    rb.add_chapter_heading("CHƯƠNG 1", "TỔNG QUAN BÀI TOÁN VÀ CƠ SỞ LÝ THUYẾT", page_break_before=True)

    rb.add_h1("1.1. Bối cảnh bài toán và mục tiêu thực hiện")
    rb.add_para(
        "Bài toán đặt ra gồm hai phần gắn kết chặt chẽ với nhau. Phần thứ nhất là bài toán biểu diễn và dựng mô hình: từ một đặc tả hình thức "
        "do người dùng cung cấp (dưới dạng bảng chuyển trạng thái lưu trong tệp văn bản, nhập trực tiếp trên biểu mẫu hoặc viết dưới dạng "
        "biểu thức chính quy), chương trình phải tạo lập được cấu trúc NFA-ε hợp lệ trong bộ nhớ và vẽ lại sơ đồ chuyển trạng thái tương ứng. "
        "Phần thứ hai là bài toán thành viên (membership problem): cho trước mô hình NFA-ε M và một chuỗi ký tự w, xác định xem w có thuộc "
        "ngôn ngữ L(M) hay không và chỉ rõ dãy các tập trạng thái mà máy lần lượt đi qua."
    )
    rb.add_para(
        "Để công cụ thực sự phục vụ tốt cho việc học và thuyết trình môn học, nhóm đặt ra bốn yêu cầu cụ thể khi xây dựng: (1) tính toán đúng "
        "bao đóng ε kể cả khi đồ thị chứa chu trình rỗng khép kín; (2) báo lỗi tường minh khi dữ liệu tệp vào sai quy cách hoặc chuỗi thử chứa "
        "ký tự ngoài bảng chữ cái; (3) cho phép tua từng bước đọc ký tự để đối chiếu công thức lý thuyết với hình vẽ trên màn hình; và (4) toàn bộ "
        "chương trình chạy độc lập bằng Python chuẩn mà không cần cài thêm phần mềm thứ ba."
    )

    rb.add_h1("1.2. Mô hình toán học của ôtômat hữu hạn có dịch chuyển rỗng (NFA-ε)")
    rb.add_para(
        "Một ôtômat hữu hạn không đơn định có dịch chuyển ε (NFA-ε) được định nghĩa hình thức bởi một bộ năm thành phần:"
    )
    rb.add_formula_line("M = (Q, Σ, δ, q₀, F)")
    rb.add_para("Ý nghĩa toán học của từng ký hiệu trong bộ năm được xác định như sau:", indent=False)
    rb.add_bullet([("Q", True), (" là tập hợp hữu hạn, khác rỗng các trạng thái nội tại của máy.", False)])
    rb.add_bullet([("Σ", True), (" là bảng chữ cái đầu vào hữu hạn; ký hiệu chuỗi rỗng ", False), ("ε", False, True), (" được quy ước không thuộc ", False), ("Σ", False, True), (".", False)])
    rb.add_bullet([("δ", True), (" là hàm chuyển trạng thái có miền xác định và miền giá trị ", False), ("δ : Q × (Σ ∪ {ε}) → P(Q)", False, True), (", với ", False), ("P(Q)", False, True), (" là tập luỹ thừa gồm mọi tập con của Q. Khác với DFA (nơi mỗi cặp trạng thái – ký tự cho tối đa một trạng thái kế tiếp), hàm δ của NFA-ε có thể trả về tập rỗng ∅ hoặc nhiều trạng thái đích cùng lúc, đồng thời cho phép chuyển trạng thái qua nhãn ε mà không đọc ký tự đầu vào.", False)])
    rb.add_bullet([("q₀ ∈ Q", True), (" là trạng thái khởi đầu duy nhất của ôtômat.", False)])
    rb.add_bullet([("F ⊆ Q", True), (" là tập hợp các trạng thái kết thúc (hay trạng thái chấp nhận).", False)])

    rb.add_h1("1.3. Phép toán bao đóng ε và điều kiện đoán nhận chuỗi")
    rb.add_para(
        "Vì máy có thể tự dịch chuyển qua một chuỗi liên tiếp các cung nhãn ε tại bất kỳ thời điểm nào mà không tiêu thụ ký tự trên băng vào, "
        "việc theo dõi hoạt động của NFA-ε luôn đi kèm phép toán bao đóng epsilon, ký hiệu ε-closure. Với một trạng thái đơn lẻ q ∈ Q, tập "
        "ε-closure(q) bao gồm mọi trạng thái đạt tới được từ q bằng đường đi chỉ gồm các cung ε (kể cả đường đi độ dài 0), được xác định đệ quy:"
    )
    rb.add_bullet([("Bước cơ sở: ", False), ("q ∈ ε-closure(q)", False, True), (".", False)])
    rb.add_bullet([("Bước quy nạp: Nếu đã có ", False), ("p ∈ ε-closure(q)", False, True), (" và ", False), ("r ∈ δ(p, ε)", False, True), (" thì ", False), ("r ∈ ε-closure(q)", False, True), (".", False)])
    rb.add_para(
        "Khi mở rộng cho một tập trạng thái S ⊆ Q, ta định nghĩa ε-closure(S) = ⋃_{q ∈ S} ε-closure(q); đặc biệt ε-closure(∅) = ∅. "
        "Đồng thời, ký hiệu phép dịch chuyển trực tiếp một bước từ tập trạng thái S qua ký tự thực a ∈ Σ là:"
    )
    rb.add_formula_line("move(S, a) = ⋃ (p ∈ S) δ(p, a)")

    rb.add_para(
        "Từ hai phép toán trên, hàm chuyển trạng thái mở rộng δ* : Q × Σ* → P(Q) mô tả tập trạng thái đạt được từ q sau khi đọc chuỗi w ∈ Σ* "
        "được xây dựng quy nạp theo cấu trúc của chuỗi w:"
    )
    rb.add_bullet([("Khi ", False), ("w = ε", False, True), (" (chuỗi rỗng độ dài 0): ", False), ("δ*(q, ε) = ε-closure({q})", False, True), (".", False)])
    rb.add_bullet([("Khi ", False), ("w = u·a", False, True), (" với tiền tố ", False), ("u ∈ Σ*", False, True), (" và ký tự cuối ", False), ("a ∈ Σ", False, True), (": ", False), ("δ*(q, u·a) = ε-closure( move(δ*(q, u), a) )", False, True), (".", False)])

    rb.add_para(
        "Chuỗi w được ôtômat M chấp nhận nếu tồn tại ít nhất một nhánh tính toán từ q₀ đọc hết w và dừng tại một trạng thái thuộc F. Phát biểu "
        "dưới dạng tập hợp, ngôn ngữ được đoán nhận bởi NFA-ε M là:"
    )
    rb.add_formula_line("L(M) = { w ∈ Σ*  |  δ*(q₀, w) ∩ F ≠ ∅ }")

    rb.add_para(
        "Ví dụ minh hoạ: Xét bài toán phân tích từ vựng cho hằng số nguyên nhị phân có dấu tuỳ chọn trong ngôn ngữ lập trình – chuỗi hợp lệ "
        "có thể bắt đầu bằng dấu '+', dấu '-' hoặc bỏ trống phần dấu, theo sau bởi ít nhất một chữ số nhị phân 0 hoặc 1. Ta thiết kế NFA-ε "
        "M₁ = ({q₀, q₁, q₂}, {+, -, 0, 1}, δ, q₀, {q₂}) như trên Hình 1.1, trong đó cung ε từ q₀ sang q₁ diễn tả trực tiếp việc phần dấu có thể vắng mặt."
    )
    rb.add_figure(
        "fig1_signed_binary.png",
        "Hình 1.1. NFA-ε nhận dạng hằng số nguyên nhị phân có dấu tuỳ chọn (+|-|ε)(0|1)+",
        width_cm=13.6,
    )

    rb.add_styled_table(
        title_above="Bảng 1.1. Bảng hàm chuyển δ và tập ε-closure(q) của ôtômat Hình 1.1",
        headers=["Trạng thái", "δ(q, +)", "δ(q, -)", "δ(q, 0)", "δ(q, 1)", "δ(q, ε)", "ε-closure({q})"],
        rows=[
            ["→ q₀", "{q₁}", "{q₁}", "∅", "∅", "{q₁}", "{q₀, q₁}"],
            ["q₁", "∅", "∅", "{q₂}", "{q₂}", "∅", "{q₁}"],
            ["*q₂", "∅", "∅", "{q₂}", "{q₂}", "∅", "{q₂}"],
        ],
        col_widths_cm=[2.3, 1.9, 1.9, 1.9, 1.9, 1.9, 3.6],
        center_cols={0, 1, 2, 3, 4, 5, 6},
    )

    rb.add_para("Ta kiểm tra hai chuỗi đầu vào điển hình là w₁ = '10' (không dấu) và w₂ = '+' (thiếu phần chữ số):", indent=True)
    rb.add_bullet([("Với chuỗi ", False), ("w₁ = '10'", True), (": Khởi tạo ", False), ("S₀ = ε-closure({q₀}) = {q₀, q₁}", False, True), (". Đọc ký tự '1': ", False), ("move({q₀, q₁}, 1) = δ(q₀, 1) ∪ δ(q₁, 1) = ∅ ∪ {q₂} = {q₂}", False, True), (", suy ra ", False), ("S₁ = ε-closure({q₂}) = {q₂}", False, True), (". Đọc tiếp ký tự '0': ", False), ("move({q₂}, 0) = {q₂}", False, True), (" nên ", False), ("S₂ = {q₂}", False, True), (". Do ", False), ("S₂ ∩ F = {q₂} ≠ ∅", False, True), (", chuỗi '10' thuộc L(M₁).", False)])
    rb.add_bullet([("Với chuỗi ", False), ("w₂ = '+'", True), (": Khởi tạo ", False), ("S₀ = {q₀, q₁}", False, True), (". Đọc ký tự '+': ", False), ("move({q₀, q₁}, +) = {q₁}", False, True), (" nên ", False), ("S₁ = ε-closure({q₁}) = {q₁}", False, True), (". Hết chuỗi nhưng ", False), ("S₁ ∩ F = {q₁} ∩ {q₂} = ∅", False, True), (", do đó chuỗi '+' bị từ chối.", False)])

    rb.add_h1("1.4. Phương pháp biên dịch biểu thức chính quy sang NFA-ε của Thompson")
    rb.add_para(
        "Định lý Kleene khẳng định mọi biểu thức chính quy R trên bảng chữ cái Σ đều có một ôtômat hữu hạn đoán nhận cùng ngôn ngữ L(R). "
        "Giải thuật dựng của Thompson (1968) cụ thể hoá chứng minh này bằng cách quy nạp theo cấu trúc cú pháp của biểu thức R. Mỗi mảnh "
        "con N(R) được tạo ra luôn duy trì đúng một đỉnh vào s (bậc vào bằng 0) và đúng một đỉnh ra f (bậc ra bằng 0):"
    )
    rb.add_bullet([("Phần tử cơ sở (", False), ("a ∈ Σ", False, True), (" hoặc ", False), ("ε", False, True), ("): Dựng mảnh gồm hai trạng thái mới s, f và một cung đơn s → f gán nhãn tương ứng.", False)])
    rb.add_bullet([("Phép nối (", False), ("R₁ · R₂", False, True), ("): Giữ đỉnh vào s₁ của N(R₁) làm đỉnh vào chung, đỉnh ra f₂ của N(R₂) làm đỉnh ra chung, và nối f₁ sang s₂ bằng một cung ε.", False)])
    rb.add_bullet([("Phép hợp (", False), ("R₁ + R₂", False, True), ("): Thêm đỉnh đầu s nối ε tới cả s₁ và s₂; thêm đỉnh cuối f nhận cung ε từ cả f₁ và f₂.", False)])
    rb.add_bullet([("Bao đóng Kleene (", False), ("R*", False, True), ("): Thêm đỉnh đầu s và đỉnh cuối f; nối ε từ s vào s₁, từ f₁ ra f, một cung vòng ngược f₁ → s₁ để lặp, và một cung đi tắt s → f để nhận chuỗi rỗng.", False)])
    rb.add_bullet([("Toán tử tuỳ chọn mở rộng (", False), ("R?", False, True), ("): Cài đặt tương tự R* nhưng lược bỏ cung quay ngược f₁ → s₁, chỉ cho phép đi qua R đúng 0 hoặc 1 lần.", False)])

    rb.add_figure(
        "fig2_thompson_rules.png",
        "Hình 1.2. Bốn quy tắc ghép mảnh cơ sở trong thuật toán Thompson",
        width_cm=15.0,
    )
    rb.add_para(
        "Nhờ tính chất cô lập đầu vào – đầu ra của từng mảnh, số trạng thái của NFA-ε thu được từ thuật toán Thompson bị chặn trên tuyến tính "
        "bởi hai lần độ dài biểu thức chính quy, và tại mỗi trạng thái có tối đa hai cung ε đi ra, giúp bước tính bao đóng ε sau đó rất nhẹ về chi phí tính toán."
    )

    # ---------------------------------------------------------------------
    # CHƯƠNG 2
    # ---------------------------------------------------------------------
    rb.add_chapter_heading("CHƯƠNG 2", "PHÂN TÍCH VÀ THIẾT KẾ GIẢI THUẬT", page_break_before=True)

    rb.add_h1("2.1. Kiến trúc mô-đun và cấu trúc dữ liệu biểu diễn ôtômat")
    rb.add_para(
        "Chương trình được tổ chức theo nguyên tắc tách biệt hoàn toàn giữa lõi xử lý toán học và giao diện hiển thị. Mọi phép toán tập hợp, "
        "biên dịch biểu thức chính quy và phân tích tệp văn bản đều nằm độc lập trong tệp nfa_engine.py, không chứa bất kỳ lời gọi nào tới thư "
        "viện đồ hoạ. Tệp gui.py chỉ đóng vai trò thu nhận thao tác của người dùng, gọi sang tầng lõi lấy đối tượng kết quả rồi vẽ lại lên màn hình."
    )
    rb.add_figure(
        "fig3_architecture.png",
        "Hình 2.1. Kiến trúc tách tầng giữa lõi giải thuật, giao diện và bộ kiểm thử",
        width_cm=15.0,
    )

    rb.add_para(
        "Trong lớp NFA, để dung hoà giữa tốc độ tra cứu tập hợp và tính ổn định thứ tự khi in bảng chuyển, nhóm kết hợp song song hai cấu trúc: "
        "states (kiểu set[str]) đi cùng states_order (kiểu list[str]), và alphabet (kiểu set[str]) đi cùng alphabet_order (kiểu list[str]). "
        "Bảng hàm chuyển δ được lưu dưới dạng danh sách kề theo nhãn: Dict[str, Dict[str, Set[str]]], cho phép truy xuất tập đích δ(q, a) trong "
        "thời gian trung bình O(1). Kết quả mô phỏng chuỗi được đóng gói tường minh bằng hai lớp dữ liệu bất biến (@dataclass) là SimulationStep "
        "và SimulationResult."
    )

    rb.add_h1("2.2. Giải thuật tính bao đóng ε khử chu trình và mô phỏng vết trạng thái")
    rb.add_para(
        "Thách thức quan trọng nhất khi cài đặt hàm epsilon_closure(input_states) là xử lý đồ thị có chứa chu trình các cung ε (ví dụ s₀ → s₁ → s₂ → s₀ "
        "hoặc biểu thức dạng (a*)*). Giải thuật sử dụng kỹ thuật duyệt đồ thị theo chiều sâu với ngăn xếp tường minh stack và tập hợp đánh dấu closure:"
    )
    rb.add_code_block(
        """def epsilon_closure(self, input_states: Iterable[str]) -> Set[str]:
    closure: Set[str] = set()
    stack: List[str] = []

    for q in input_states:
        if q in self.states and q not in closure:
            closure.add(q)
            stack.append(q)

    while stack:
        curr = stack.pop()
        for nxt in self.get_transitions(curr, EPSILON):
            if nxt not in closure:
                closure.add(nxt)
                stack.append(nxt)

    return closure""",
        caption="Giải thuật tính bao đóng ε bằng ngăn xếp có đánh dấu đỉnh đã thăm (nfa_engine.py)"
    )

    rb.add_para(
        "Đánh giá độ phức tạp: Với mỗi đỉnh thuộc tập đầu vào hoặc được mở rộng qua cung ε, điều kiện kiểm tra nxt not in closure thực hiện trên "
        "bảng băm tốn O(1). Mỗi trạng thái q ∈ Q được thêm vào closure và đẩy vào stack không quá một lần; mỗi cung nhãn ε xuất phát từ q cũng chỉ "
        "được duyệt đúng một lần khi q được lấy ra khỏi ngăn xếp. Do đó, thời gian tính một lần bao đóng bị chặn chặt bởi O(|Q| + |E_ε|), và giải "
        "thuật luôn dừng sau tối đa |Q| vòng lặp ngay cả khi toàn bộ đồ thị là một chu trình ε đầy đủ."
    )
    rb.add_para(
        "Trên nền hàm bao đóng này, phương thức simulate(input_str) khởi tạo S₀ = epsilon_closure([start_state]) làm bước 0, sau đó duyệt tuần tự "
        "qua từng ký tự ch của chuỗi đầu vào: ở bước i + 1, chương trình tính tập trung gian moved = move(current, ch), tính tập kế tiếp "
        "closed = epsilon_closure(moved), đồng thời thu thập danh sách các cung (u, ch, v) và cung ε vừa được kích hoạt qua hàm phụ _collect_epsilon_edges() "
        "để giao diện tô nổi bật đường đi ở bước tương ứng. Khi kết thúc vòng lặp, phép giao nhị phân overlap = current & self.accept_states quyết "
        "định chuỗi được chấp nhận (len(overlap) > 0) hay bị từ chối."
    )

    rb.add_h1("2.3. Giải thuật phân tích cú pháp biểu thức chính quy và dựng mảnh Thompson")
    rb.add_para(
        "Để chuyển một chuỗi biểu thức chính quy do người dùng gõ tự do (như '(a+b)*abb' hoặc '(a*|b*)*') thành đối tượng NFA, tầng lõi thực hiện "
        "ba bước biên dịch liên tiếp:"
    )
    rb.add_bullet([("Phân tích từ vựng và chèn phép nối ngầm định (", False), ("tokenize_regex", False, False, FONT_CODE, 11.5), ("): Quét từng ký tự, hỗ trợ ký tự thoát sau dấu '\\', quy đổi cả '+' và '|' về cùng token hợp UNION, '@' và 'ε' về hằng rỗng. Tiếp đó, bộ quét duyệt các cặp token kề nhau (tᵢ, tᵢ₊₁): nếu tᵢ có thể kết thúc một toán hạng (LITERAL, ')', '*', '?') và tᵢ₊₁ có thể mở đầu toán hạng mới (LITERAL, '('), một token nối CONCAT ('·') được chèn tự động vào giữa.", False)])
    rb.add_bullet([("Chuyển đổi trung tố sang hậu tố (", False), ("to_postfix", False, False, FONT_CODE, 11.5), ("): Áp dụng thuật toán Shunting-yard với bảng độ ưu tiên prec = {'UNION': 1, 'CONCAT': 2, 'STAR': 3, 'OPT': 3}. Các toán tử hậu tố một ngôi ('*', '?') được xuất ngay sau toán hạng mà nó tác động, đồng thời kiểm tra cân bằng ngoặc đóng – mở để bắt lỗi cú pháp sớm.", False)])
    rb.add_bullet([("Lắp ghép mảnh Thompson (", False), ("regex_to_nfa", False, False, FONT_CODE, 11.5), ("): Duyệt danh sách hậu tố với ngăn xếp lưu các cặp tên trạng thái (start, end) của từng mảnh con. Khi kết thúc biểu thức hợp lệ, ngăn xếp còn lại duy nhất một phần tử tương ứng với trạng thái khởi đầu và trạng thái chấp nhận của toàn bộ NFA-ε.", False)])

    rb.add_h1("2.4. Thiết kế tệp đặc tả văn bản và kiểm soát lỗi dữ liệu đầu vào")
    rb.add_para(
        "Ngoài biểu thức chính quy, chương trình hỗ trợ đọc và lưu trực tiếp đặc tả 5-bộ qua tệp văn bản thuần (.txt) để thuận tiện lưu trữ các "
        "bài tập có sẵn bảng hàm chuyển. Cấu trúc tệp gồm 4 dòng đầu khai báo lần lượt tập Q, bảng chữ cái Σ, trạng thái đầu q₀ và tập kết thúc F "
        "(các phần tử cách nhau bởi khoảng trắng); các dòng tiếp theo khai báo tên trạng thái nguồn đứng riêng trên một dòng, theo sau là các dòng "
        "ghi nhãn chuyển (dùng 'e' cho ε) cùng danh sách trạng thái đích. Chương trình cũng cho phép chèn dòng chú thích bắt đầu bằng '//'."
    )
    rb.add_code_block(
        """s0 s1 s2 s3 s4 s5
a b c
s0
s5
s0
e s1 s3
s1
a s2
s2
b s0
s3
a s4
e s4
s4
c s5""",
        caption="Nội dung tệp nfa_demo.txt đặc tả NFA-ε 6 trạng thái nhận ngôn ngữ (ab)*(a+ε)c"
    )
    rb.add_para(
        "Trong hàm parse_nfa_txt(), mọi ràng buộc toàn vẹn đều được kiểm tra trước khi tạo cung: tệp thiếu một trong bốn dòng đầu, trạng thái q₀ "
        "hoặc phần tử của F không nằm trong Q, dòng chuyển xuất hiện trước khi khai báo trạng thái nguồn, hay ký hiệu chuyển không thuộc Σ ∪ {ε} "
        "đều được phát hiện và trả về thông báo lỗi cụ thể tới người dùng thay vì sinh ra trạng thái rác ngoài ý muốn."
    )

    # ---------------------------------------------------------------------
    # CHƯƠNG 3
    # ---------------------------------------------------------------------
    rb.add_chapter_heading("CHƯƠNG 3", "CÀI ĐẶT GIAO DIỆN VÀ TRỰC QUAN HOÁ ĐỒ THỊ", page_break_before=True)

    rb.add_h1("3.1. Bố cục không gian làm việc trên Tkinter")
    rb.add_para(
        "Ứng dụng máy tính để bàn trong tệp gui.py được thiết kế theo tông màu tối (Dark Slate) có độ tương phản cao để làm nổi bật màu sắc của "
        "các trạng thái và mũi tên trên vùng vẽ. Nhằm khắc phục hạn chế về viền xám thô của một số điều khiển ttk mặc định trên hệ điều hành macOS "
        "và Windows, nhóm xây dựng thêm hai lớp thành phần giao diện tuỳ biến là PillButton (nút bấm bo góc vẽ trên Canvas có phản hồi khi di chuột) "
        "và SegmentedTabs (thanh chuyển tab gạch chân phẳng)."
    )
    rb.add_para(
        "Cửa sổ chính chia làm hai cột ổn định kích thước: cột trái rộng cố định 410 pixel (khoá co giãn bằng pack_propagate(False) để khung không "
        "bị giật khi chuyển đổi giữa các tab Từ Regex, Nhập thủ công và Nạp file .txt), phía dưới cột trái hiển thị tóm tắt bộ năm cùng hai bảng "
        "tra cứu là Bảng chuyển δ và Bảng ε-closure(q). Cột phải chiếm phần diện tích lớn còn lại, cho phép chuyển nhanh giữa chế độ xem Đồ thị "
        "trạng thái NFA-ε và chế độ Kiểm tra chuỗi & Mô phỏng từng bước."
    )

    rb.add_h1("3.2. Giải thuật xếp tầng DAG và định tuyến đường cong Bézier tránh chồng cạnh")
    rb.add_para(
        "Một điểm khác biệt quan trọng của chương trình là tự giải bài toán bố trí đồ thị ngay trong Python thay vì xuất ra tệp ảnh tĩnh qua công cụ "
        "bên ngoài. Phương thức _compute_layout() trong gui.py thực hiện quy trình gồm ba giai đoạn:"
    )
    rb.add_bullet([("Phát hiện cạnh ngược bằng tìm kiếm chiều sâu (DFS): Xuất phát từ trạng thái đầu q₀, thuật toán tô màu đỉnh theo 3 trạng thái (0: chưa thăm, 1: đang nằm trên nhánh đệ quy, 2: đã duyệt xong). Mọi cung (u, v) đi tới đỉnh v đang có màu 1 được ghi nhận vào tập cạnh quay ngược back_edges.", False)])
    rb.add_bullet([("Phân tầng theo đường đi dài nhất trên DAG: Sau khi tạm bỏ các khuyên tự lặp và tập back_edges, phần đồ thị còn lại là đồ thị có hướng không chu trình. Chương trình duyệt theo thứ tự tô-pô và gán cột ngang cho đỉnh v theo công thức layer[v] = max(layer[v], layer[u] + 1). Cách gán theo đường đi dài nhất (thay vì BFS đường đi ngắn nhất) giữ cho các cấu trúc có cung đi tắt như a* xếp thẳng 4 đỉnh theo đúng thứ tự từ trái sang phải thay vì dồn trạng thái cuối về cột thứ hai.", False)])
    rb.add_bullet([("Sắp xếp tung độ theo trọng tâm (barycenter): Ở mỗi cột, các đỉnh được sắp thứ tự trên – dưới dựa theo trung bình tung độ của các đỉnh cha ở cột trước, nhờ đó hai nhánh rẽ của phép hợp luôn chạy song song mà không cắt chéo nhau.", False)])

    rb.add_para(
        "Khi vẽ từng nhóm cạnh nối từ p₁ tới p₂ trong hàm _render_graph(), chương trình tính khoảng cách hình học từ các đỉnh khác tới đoạn thẳng "
        "p₁p₂ để quyết định độ lệch pháp tuyến curve_offset của điểm điều khiển đường cong Bézier bậc hai:"
    )
    rb.add_bullet([("Nếu là cạnh quay ngược (p₂ nằm bên trái p₁): đường cong được uốn vồng lên phía trên với đỉnh cung cao hơn toàn bộ các đỉnh thuộc cùng nhánh trong khoảng ngang đó.", False)])
    rb.add_bullet([("Nếu là cạnh đi xuôi nhưng cắt gần một đỉnh trung gian (khoảng cách nhỏ hơn bán kính đỉnh cộng ngưỡng an toàn): đường cong được uốn vòng xuống phía dưới; các cung nhịp rộng tự động mở biên độ lớn hơn để bao bên ngoài cung cục bộ.", False)])
    rb.add_bullet([("Nếu hai đỉnh nối tiếp thông thường và không có cạnh chiều ngược lại: vẽ đoạn thẳng trực tiếp để đồ thị thoáng và dễ theo dõi.", False)])

    rb.add_figure(
        "fig4_abb_simulation.png",
        "Hình 3.1. Đồ thị NFA-ε sinh từ biểu thức (a+b)*abb và tập trạng thái kích hoạt sau chuỗi 'abb'",
        width_cm=15.5,
    )

    rb.add_h1("3.3. Cơ chế kéo thả đỉnh, điều khiển chạy từng bước và kiểm tra theo lô")
    rb.add_para(
        "Trên vùng vẽ Canvas, các cung dịch chuyển ε được phân biệt bằng nét đứt màu xanh dương, các cung ký tự thường vẽ nét liền, trạng thái "
        "kết thúc thuộc F vẽ vòng tròn đôi màu xanh lá, còn tập trạng thái đang hoạt động ở bước hiện tại được phủ nền cam kèm vòng sáng bao ngoài. "
        "Người dùng có thể phóng to/thu nhỏ từ 45% đến 200% hoặc nhấn giữ chuột vào bất kỳ trạng thái nào để kéo sang vị trí mới; toạ độ tất cả "
        "các cung nối liên quan sẽ được cập nhật lại tức thời."
    )
    rb.add_figure(
        "fig5_demo_txt_graph.png",
        "Hình 3.2. Đồ thị NFA-ε 6 trạng thái nạp từ tệp nfa_demo.txt khi kiểm tra chuỗi 'abc'",
        width_cm=14.2,
    )
    rb.add_para(
        "Ở màn hình mô phỏng, chuỗi đầu vào được tách thành băng các ô ký tự trực quan (ô đã đọc tô xanh, ô vừa đọc tô cam). Bốn nút điều khiển "
        "(Đầu, Trước, Tiếp, Tự động chạy 0,9 giây/bước) đồng bộ trực tiếp với bảng vết 6 cột bên dưới; khi người dùng nhấp chọn một dòng bất kỳ "
        "trong bảng vết, đồ thị lập tức quay về đúng tập trạng thái của bước đó. Ngoài ra, khung Kiểm tra hàng loạt ở cuối màn hình cho phép dán "
        "nhiều chuỗi thử (mỗi dòng một chuỗi) để đối chiếu nhanh kết quả ACCEPT / REJECT trên cùng một bảng tổng hợp."
    )

    # ---------------------------------------------------------------------
    # CHƯƠNG 4
    # ---------------------------------------------------------------------
    rb.add_chapter_heading("CHƯƠNG 4", "THỰC NGHIỆM, KIỂM THỬ VÀ KẾT LUẬN", page_break_before=True)

    rb.add_h1("4.1. Kịch bản kiểm thử thực nghiệm và kiểm thử đơn vị tự động")
    rb.add_para(
        "Để đánh giá độ tin cậy của chương trình, nhóm thực hiện song song kiểm thử tự động ở mức hàm bằng mô-đun unittest (tệp test_nfa_engine.py) "
        "và kiểm thử tương tác trên giao diện. Bảng 4.1 ghi nhận kết quả kiểm thử đối với các luồng khởi tạo NFA-ε và xử lý ngoại lệ đầu vào."
    )

    rb.add_styled_table(
        title_above="Bảng 4.1. Tổng hợp kết quả kiểm thử xây dựng mô hình và bắt lỗi cú pháp",
        headers=["Mã test", "Tình huống đầu vào", "Phản hồi mong đợi", "Kết quả thực nghiệm", "Kết luận"],
        rows=[
            [
                "TC_01",
                "Nạp tệp nfa_demo.txt hợp lệ (6 trạng thái s0..s5, Σ={a,b,c}, F={s5})",
                "Khởi tạo đúng bộ 5, sinh bảng δ và bảng ε-closure chính xác",
                "Hiển thị đủ 6 đỉnh, 7 cung chuyển và đúng tập bao đóng",
                "Đạt",
            ],
            [
                "TC_02",
                "Nạp tệp văn bản bị khuyết dòng khai báo tập kết thúc F",
                "Từ chối nạp tệp, hiển thị thông báo yêu cầu tối thiểu 4 dòng đầu",
                "Bắt đúng lỗi ValueError, giao diện giữ an toàn mô hình trước đó",
                "Đạt",
            ],
            [
                "TC_03",
                "Nạp tệp có cung chuyển mang nhãn 'd' không khai báo trong Σ={a,b,c}",
                "Báo lỗi nhãn chuyển không thuộc bảng chữ cái Σ",
                "Thông báo chính xác tên nhãn không hợp lệ",
                "Đạt",
            ],
            [
                "TC_04",
                "Biên dịch biểu thức có phép lặp lồng nhau: (a*+b*)* và (a+b)*abb(a+b)*",
                "Sinh đúng NFA-ε theo Thompson, tách nhánh hợp không đè cung",
                "Đồ thị phân tầng rõ, các cung vòng ngoài bao gọn nhánh trong",
                "Đạt",
            ],
            [
                "TC_05",
                "Nhập biểu thức lỗi ngoặc '(a+b)*(' hoặc toán tử '*' đứng đầu '*ab'",
                "Phát hiện lỗi cú pháp trong bước Shunting-yard / dựng mảnh",
                "Hiện hộp thoại báo lỗi ngoặc không khớp / thiếu toán hạng",
                "Đạt",
            ],
        ],
        col_widths_cm=[1.9, 4.3, 3.8, 4.1, 1.8],
        center_cols={0, 4},
    )

    rb.add_para(
        "Bảng 4.2 trình bày kết quả đối chiếu giữa tính toán lý thuyết trên giấy và kết quả chạy thực tế của chương trình trên các ca kiểm tra chuỗi "
        "điển hình, bao gồm cả chuỗi rỗng, ký tự ngoài bảng chữ cái và đồ thị có chu trình ε hai chiều."
    )

    rb.add_styled_table(
        title_above="Bảng 4.2. Đối chiếu kết quả lý thuyết và thực nghiệm bài toán kiểm tra chuỗi",
        headers=["Mã test", "Mô hình kiểm tra", "Chuỗi w", "δ*(q₀, w) lý thuyết", "Kết quả chương trình", "Kết luận"],
        rows=[
            [
                "TC_06",
                "Hằng số nhị phân (+|-|ε)(0|1)+ (F={q₂})",
                "w = '101'",
                "{q₂} (qua ε tại bước 0)",
                "CHẤP NHẬN (S = {q₂})",
                "Đạt",
            ],
            [
                "TC_07",
                "Hằng số nhị phân (+|-|ε)(0|1)+ (F={q₂})",
                "w = '-0'",
                "{q₂}",
                "CHẤP NHẬN (S = {q₂})",
                "Đạt",
            ],
            [
                "TC_08",
                "Hằng số nhị phân (+|-|ε)(0|1)+ (F={q₂})",
                "w = '+'",
                "{q₁} (q₁ ∉ F)",
                "TỪ CHỐI (S = {q₁})",
                "Đạt",
            ],
            [
                "TC_09",
                "Tệp nfa_demo.txt: (ab)*(a+ε)c (F={s5})",
                "w = 'ababc'",
                "{s5}",
                "CHẤP NHẬN (S = {s5})",
                "Đạt",
            ],
            [
                "TC_10",
                "Tệp nfa_demo.txt: (ab)*(a+ε)c (F={s5})",
                "w = 'c'",
                "{s5} (nhánh s0→s3→s4→s5)",
                "CHẤP NHẬN (S = {s5})",
                "Đạt",
            ],
            [
                "TC_11",
                "Biểu thức a* (F={q₃})",
                "w = '' (chuỗi rỗng ε)",
                "{q₂, q₀, q₃} (q₃ ∈ F)",
                "CHẤP NHẬN (S = {q₀, q₂, q₃})",
                "Đạt",
            ],
            [
                "TC_12",
                "Biểu thức (a+b)*abb (Σ={a,b})",
                "w = 'abx'",
                "Vi phạm 'x' ∉ Σ (S = ∅)",
                "TỪ CHỐI (báo ký tự lạ: x)",
                "Đạt",
            ],
            [
                "TC_13",
                "Chu trình ε khép kín q₀↔q₁→q₂-a→q₃",
                "w = 'a'",
                "{q₃} (dừng hữu hạn)",
                "CHẤP NHẬN (< 1 ms)",
                "Đạt",
            ],
        ],
        col_widths_cm=[1.9, 3.5, 2.3, 3.2, 3.2, 1.8],
        center_cols={0, 5},
    )

    rb.add_para(
        "Khi thực thi bộ kiểm thử tự động bằng lệnh python3 -m unittest test_nfa_engine.py -v, cả 5 phương thức kiểm thử (kiểm tra chu trình ε, "
        "kiểm tra vết từng bước, kiểm tra phép dựng Thompson, kiểm tra đọc/ghi tệp .txt khứ hồi và kiểm tra toàn bộ tập mẫu tích hợp) đều hoàn tất "
        "chính xác trong khoảng 3 mili-giây."
    )

    rb.add_h1("4.2. Thảo luận kết quả đạt được và giới hạn thực tế")
    rb.add_para(
        "Kết quả thực nghiệm cho thấy cách tiếp cận tách riêng lõi tính toán tập hợp bằng Python chuẩn và tự cài đặt bộ vẽ đồ thị trên Tkinter Canvas "
        "giải quyết tốt các bất cập thường gặp ở các bài tập mô phỏng ôtômat: chương trình khởi chạy ngay mà không cần cấu hình biến môi trường cho "
        "Graphviz, cho phép người dùng can thiệp kéo thả vị trí đỉnh trực tiếp và quan sát tường minh sự lan truyền của bao đóng ε qua từng ký tự."
    )
    rb.add_para(
        "Tuy vậy, chương trình vẫn tồn tại hai giới hạn thực tế cần ghi nhận thẳng thắn. Thứ nhất, thuật toán Thompson nguyên bản ưu tiên tính đơn giản "
        "của quy tắc ghép mảnh nên sinh ra khá nhiều trạng thái trung gian nối bằng cung ε; với các biểu thức chính quy dài trên 25–30 trạng thái, "
        "dù vùng vẽ đã tự động mở rộng thanh cuộn và hỗ trợ thu nhỏ khung nhìn, mật độ cung ε vẫn khá dày và đôi lúc cần người dùng kéo chỉnh tay một vài "
        "đỉnh để đạt bố cục đẹp nhất. Thứ hai, đối với các cột trong đồ thị có số lượng đỉnh khác nhau giữa các nhánh hợp không đối xứng (ví dụ a* + b* + c), "
        "việc chia đều khoảng cách dọc theo từng cột đôi khi tạo độ lệch hàng nhẹ giữa các đỉnh nối tiếp trong cùng một nhánh."
    )

    rb.add_h1("4.3. Kết luận và hướng phát triển")
    rb.add_para(
        "Đồ án đã giải quyết trọn vẹn yêu cầu của Chủ đề 2, kết nối chặt chẽ giữa lý thuyết ôtômat hữu hạn không đơn định có dịch chuyển ε với một "
        "sản phẩm phần mềm hoàn chỉnh, có kiểm thử tự động và giao diện mô phỏng trực quan phục vụ học tập."
    )
    rb.add_para(
        "Từ nền tảng hiện có, nhóm đề xuất ba hướng nâng cấp khả thi cho giai đoạn tiếp theo: (1) cài đặt thuật toán loại bỏ dịch chuyển ε và thuật toán "
        "xây dựng tập con (Subset Construction) để chuyển đổi trực tiếp NFA-ε sang DFA tương đương ngay trên giao diện; (2) bổ sung thuật toán tối tiểu "
        "hoá DFA của Hopcroft để đối chiếu số lượng trạng thái trước và sau khi rút gọn; và (3) cải tiến bộ xếp tầng đồ thị bằng quy hoạch toạ độ giữ thẳng "
        "hàng ngang cho các chuỗi trạng thái nối tiếp trên cùng một nhánh."
    )

    # ---------------------------------------------------------------------
    # TÀI LIỆU THAM KHẢO
    # ---------------------------------------------------------------------
    rb.add_chapter_heading("", "TÀI LIỆU THAM KHẢO", page_break_before=True)
    refs = [
        "[1] John E. Hopcroft, Rajeev Motwani, Jeffrey D. Ullman (2006), Introduction to Automata Theory, Languages, and Computation, 3rd Edition, Pearson Education.",
        "[2] Michael Sipser (2012), Introduction to the Theory of Computation, 3rd Edition, Cengage Learning.",
        "[3] Alfred V. Aho, Monica S. Lam, Ravi Sethi, Jeffrey D. Ullman (2006), Compilers: Principles, Techniques, and Tools, 2nd Edition (Chương 3: Lexical Analysis & Thompson's Construction), Addison-Wesley.",
        "[4] Ken Thompson (1968), \"Programming Techniques: Regular expression search algorithm\", Communications of the ACM, Vol. 11, No. 6, pp. 419–422.",
        "[5] Nguyễn Thanh Hùng, Giáo trình Lý thuyết Ôtômat và Ngôn ngữ hình thức, Nhà xuất bản Giáo dục Việt Nam.",
        "[6] Python Software Foundation, \"tkinter — Python interface to Tcl/Tk\", Python 3 Standard Library Documentation, https://docs.python.org/3/library/tkinter.html.",
    ]
    for ref in refs:
        p = rb.doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
        pf = p.paragraph_format
        pf.left_indent = Cm(0.9)
        pf.first_line_indent = Cm(-0.9)
        pf.space_before = Pt(0)
        pf.space_after = Pt(6)
        pf.line_spacing = 1.35
        r = p.add_run(ref)
        set_run_font(r, size_pt=13)

    doc.save(OUTPUT_DOCX)
    print("Saved independent 4-chapter Word report to:", OUTPUT_DOCX)


if __name__ == "__main__":
    build_report()
