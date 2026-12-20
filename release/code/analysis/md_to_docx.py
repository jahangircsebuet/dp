#!/usr/bin/env python3
"""Markdown -> .docx converter covering the constructs this plan uses:
ATX headings, pipe tables, bullet/numbered/checkbox lists with wrapped
continuation lines, blockquotes, fenced code, and inline **bold** /
*italic* / `code`.

Written rather than shelled out because neither pandoc nor libreoffice is
installed on this host.
"""
import sys, re, os
from docx import Document
from docx.shared import Pt, RGBColor, Inches
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.oxml.ns import qn
from docx.oxml import OxmlElement

MONO = "Consolas"
BODY = "Calibri"

# --------------------------------------------------------------- inline
# Markdown nests: **bold with `code` inside**, **bold with *italic* inside**.
# A single flat split cannot handle that -- a flat `\*\*[^*]+\*\*` keeps the
# backticks literal in the first case and fails to match at all in the
# second. So parse recursively: find the earliest marker, emit the text
# before it, recurse into its contents carrying the accumulated style.
BOLD_RE = re.compile(r"\*\*(.+?)\*\*", re.S)
ITAL_RE = re.compile(r"(?<!\*)\*(?!\*)([^*]+?)\*(?!\*)")
CODE_RE = re.compile(r"`([^`]+)`")

def _emit(par, text, bold, italic, mono, size, color):
    if not text:
        return
    text = text.replace(r"\_", "_").replace(r"\#", "#").replace(r"\$", "$")
    r = par.add_run(text)
    r.bold, r.italic = bold, italic
    r.font.name = MONO if mono else BODY
    if mono:
        r.font.size = Pt(9)
        r.font.color.rgb = RGBColor(0xB0, 0x30, 0x60)
    else:
        if size:
            r.font.size = size
        if color:
            r.font.color.rgb = color

def add_runs(par, text, base_bold=False, base_italic=False, size=None,
             color=None, _depth=0):
    """Emit runs for one line, honouring nested `code`/**bold**/*italic*."""
    if _depth > 6 or not text:
        _emit(par, text, base_bold, base_italic, False, size, color)
        return
    pos = 0
    while pos < len(text):
        cands = []
        for kind, rx in (("code", CODE_RE), ("bold", BOLD_RE), ("ital", ITAL_RE)):
            m = rx.search(text, pos)
            if m:
                cands.append((m.start(), kind, m))
        if not cands:
            _emit(par, text[pos:], base_bold, base_italic, False, size, color)
            return
        start, kind, m = min(cands, key=lambda c: c[0])
        _emit(par, text[pos:start], base_bold, base_italic, False, size, color)
        inner = m.group(1)
        if kind == "code":
            _emit(par, inner, base_bold, base_italic, True, size, color)
        elif kind == "bold":
            add_runs(par, inner, True, base_italic, size, color, _depth + 1)
        else:
            add_runs(par, inner, base_bold, True, size, color, _depth + 1)
        pos = m.end()

def shade(cell_or_par, hexcolor):
    el = OxmlElement("w:shd")
    el.set(qn("w:val"), "clear"); el.set(qn("w:fill"), hexcolor)
    (cell_or_par._tc if hasattr(cell_or_par, "_tc") else
     cell_or_par._p.get_or_add_pPr()).append(el)

def left_bar(par, hexcolor="4472C4"):
    pPr = par._p.get_or_add_pPr()
    bd = OxmlElement("w:pBdr"); lf = OxmlElement("w:left")
    lf.set(qn("w:val"), "single"); lf.set(qn("w:sz"), "18")
    lf.set(qn("w:space"), "8"); lf.set(qn("w:color"), hexcolor)
    bd.append(lf); pPr.append(bd)

# ---------------------------------------------------------------- blocks
def split_row(line):
    s = line.strip()
    if s.startswith("|"): s = s[1:]
    if s.endswith("|"): s = s[:-1]
    return [c.strip() for c in s.split("|")]

def is_sep(line):
    return bool(re.fullmatch(r"\|?[\s:\-|]+\|?", line.strip())) and "-" in line

def convert(md_path, docx_path):
    lines = open(md_path, encoding="utf-8").read().split("\n")
    doc = Document()
    st = doc.styles["Normal"]
    st.font.name = BODY; st.font.size = Pt(10.5)
    st.paragraph_format.space_after = Pt(6)
    for s in doc.sections:
        s.left_margin = s.right_margin = Inches(0.8)
        s.top_margin = s.bottom_margin = Inches(0.7)

    i, n = 0, len(lines)
    counts = {"heading": 0, "table": 0, "list": 0, "code": 0, "quote": 0, "para": 0}
    while i < n:
        line = lines[i]
        s = line.strip()

        if not s:
            i += 1; continue

        # fenced code
        if s.startswith("```"):
            i += 1; buf = []
            while i < n and not lines[i].strip().startswith("```"):
                buf.append(lines[i]); i += 1
            i += 1
            p = doc.add_paragraph()
            p.paragraph_format.left_indent = Inches(0.25)
            p.paragraph_format.space_before = Pt(4); p.paragraph_format.space_after = Pt(8)
            shade(p, "F2F2F2")
            r = p.add_run("\n".join(buf))
            r.font.name = MONO; r.font.size = Pt(8.5)
            counts["code"] += 1; continue

        # headings
        m = re.match(r"^(#{1,4})\s+(.*)$", s)
        if m:
            lvl, txt = len(m.group(1)), m.group(2)
            p = doc.add_paragraph()
            p.style = doc.styles[f"Heading {min(lvl,4)}"]
            p.paragraph_format.space_before = Pt(14 if lvl <= 2 else 10)
            p.paragraph_format.space_after = Pt(5)
            add_runs(p, txt, base_bold=(lvl >= 3))
            for r in p.runs:
                r.font.color.rgb = RGBColor(0x1F, 0x3B, 0x63)
                if not r.font.name == MONO:
                    r.font.name = BODY
                r.font.size = Pt({1: 19, 2: 14.5, 3: 11.5, 4: 10.5}[min(lvl, 4)])
            counts["heading"] += 1; i += 1; continue

        # horizontal rule
        if re.fullmatch(r"-{3,}|_{3,}|\*{3,}", s):
            p = doc.add_paragraph()
            pPr = p._p.get_or_add_pPr(); bd = OxmlElement("w:pBdr")
            bt = OxmlElement("w:bottom")
            bt.set(qn("w:val"), "single"); bt.set(qn("w:sz"), "6")
            bt.set(qn("w:space"), "1"); bt.set(qn("w:color"), "BFBFBF")
            bd.append(bt); pPr.append(bd)
            i += 1; continue

        # tables
        if s.startswith("|") and i + 1 < n and is_sep(lines[i + 1]):
            header = split_row(lines[i]); i += 2
            rows = []
            while i < n and lines[i].strip().startswith("|"):
                rows.append(split_row(lines[i])); i += 1
            ncol = max([len(header)] + [len(r) for r in rows])
            t = doc.add_table(rows=1, cols=ncol)
            t.style = "Table Grid"
            t.alignment = WD_TABLE_ALIGNMENT.CENTER
            t.autofit = True
            for j in range(ncol):
                c = t.rows[0].cells[j]
                c.text = ""
                add_runs(c.paragraphs[0], header[j] if j < len(header) else "",
                         base_bold=True)
                for r in c.paragraphs[0].runs:
                    r.font.size = Pt(8.5)
                shade(c, "DCE6F1")
            for row in rows:
                cells = t.add_row().cells
                for j in range(ncol):
                    cells[j].text = ""
                    add_runs(cells[j].paragraphs[0], row[j] if j < len(row) else "")
                    for r in cells[j].paragraphs[0].runs:
                        r.font.size = Pt(8.5)
                    cells[j].paragraphs[0].paragraph_format.space_after = Pt(2)
            doc.add_paragraph().paragraph_format.space_after = Pt(4)
            counts["table"] += 1; continue

        # blockquote (may span lines)
        if s.startswith(">"):
            buf = []
            while i < n and lines[i].strip().startswith(">"):
                buf.append(re.sub(r"^\s*>\s?", "", lines[i])); i += 1
            p = doc.add_paragraph()
            p.paragraph_format.left_indent = Inches(0.22)
            p.paragraph_format.space_before = Pt(5); p.paragraph_format.space_after = Pt(7)
            left_bar(p)
            add_runs(p, " ".join(x.strip() for x in buf if x.strip()))
            for r in p.runs:
                if r.font.name != MONO:
                    r.font.size = Pt(10)
            counts["quote"] += 1; continue

        # lists: bullet, checkbox, numbered -- with wrapped continuation lines
        m = re.match(r"^(\s*)([-*]|\d+\.)\s+(.*)$", line)
        if m:
            indent, marker, txt = m.group(1), m.group(2), m.group(3)
            i += 1
            # absorb continuation lines (indented, not a new list item/table)
            while (i < n and lines[i].strip()
                   and not re.match(r"^\s*([-*]|\d+\.)\s+", lines[i])
                   and not lines[i].strip().startswith(("|", "#", ">", "```"))
                   and lines[i].startswith((" ", "\t"))):
                txt += " " + lines[i].strip(); i += 1
            box = re.match(r"^\[([ xX])\]\s*(.*)$", txt)
            style = "List Bullet"
            if box:
                txt = ("\u2611 " if box.group(1).lower() == "x" else "\u2610 ") + box.group(2)
                style = None
            elif marker[0].isdigit():
                # Literal numbers, NOT Word's List Number style. The document
                # contains several independent numbered lists (master
                # instructions 1-12, execution order 1-4, ...); auto-numbering
                # would run them together and renumber 1-4 as 13-16.
                txt = f"{marker} {txt}"
                style = None
            p = doc.add_paragraph(style=style) if style else doc.add_paragraph()
            p.paragraph_format.left_indent = Inches(0.3 + 0.25 * (len(indent) // 2))
            p.paragraph_format.space_after = Pt(3)
            add_runs(p, txt)
            counts["list"] += 1; continue

        # plain paragraph: join wrapped lines
        buf = [s]; i += 1
        while (i < n and lines[i].strip()
               and not re.match(r"^\s*([-*]|\d+\.)\s+", lines[i])
               and not lines[i].strip().startswith(("|", "#", ">", "```"))
               and not re.fullmatch(r"-{3,}", lines[i].strip())):
            buf.append(lines[i].strip()); i += 1
        p = doc.add_paragraph()
        p.paragraph_format.space_after = Pt(7)
        add_runs(p, " ".join(buf))
        counts["para"] += 1

    doc.save(docx_path)
    return counts

if __name__ == "__main__":
    src, dst = sys.argv[1], sys.argv[2]
    c = convert(src, dst)
    print(f"wrote {dst}")
    print("blocks:", c)
