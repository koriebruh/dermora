"""Markdown -> Indonesian academic report (DOCX + PDF).

Usage (from repo root):
    uv run --no-sync --with python-docx python scripts/laporan/build.py [--src DIR] [--no-pdf]

Input  docs/laporan/src/: 00_meta.yaml + 01_*.md ... 99_*.md (read in name order).
Output docs/laporan/out/<filename>.docx and .pdf (filename from meta, default UAS_AI_<NIM>_<Nama>).

Markdown subset:
    # BAB I PENDAHULUAN / # KATA PENGANTAR / # DAFTAR PUSTAKA / # LAMPIRAN   chapter (new page, centered)
    ## 1.1 Judul, ### 1.1.1 Judul                                         subheadings (number by hand)
    **bold**, *italic*, `code`; "- item" / "1. item" lists (indent 2+ spaces = nested level)
    Tabel: Caption {#key}      line directly above a | pipe | table |  -> "Tabel N.M Caption" above
    ![Caption](path.png){#key width=12cm}   own line -> image + "Gambar N.M Caption" below
    [[gambar:key]] / [[tabel:key]]          -> "Gambar 4.2" / "Tabel 4.1"
    ``` fenced code ```, > blockquote, ---pagebreak---
Numbering: N = BAB number; LAMPIRAN uses "L" (Tabel L.1); front matter / daftar pustaka: no prefix.
Paths (images, meta logo) resolve against the src dir, then the repo root. webp/gif/etc are converted
to PNG in a temp dir automatically.

The DOCX holds real TOC fields (Daftar Isi / Tabel / Gambar). Word asks "update fields?" on open (say
Yes, or select all + F9). The PDF is made by LibreOffice through UNO (system /usr/bin/python3), which
updates all indexes before exporting, so the PDF already shows page numbers.
"""
import argparse
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SRC = ROOT / "docs/laporan/src"
OUT = ROOT / "docs/laporan/out"

# --- page setup (Indonesian thesis convention) ---
PAGE_W_CM, PAGE_H_CM = 21.0, 29.7  # A4
MARGIN_LEFT_CM, MARGIN_TOP_CM, MARGIN_RIGHT_CM, MARGIN_BOTTOM_CM = 4.0, 3.0, 3.0, 3.0
FONT = "Times New Roman"  # LibreOffice substitutes metric-compatible Liberation Serif if missing
MONO = "Courier New"  # -> Liberation Mono
FONT_PT, H1_PT, TABLE_PT, CODE_PT = 12, 14, 10, 9.5
BODY_SPACING, TIGHT_SPACING = 1.5, 1.0
FIRST_INDENT_CM = 1.25
IMG_MAX_CM = 14.0
HEADER_SHADE = "D9D9D9"
CODE_SHADE = "F2F2F2"
UNO_PYTHON = "/usr/bin/python3"
SOFFICE = "soffice"

ROMAN = {"I": 1, "V": 5, "X": 10, "L": 50, "C": 100}


def roman_to_int(s):
    n = 0
    for a, b in zip(s, s[1:] + " "):
        v = ROMAN[a]
        n += -v if b != " " and ROMAN[b] > v else v
    return n


# ---------------------------------------------------------------- parsing
LIST_RE = re.compile(r"^(\s*)([-*+]|\d+[.)]|[a-z][.)])\s+(.*)$")
IMG_RE = re.compile(r"^!\[(.*?)\]\((.+?)\)\s*(\{(.*?)\})?\s*$")
ATTR_RE = re.compile(r"\s*\{(.*?)\}\s*$")


def parse_attrs(s):
    key, kv = None, {}
    for tok in (s or "").split():
        if tok.startswith("#"):
            key = tok[1:]
        elif "=" in tok:
            k, v = tok.split("=", 1)
            kv[k] = v
    return key, kv


def split_row(line):
    line = line.strip()
    if line.startswith("|"):
        line = line[1:]
    if line.endswith("|") and not line.endswith("\\|"):
        line = line[:-1]
    cells = re.split(r"(?<!\\)\|", line)
    return [c.strip().replace("\\|", "|") for c in cells]


def parse_md(text):
    """Return a list of blocks: (kind, payload)."""
    blocks, para, lines, i = [], [], text.splitlines(), 0

    def flush():
        if para:
            blocks.append(("para", " ".join(para)))
            para.clear()

    while i < len(lines):
        line = lines[i]
        s = line.strip()
        if s.startswith("```"):
            flush()
            code, i = [], i + 1
            while i < len(lines) and not lines[i].strip().startswith("```"):
                code.append(lines[i])
                i += 1
            blocks.append(("code", "\n".join(code)))
        elif s.startswith("<!--") and s.endswith("-->"):  # one-line comment: not rendered
            flush()
        elif s == "---pagebreak---":
            flush()
            blocks.append(("pagebreak", None))
        elif m := re.match(r"^(#{1,3})\s+(.*)$", s):
            flush()
            blocks.append(("h%d" % len(m.group(1)), m.group(2).strip()))
        elif s.startswith("Tabel:") or s.startswith("|"):
            flush()
            caption = key = None
            if s.startswith("Tabel:"):
                caption = s[len("Tabel:"):].strip()
                if a := ATTR_RE.search(caption):
                    key, _ = parse_attrs(a.group(1))
                    caption = caption[: a.start()].strip()
                i += 1
                while i < len(lines) and not lines[i].strip():
                    i += 1
            rows = []
            while i < len(lines) and lines[i].strip().startswith("|"):
                rows.append(lines[i])
                i += 1
            i -= 1
            if not rows:
                raise SystemExit(f"'Tabel: {caption}' is not followed by a pipe table")
            cells = [split_row(r) for r in rows]
            aligns = None
            if len(cells) > 1 and re.fullmatch(r"[\s|:\-]+", rows[1].strip()):
                aligns = [("c" if c.startswith(":") and c.endswith(":") else "r" if c.endswith(":") else "l")
                          for c in cells[1]]
                cells = [cells[0]] + cells[2:]
            blocks.append(("table", {"caption": caption, "key": key, "rows": cells, "aligns": aligns}))
        elif m := IMG_RE.match(s):
            flush()
            key, kv = parse_attrs(m.group(4))
            blocks.append(("image", {"caption": m.group(1), "path": m.group(2), "key": key,
                                     "width": kv.get("width")}))
        elif s.startswith(">"):
            flush()
            q = []
            while i < len(lines) and lines[i].strip().startswith(">"):
                q.append(lines[i].strip()[1:].strip())
                i += 1
            i -= 1
            blocks.append(("quote", " ".join(q)))
        elif (m := LIST_RE.match(line)) and not (m.group(2)[0].isalpha() and not m.group(1)):
            flush()
            level = 1 if len(m.group(1).expandtabs(4)) >= 2 else 0
            marker = m.group(2)
            item = {"level": level, "marker": "•" if marker in "-*+" else marker, "text": m.group(3)}
            # indented continuation lines belong to the item
            while i + 1 < len(lines) and lines[i + 1].startswith("  ") and lines[i + 1].strip() \
                    and not LIST_RE.match(lines[i + 1]):
                i += 1
                item["text"] += " " + lines[i].strip()
            blocks.append(("li", item))
        elif not s:
            flush()
        else:
            para.append(s)
        i += 1
    flush()
    return blocks


def chapter_tag(h1):
    """'BAB IV ...' -> '4', 'LAMPIRAN' -> 'L', other headings -> '' (no prefix)."""
    if m := re.match(r"^BAB\s+([IVXLC]+)\b", h1.upper()):
        return str(roman_to_int(m.group(1)))
    if h1.upper().startswith("LAMPIRAN"):
        return "L"
    return ""


def number_captions(blocks):
    """Pass 1: assign 'Tabel 4.1' / 'Gambar 4.2' labels; return key -> label map."""
    refs, tag, counts = {}, "", {}
    for kind, p in blocks:
        if kind == "h1":
            tag = chapter_tag(p)
            if tag:  # counters restart per chapter; untagged sections share one running counter
                counts = {k: v for k, v in counts.items() if k[0] == ""}
        elif kind in ("table", "image") and (kind == "image" or p["caption"]):
            word = "Tabel" if kind == "table" else "Gambar"
            n = counts[(tag, word)] = counts.get((tag, word), 0) + 1
            p["label"] = f"{word} {tag}.{n}" if tag else f"{word} {n}"
            if p["key"]:
                ref = f"{word.lower()}:{p['key']}"
                if ref in refs:
                    raise SystemExit(f"duplicate key {{#{p['key']}}}")
                refs[ref] = p["label"]
    return refs


# ---------------------------------------------------------------- docx helpers
def build_docx(meta, blocks, refs, src_dir, out_docx, tmp):
    from docx import Document
    from docx.enum.section import WD_SECTION
    from docx.enum.style import WD_STYLE_TYPE
    from docx.enum.table import WD_TABLE_ALIGNMENT
    from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_BREAK
    from docx.oxml import OxmlElement
    from docx.oxml.ns import qn
    from docx.shared import Cm, Pt, RGBColor

    J, C, L, R = WD_ALIGN_PARAGRAPH.JUSTIFY, WD_ALIGN_PARAGRAPH.CENTER, WD_ALIGN_PARAGRAPH.LEFT, WD_ALIGN_PARAGRAPH.RIGHT
    doc = Document()

    def set_font(rpr_owner, name, size=None):
        f = rpr_owner.font
        f.name = name
        rpr = rpr_owner.element.get_or_add_rPr()
        rf = rpr.find(qn("w:rFonts"))
        for att in ("asciiTheme", "hAnsiTheme", "eastAsiaTheme", "cstheme"):
            rf.attrib.pop(qn("w:" + att), None)
        for att in ("ascii", "hAnsi", "eastAsia", "cs"):
            rf.set(qn("w:" + att), name)
        if size:
            f.size = Pt(size)

    def shade(el_pr, fill):
        shd = OxmlElement("w:shd")
        shd.set(qn("w:val"), "clear")
        shd.set(qn("w:color"), "auto")
        shd.set(qn("w:fill"), fill)
        el_pr.append(shd)

    # ---- styles
    st = doc.styles
    normal = st["Normal"]
    set_font(normal, FONT, FONT_PT)
    normal.paragraph_format.line_spacing = BODY_SPACING
    normal.paragraph_format.space_after = Pt(0)
    normal.paragraph_format.space_before = Pt(0)

    body = st["Body Text"]
    body.base_style = normal
    body.paragraph_format.alignment = J
    body.paragraph_format.first_line_indent = Cm(FIRST_INDENT_CM)
    body.paragraph_format.space_after = Pt(0)

    for name, size, align, before, after in (("Heading 1", H1_PT, C, 0, 24), ("Heading 2", FONT_PT, L, 12, 6),
                                             ("Heading 3", FONT_PT, L, 6, 6)):
        h = st[name]
        set_font(h, FONT, size)
        h.font.bold, h.font.italic = True, False
        h.font.color.rgb = RGBColor(0, 0, 0)
        pf = h.paragraph_format
        pf.alignment, pf.space_before, pf.space_after = align, Pt(before), Pt(after)
        pf.line_spacing, pf.keep_with_next = BODY_SPACING if name != "Heading 1" else TIGHT_SPACING, True

    def new_style(name, base=normal, size=FONT_PT, align=L, spacing=TIGHT_SPACING, font=FONT):
        s = st.add_style(name, WD_STYLE_TYPE.PARAGRAPH)
        s.base_style = base
        set_font(s, font, size)
        s.paragraph_format.alignment = align
        s.paragraph_format.line_spacing = spacing
        return s

    title_st = new_style("JudulLain", size=H1_PT, align=C)  # DAFTAR ISI title: looks like H1, not in TOC
    title_st.font.bold = True
    title_st.paragraph_format.space_after = Pt(24)
    cap_tab = new_style("CaptionTabel", align=C)
    cap_tab.paragraph_format.space_before, cap_tab.paragraph_format.space_after = Pt(12), Pt(6)
    cap_tab.paragraph_format.keep_with_next = True
    cap_img = new_style("CaptionGambar", align=C)
    cap_img.paragraph_format.space_before, cap_img.paragraph_format.space_after = Pt(6), Pt(12)
    cell_st = new_style("TabelIsi", size=TABLE_PT)
    cell_st.paragraph_format.space_before = cell_st.paragraph_format.space_after = Pt(2)
    code_st = new_style("KodeProgram", size=CODE_PT, font=MONO)
    code_st.paragraph_format.space_before = code_st.paragraph_format.space_after = Pt(6)
    shade(code_st.element.get_or_add_pPr(), CODE_SHADE)
    quote_st = new_style("Kutipan", align=J, spacing=BODY_SPACING)
    quote_st.font.italic = True
    quote_st.paragraph_format.left_indent = quote_st.paragraph_format.right_indent = Cm(1.25)
    quote_st.paragraph_format.space_before = quote_st.paragraph_format.space_after = Pt(6)
    list_st = new_style("Daftar", align=J, spacing=BODY_SPACING)

    # Word: offer to update all fields (TOCs) on open
    upd = OxmlElement("w:updateFields")
    upd.set(qn("w:val"), "true")
    doc.settings.element.append(upd)

    # ---- page setup
    def page_setup(sec):
        sec.page_width, sec.page_height = Cm(PAGE_W_CM), Cm(PAGE_H_CM)
        sec.left_margin, sec.right_margin = Cm(MARGIN_LEFT_CM), Cm(MARGIN_RIGHT_CM)
        sec.top_margin, sec.bottom_margin = Cm(MARGIN_TOP_CM), Cm(MARGIN_BOTTOM_CM)
        sec.footer_distance = Cm(1.5)

    def page_numbers(sec, fmt):
        pg = OxmlElement("w:pgNumType")
        pg.set(qn("w:fmt"), fmt)
        pg.set(qn("w:start"), "1")
        sec._sectPr.append(pg)
        sec.footer.is_linked_to_previous = False
        p = sec.footer.paragraphs[0]
        p.alignment = C
        field(p, "PAGE", "1")

    def field(p, instr, placeholder=""):
        def fc(t):
            r = OxmlElement("w:r")
            e = OxmlElement("w:fldChar")
            e.set(qn("w:fldCharType"), t)
            if t == "begin":
                e.set(qn("w:dirty"), "true")
            r.append(e)
            p._p.append(r)
        fc("begin")
        r = OxmlElement("w:r")
        it = OxmlElement("w:instrText")
        it.set(qn("xml:space"), "preserve")
        it.text = f" {instr} "
        r.append(it)
        p._p.append(r)
        fc("separate")
        p.add_run(placeholder)
        fc("end")

    page_setup(doc.sections[0])

    # ---- inline markdown
    INLINE = re.compile(r"(`[^`]+`|\*\*.+?\*\*|(?<![\w*])\*(?!\s).+?(?<!\s)\*(?![\w*]))")

    def resolve_refs(text):
        def sub(m):
            k = f"{m.group(1).lower()}:{m.group(2)}"
            if k not in refs:
                print(f"WARNING: unknown cross-reference [[{m.group(1)}:{m.group(2)}]]", file=sys.stderr)
                return "??"
            return refs[k]
        return re.sub(r"\[\[(gambar|tabel):([\w\-]+)\]\]", sub, text, flags=re.I)

    def inline(p, text, italic=False):
        for tok in INLINE.split(resolve_refs(text)):
            if not tok:
                continue
            if tok.startswith("`") and tok.endswith("`") and len(tok) > 1:
                r = p.add_run(tok[1:-1])
                r.font.name = MONO
                r._element.rPr.rFonts.set(qn("w:hAnsi"), MONO)
                r.font.size = Pt(FONT_PT - 1)
            elif tok.startswith("**") and tok.endswith("**") and len(tok) > 4:
                r = p.add_run(tok[2:-2])
                r.bold = True
            elif tok.startswith("*") and tok.endswith("*") and len(tok) > 2:
                r = p.add_run(tok[1:-1])
                r.italic = True
                continue
            else:
                r = p.add_run(tok)
            if italic:
                r.italic = True

    def para(text, style="Body Text"):
        p = doc.add_paragraph(style=style)
        inline(p, text, italic=(style == "Kutipan"))
        return p

    def image_path(rel):
        for base in (src_dir, ROOT):
            p = (base / rel).resolve()
            if p.exists():
                break
        else:
            raise SystemExit(f"image not found: {rel}")
        if p.suffix.lower() in (".png", ".jpg", ".jpeg", ".bmp"):
            return p
        from PIL import Image  # webp/gif/tiff -> png
        out = Path(tmp) / (p.stem + f"_{abs(hash(str(p)))}.png")
        with Image.open(p) as im:
            im.save(out)
        return out

    def image_width(path, width):
        if width:
            m = re.fullmatch(r"([\d.]+)\s*(cm|mm|in)", width)
            if not m:
                raise SystemExit(f"bad width {width!r} (use e.g. 12cm)")
            v = float(m.group(1)) * {"cm": 1, "mm": 0.1, "in": 2.54}[m.group(2)]
            return Cm(min(v, IMG_MAX_CM))
        from PIL import Image
        with Image.open(path) as im:
            natural_cm = im.width / (im.info.get("dpi", (96, 96))[0] or 96) * 2.54
        return Cm(min(natural_cm, IMG_MAX_CM))

    # ---- cover (section 1, no page number)
    def cover():
        def line(text, size=FONT_PT, bold=False, before=0, after=0):
            p = doc.add_paragraph()
            p.alignment = C
            p.paragraph_format.line_spacing = TIGHT_SPACING
            p.paragraph_format.space_before, p.paragraph_format.space_after = Pt(before), Pt(after)
            r = p.add_run(text)
            r.bold, r.font.size = bold, Pt(size)
            return p
        line("LAPORAN PROYEK UJIAN AKHIR SEMESTER", 14, True, after=6)
        if meta.get("mata_kuliah"):
            line(f"Mata Kuliah: {meta['mata_kuliah']}", after=30)
        line(str(meta.get("title", "")).upper(), 16, True, after=6)
        if meta.get("subtitle"):
            line(meta["subtitle"], 13, after=6)
        logo = meta.get("logo")
        lp = next((b / logo for b in (src_dir, ROOT) if logo and (b / logo).exists()), None)
        if lp:
            p = doc.add_paragraph()
            p.alignment = C
            p.paragraph_format.space_before = p.paragraph_format.space_after = Pt(30)
            p.add_run().add_picture(str(image_path(lp)), width=Cm(5))
        else:
            if logo:
                print(f"WARNING: logo {logo} not found, skipped", file=sys.stderr)
            line("", after=90)
        line("Disusun oleh:", after=6)
        line(str(meta.get("name", "")), bold=True)
        line(f"NIM: {meta.get('nim', '')}", after=6)
        if meta.get("kelas"):
            line(f"Kelas: {meta['kelas']}", after=6)
        if meta.get("dosen"):
            line(f"Dosen Pengampu: {meta['dosen']}", after=40)
        for k, size in (("prodi", 13), ("fakultas", 13), ("universitas", 14)):
            if meta.get(k):
                line(str(meta[k]).upper(), size, True)
        line(str(meta.get("tahun_akademik", meta.get("tahun", ""))), 13, True, before=6)

    def auto_lists(has_tables, has_images):
        p = doc.add_paragraph("DAFTAR ISI", style="JudulLain")
        p.paragraph_format.page_break_before = True
        field(doc.add_paragraph(), 'TOC \\o "1-2" \\h \\z \\u', "Klik kanan > Update Field untuk memperbarui daftar isi.")
        for title, st_name, present in (("DAFTAR TABEL", "CaptionTabel", has_tables),
                                        ("DAFTAR GAMBAR", "CaptionGambar", has_images)):
            if present:
                h = doc.add_heading(title, level=1)
                h.paragraph_format.page_break_before = True
                field(doc.add_paragraph(), f'TOC \\h \\z \\t "{st_name},1"', "Klik kanan > Update Field.")

    cover()
    sec = doc.add_section(WD_SECTION.NEW_PAGE)
    page_numbers(sec, "lowerRoman")
    fresh_page, body_started, in_refs = True, False, False
    has_tables = any(k == "table" and p.get("label") for k, p in blocks)
    has_images = any(k == "image" for k, p in blocks)

    for kind, p in blocks:
        if kind == "h1":
            in_refs = p.upper().startswith("DAFTAR PUSTAKA")
            if not body_started and chapter_tag(p) not in ("", "L"):
                auto_lists(has_tables, has_images)
                sec = doc.add_section(WD_SECTION.NEW_PAGE)
                page_numbers(sec, "decimal")
                body_started, fresh_page = True, True
            h = doc.add_heading(level=1)
            parts = re.match(r"^(BAB\s+[IVXLC]+)\s+(.*)$", p, re.I)
            if parts:  # "BAB I" and title on two lines, as usual in Indonesian reports
                h.add_run(parts.group(1).upper())
                h.add_run().add_break(WD_BREAK.LINE)
                h.add_run(parts.group(2).upper())
            else:
                h.add_run(p.upper())
            h.paragraph_format.page_break_before = not fresh_page
        elif kind in ("h2", "h3"):
            inline(doc.add_heading(level=int(kind[1])), p)
        elif kind == "para":
            q = para(p)
            if in_refs:  # APA: hanging indent, no first-line indent
                q.paragraph_format.left_indent = Cm(FIRST_INDENT_CM)
                q.paragraph_format.first_line_indent = Cm(-FIRST_INDENT_CM)
                q.alignment = L  # long URLs: no justify gaps
        elif kind == "quote":
            para(p, "Kutipan")
        elif kind == "li":
            q = doc.add_paragraph(style="Daftar")
            indent = 0.75 + 0.75 * p["level"]
            q.paragraph_format.left_indent = Cm(indent)
            q.paragraph_format.first_line_indent = Cm(-0.75)
            q.paragraph_format.tab_stops.add_tab_stop(Cm(indent))
            q.add_run(("–" if p["level"] and p["marker"] == "•" else p["marker"]) + "\t")
            inline(q, p["text"])
        elif kind == "code":
            q = doc.add_paragraph(style="KodeProgram")
            for j, ln in enumerate(p.split("\n")):
                if j:
                    q.add_run().add_break(WD_BREAK.LINE)
                q.add_run(ln.replace("\t", "    "))
        elif kind == "pagebreak":
            doc.add_paragraph().add_run().add_break(WD_BREAK.PAGE)
        elif kind == "image":
            q = doc.add_paragraph()
            q.alignment = C
            q.paragraph_format.keep_with_next = True
            q.paragraph_format.line_spacing = TIGHT_SPACING
            q.paragraph_format.space_before = Pt(6)
            path = image_path(p["path"])
            q.add_run().add_picture(str(path), width=image_width(path, p["width"]))
            inline(doc.add_paragraph(style="CaptionGambar"), f"{p['label']} {p['caption']}".strip())
        elif kind == "table":
            if p.get("label"):
                inline(doc.add_paragraph(style="CaptionTabel"), f"{p['label']} {p['caption']}")
            rows = p["rows"]
            ncols = max(len(r) for r in rows)
            t = doc.add_table(rows=len(rows), cols=ncols)
            t.style = st["Table Grid"]
            t.alignment = WD_TABLE_ALIGNMENT.CENTER
            tblpr = t._tbl.tblPr
            w = tblpr.find(qn("w:tblW"))
            if w is None:
                w = OxmlElement("w:tblW")
                tblpr.append(w)
            w.set(qn("w:type"), "pct")
            w.set(qn("w:w"), "5000")  # 100% of text width
            t.autofit = True
            # column widths ~ longest cell text (clamped), instead of LibreOffice's equal split
            plain = [[re.sub(r"[*`]", "", c) for c in r] for r in rows]
            cells = [[r[ci] for r in plain if ci < len(r)] for ci in range(ncols)]
            # each column gets at least its longest word (no mid-word breaks in codes/headers); the rest of
            # the text width is shared in proportion to how much longer the column's longest cell is
            text_w = Cm(PAGE_W_CM - MARGIN_LEFT_CM - MARGIN_RIGHT_CM)
            word = [max(len(w) for c in col for w in (c.split() or [""])) for col in cells]
            mins = [Cm((n + 2) * 0.23) for n in word]
            extra = [max(0, min(40, max(map(len, col))) - n) for col, n in zip(cells, word)]
            spare = text_w - sum(mins)
            if spare > 0 and sum(extra):
                widths = [m + int(spare * e / sum(extra)) for m, e in zip(mins, extra)]
            else:
                widths = [int(text_w * m / sum(mins)) for m in mins]
            for ci, col in enumerate(t.columns):
                col.width = widths[ci]
                for cell in col.cells:
                    cell.width = widths[ci]
            for ri, row in enumerate(rows):
                tr = t.rows[ri]
                if ri == 0:
                    trpr = tr._tr.get_or_add_trPr()
                    hdr = OxmlElement("w:tblHeader")
                    hdr.set(qn("w:val"), "true")
                    trpr.append(hdr)
                for ci in range(ncols):
                    cell = tr.cells[ci]
                    cp = cell.paragraphs[0]
                    cp.style = st["TabelIsi"]
                    a = (p["aligns"] or [])[ci] if ci < len(p["aligns"] or []) else "l"
                    cp.alignment = C if ri == 0 else {"l": L, "c": C, "r": R}[a]
                    inline(cp, row[ci] if ci < len(row) else "")
                    if ri == 0:
                        for r in cp.runs:
                            r.bold = True
                        shade(cell._tc.get_or_add_tcPr(), HEADER_SHADE)
            doc.add_paragraph().paragraph_format.line_spacing = TIGHT_SPACING  # gap after table
        fresh_page = False

    if not body_started:  # no BAB at all: still emit the lists
        auto_lists(has_tables, has_images)
    doc.save(out_docx)


# ---------------------------------------------------------------- PDF via LibreOffice UNO
def uno_to_pdf(docx, pdf):
    """Runs under the system python (has `uno`). Updates every index (TOC) then exports PDF."""
    import uno
    from com.sun.star.beans import PropertyValue

    def pv(n, v):
        x = PropertyValue()
        x.Name, x.Value = n, v
        return x

    profile = tempfile.mkdtemp(prefix="lo_profile_")
    pipe = f"laporan_{os.getpid()}"
    proc = subprocess.Popen([SOFFICE, f"-env:UserInstallation={Path(profile).as_uri()}", "--headless",
                             "--invisible", "--norestore", "--nologo", f"--accept=pipe,name={pipe};urp;"],
                            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    desktop = None
    try:
        local = uno.getComponentContext()
        resolver = local.ServiceManager.createInstanceWithContext("com.sun.star.bridge.UnoUrlResolver", local)
        for _ in range(120):
            try:
                ctx = resolver.resolve(f"uno:pipe,name={pipe};urp;StarOffice.ComponentContext")
                break
            except Exception:
                if proc.poll() is not None:
                    raise SystemExit("soffice exited before accepting connections")
                time.sleep(0.5)
        else:
            raise SystemExit("could not connect to soffice")
        desktop = ctx.ServiceManager.createInstanceWithContext("com.sun.star.frame.Desktop", ctx)
        doc = desktop.loadComponentFromURL(Path(docx).resolve().as_uri(), "_blank", 0, (pv("Hidden", True),))
        idx = doc.getDocumentIndexes()
        for _ in range(2):  # 2nd pass: page numbers settle after the lists got their real length
            for i in range(idx.getCount()):
                idx.getByIndex(i).update()
            doc.refresh()
        print(f"updated {idx.getCount()} index(es)")
        doc.storeToURL(Path(pdf).resolve().as_uri(), (pv("FilterName", "writer_pdf_Export"),))
        doc.close(True)
    finally:
        try:
            if desktop is not None:
                desktop.terminate()
        except Exception:
            pass
        try:
            proc.wait(timeout=20)
        except subprocess.TimeoutExpired:
            proc.kill()
        shutil.rmtree(profile, ignore_errors=True)


# ---------------------------------------------------------------- main
def safe(s):
    return re.sub(r"[^\w\-]+", "", str(s).replace(" ", "")) or "X"


def main():
    if len(sys.argv) == 4 and sys.argv[1] == "--uno-pdf":
        return uno_to_pdf(sys.argv[2], sys.argv[3])
    ap = argparse.ArgumentParser()
    ap.add_argument("--src", type=Path, default=SRC)
    ap.add_argument("--no-pdf", action="store_true")
    args = ap.parse_args()
    import yaml

    src = args.src.resolve()
    meta = yaml.safe_load((src / "00_meta.yaml").read_text(encoding="utf-8")) or {}
    # Personal data (name, NIM, ...) lives in 00_meta.local.yaml, which is gitignored: the repo is public.
    local = src / "00_meta.local.yaml"
    if local.exists():
        meta.update(yaml.safe_load(local.read_text(encoding="utf-8")) or {})
    # "[PLACEHOLDER]" in the chapters -> value from meta, so the Markdown in git stays anonymous
    fill = {"[NAMA LENGKAP]": "name", "[NIM]": "nim", "[KELAS]": "kelas", "[PROGRAM STUDI]": "prodi",
            "[DOSEN PENGAMPU]": "dosen", "[TAHUN AKADEMIK]": "tahun_akademik", "[KOTA]": "kota",
            "[TANGGAL]": "tanggal", "[TAUTAN VIDEO YOUTUBE]": "tautan_video", "[TAUTAN APLIKASI]": "tautan_aplikasi"}
    files = sorted(f for f in src.glob("[0-9][0-9]_*.md"))
    if not files:
        print(f"WARNING: no NN_*.md chapter files in {src}", file=sys.stderr)
    blocks = []
    for f in files:
        text = f.read_text(encoding="utf-8")
        for ph, key in fill.items():
            if meta.get(key) and not str(meta[key]).startswith("["):
                text = text.replace(ph, str(meta[key]))
        blocks += parse_md(text)
    refs = number_captions(blocks)

    OUT.mkdir(parents=True, exist_ok=True)
    name = meta.get("filename") or f"UAS_AI_{safe(meta.get('nim', 'NIM'))}_{safe(meta.get('name', 'NamaLengkap'))}"
    docx_path, pdf_path = OUT / f"{name}.docx", OUT / f"{name}.pdf"
    with tempfile.TemporaryDirectory() as tmp:
        build_docx(meta, blocks, refs, src, docx_path, tmp)
    print(f"wrote {docx_path.relative_to(ROOT)}")
    if not args.no_pdf:
        subprocess.run([UNO_PYTHON, __file__, "--uno-pdf", str(docx_path), str(pdf_path)], check=True)
        print(f"wrote {pdf_path.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
