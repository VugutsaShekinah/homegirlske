r"""
Build the HomeGirls KE learning guides (PDF) from Markdown sources.

    .\venv\Scripts\python.exe docs\learning_materials\build_pdfs.py

Sources: docs/learning_materials/src/NN_Title.md  ->  docs/learning_materials/NN_Title.pdf

Supported Markdown subset
-------------------------
# Title                      first line of the file: document title
## Heading / ### Subheading  numbered in the table of contents
paragraphs, **bold**, `code`, [text](url)
- bullet / 1. numbered lists
```lang ... ```              code block (ASCII diagrams go here too)
| a | b |                    tables (first row is the header)
> text                       callout box
@include path/to/file.py     insert a repository file as a code block
@include path.py:10-40       ...or only lines 10 to 40
---                          page break
"""

from __future__ import annotations

import re
import sys
from datetime import date
from pathlib import Path

from reportlab.lib import colors
from reportlab.lib.enums import TA_LEFT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import (KeepTogether, ListFlowable, ListItem, PageBreak, Paragraph,
                                Preformatted, SimpleDocTemplate, Spacer, Table, TableStyle)
from reportlab.platypus.tableofcontents import TableOfContents

ROOT = Path(__file__).resolve().parents[2]          # repository root
SRC = Path(__file__).resolve().parent / "src"
OUT = Path(__file__).resolve().parent

# Code font: the built-in Courier lacks box-drawing glyphs used in the diagrams.
# Register Consolas (present on Windows) when available, else fall back.
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont

CODE_FONT = "Courier"
for _candidate in ("C:/Windows/Fonts/consola.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf"):
    if Path(_candidate).exists():
        pdfmetrics.registerFont(TTFont("CodeMono", _candidate))
        CODE_FONT = "CodeMono"
        break

# Glyphs Consolas does not have, mapped to ASCII look-alikes.
GLYPH_FALLBACK = str.maketrans({"\u25b6": ">", "\u25c0": "<", "\u21a9": "~", "\u25b2": "^", "\u25bc": "v"})

MAGENTA = colors.HexColor("#D81B75")
PLUM = colors.HexColor("#54204F")
BLUSH = colors.HexColor("#FCE4EC")
CREAM = colors.HexColor("#F8F6F2")
CHARCOAL = colors.HexColor("#29252B")

# ---------------------------------------------------------------------------
# Styles
# ---------------------------------------------------------------------------
base = getSampleStyleSheet()
S = {
    "title": ParagraphStyle("title", parent=base["Title"], fontName="Helvetica-Bold", fontSize=26,
                            leading=32, textColor=PLUM, spaceAfter=6, alignment=TA_LEFT),
    "subtitle": ParagraphStyle("subtitle", parent=base["Normal"], fontSize=12, textColor=MAGENTA,
                               spaceAfter=18),
    "h1": ParagraphStyle("h1", parent=base["Heading1"], fontName="Helvetica-Bold", fontSize=17,
                         leading=21, textColor=PLUM, spaceBefore=16, spaceAfter=8),
    "h2": ParagraphStyle("h2", parent=base["Heading2"], fontName="Helvetica-Bold", fontSize=13,
                         leading=17, textColor=MAGENTA, spaceBefore=12, spaceAfter=5),
    "body": ParagraphStyle("body", parent=base["Normal"], fontSize=10.5, leading=15,
                           textColor=CHARCOAL, spaceAfter=7),
    "bullet": ParagraphStyle("bullet", parent=base["Normal"], fontSize=10.5, leading=15,
                             textColor=CHARCOAL),
    "code": ParagraphStyle("code", parent=base["Code"], fontName=CODE_FONT, fontSize=8.2,
                           leading=10.5, textColor=CHARCOAL, backColor=CREAM, borderPadding=6,
                           leftIndent=4, spaceBefore=4, spaceAfter=10),
    "codecap": ParagraphStyle("codecap", parent=base["Normal"], fontSize=8.5, textColor=PLUM,
                              fontName="Helvetica-Bold", spaceBefore=6, spaceAfter=2),
    "callout": ParagraphStyle("callout", parent=base["Normal"], fontSize=10.5, leading=15,
                              textColor=PLUM, backColor=BLUSH, borderPadding=8, leftIndent=6,
                              spaceBefore=6, spaceAfter=12),
    "toc1": ParagraphStyle("toc1", fontSize=11, leading=16, textColor=PLUM, fontName="Helvetica-Bold"),
    "toc2": ParagraphStyle("toc2", fontSize=10, leading=14, textColor=CHARCOAL, leftIndent=14),
    "cell": ParagraphStyle("cell", parent=base["Normal"], fontSize=9, leading=12, textColor=CHARCOAL),
    "cellh": ParagraphStyle("cellh", parent=base["Normal"], fontSize=9, leading=12,
                            textColor=colors.white, fontName="Helvetica-Bold"),
}

# ---------------------------------------------------------------------------
# Inline markdown -> ReportLab mini-HTML
# ---------------------------------------------------------------------------
def esc(text: str) -> str:
    return text.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def inline(text: str) -> str:
    text = esc(text)
    # Protect code spans first so * inside them is left alone.
    spans: list[str] = []

    def stash(m):
        spans.append(f'<font face="{CODE_FONT}" size="9" color="#B5155F">{m.group(1).translate(GLYPH_FALLBACK)}</font>')
        return f"\x00{len(spans) - 1}\x00"

    text = re.sub(r"`([^`]+)`", stash, text)
    text = re.sub(r"\*\*([^*]+)\*\*", r"<b>\1</b>", text)
    text = re.sub(r"(?<![\w*])\*([^*\s][^*]*?)\*(?![\w*])", r"<i>\1</i>", text)
    text = re.sub(r"\[([^\]]+)\]\(([^)]+)\)", r'<link href="\2" color="#D81B75"><u>\1</u></link>', text)
    text = re.sub(r"\x00(\d+)\x00", lambda m: spans[int(m.group(1))], text)
    return text


def wrap_code(text: str, width: int = 96) -> str:
    out = []
    for line in text.replace("\t", "    ").translate(GLYPH_FALLBACK).splitlines():
        while len(line) > width:
            out.append(line[:width] + "~")
            line = "    " + line[width:]
        out.append(line)
    return "\n".join(out)


def code_block(text: str, caption: str | None = None):
    flow = []
    if caption:
        flow.append(Paragraph(esc(caption), S["codecap"]))
    flow.append(Preformatted(wrap_code(text), S["code"]))
    return flow


def include_file(spec: str):
    path, _, rng = spec.partition(":")
    full = ROOT / path
    if not full.exists():
        raise FileNotFoundError(f"@include target missing: {path}")
    lines = full.read_text(encoding="utf-8").splitlines()
    if rng:
        a, b = rng.split("-")
        lines = lines[int(a) - 1:int(b)]
        caption = f"{path} (lines {a}-{b})"
    else:
        caption = path
    return code_block("\n".join(lines), caption)


# ---------------------------------------------------------------------------
# Document template with TOC + page numbers
# ---------------------------------------------------------------------------
class GuideDoc(SimpleDocTemplate):
    def __init__(self, filename, title, **kw):
        super().__init__(filename, pagesize=A4, leftMargin=20 * mm, rightMargin=20 * mm,
                         topMargin=22 * mm, bottomMargin=20 * mm, title=title,
                         author="HomeGirls KE project", **kw)
        self.guide_title = title

    def afterFlowable(self, flowable):
        if isinstance(flowable, Paragraph) and flowable.style.name in ("h1", "h2"):
            level = 0 if flowable.style.name == "h1" else 1
            text = flowable.getPlainText()
            key = f"h{self.page}-{abs(hash(text)) % 10**8}"
            self.canv.bookmarkPage(key)
            self.notify("TOCEntry", (level, text, self.page, key))

    def on_page(self, canv, doc):
        canv.saveState()
        canv.setFont("Helvetica", 8)
        canv.setFillColor(PLUM)
        canv.drawString(20 * mm, A4[1] - 14 * mm, "HomeGirls KE learning guide")
        canv.drawRightString(A4[0] - 20 * mm, A4[1] - 14 * mm, self.guide_title)
        canv.setStrokeColor(MAGENTA)
        canv.setLineWidth(0.8)
        canv.line(20 * mm, A4[1] - 16 * mm, A4[0] - 20 * mm, A4[1] - 16 * mm)
        canv.drawCentredString(A4[0] / 2, 11 * mm, f"Page {doc.page}")
        canv.restoreState()


# ---------------------------------------------------------------------------
# Markdown parser (line based)
# ---------------------------------------------------------------------------
def parse(md: str):
    lines = md.splitlines()
    story = []
    title = None
    i = 0
    para: list[str] = []

    def flush_para():
        nonlocal para
        if para:
            story.append(Paragraph(inline(" ".join(para)), S["body"]))
            para = []

    while i < len(lines):
        line = lines[i]
        stripped = line.strip()

        if stripped.startswith("```"):
            flush_para()
            i += 1
            buf = []
            while i < len(lines) and not lines[i].strip().startswith("```"):
                buf.append(lines[i]); i += 1
            story.extend(code_block("\n".join(buf)))
            i += 1
            continue

        if stripped.startswith("@include "):
            flush_para()
            story.extend(include_file(stripped[len("@include "):].strip()))
            i += 1
            continue

        if stripped == "---":
            flush_para(); story.append(PageBreak()); i += 1; continue

        if stripped.startswith("# ") and title is None:
            title = stripped[2:].strip(); i += 1; continue
        if stripped.startswith("## "):
            flush_para(); story.append(Paragraph(inline(stripped[3:]), S["h1"])); i += 1; continue
        if stripped.startswith("### "):
            flush_para(); story.append(Paragraph(inline(stripped[4:]), S["h2"])); i += 1; continue

        if stripped.startswith("> "):
            flush_para()
            buf = []
            while i < len(lines) and lines[i].strip().startswith("> "):
                buf.append(lines[i].strip()[2:]); i += 1
            story.append(Paragraph(inline(" ".join(buf)), S["callout"]))
            continue

        if re.match(r"^(-|\*|\d+\.)\s", stripped):
            flush_para()
            items, numbered = [], stripped[0].isdigit()
            while i < len(lines) and re.match(r"^(-|\*|\d+\.)\s", lines[i].strip()):
                text = re.sub(r"^(-|\*|\d+\.)\s", "", lines[i].strip())
                i += 1
                # continuation lines indented by 2+ spaces
                while i < len(lines) and lines[i].startswith("  ") and lines[i].strip() and not re.match(r"^(-|\*|\d+\.)\s", lines[i].strip()):
                    text += " " + lines[i].strip(); i += 1
                items.append(ListItem(Paragraph(inline(text), S["bullet"]), leftIndent=14))
            story.append(ListFlowable(items, bulletType="1" if numbered else "bullet",
                                      bulletFontSize=9, leftIndent=14, bulletColor=MAGENTA, spaceAfter=8))
            continue

        if stripped.startswith("|"):
            flush_para()
            rows = []
            while i < len(lines) and lines[i].strip().startswith("|"):
                cells = [c.strip() for c in lines[i].strip().strip("|").split("|")]
                if not all(re.match(r"^:?-+:?$", c) for c in cells):
                    rows.append(cells)
                i += 1
            data = [[Paragraph(inline(c), S["cellh"]) for c in rows[0]]] + \
                   [[Paragraph(inline(c), S["cell"]) for c in r] for r in rows[1:]]
            ncols = max(len(r) for r in data)
            avail = A4[0] - 40 * mm
            t = Table(data, colWidths=[avail / ncols] * ncols, repeatRows=1)
            t.setStyle(TableStyle([
                ("BACKGROUND", (0, 0), (-1, 0), PLUM),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, CREAM]),
                ("GRID", (0, 0), (-1, -1), 0.4, BLUSH),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("LEFTPADDING", (0, 0), (-1, -1), 5), ("RIGHTPADDING", (0, 0), (-1, -1), 5),
            ]))
            story.append(t); story.append(Spacer(1, 8))
            continue

        if not stripped:
            flush_para(); i += 1; continue

        para.append(stripped); i += 1

    flush_para()
    return title or "Untitled", story


def build(src: Path) -> Path:
    title, body = parse(src.read_text(encoding="utf-8"))
    out = OUT / (src.stem + ".pdf")
    doc = GuideDoc(str(out), title)
    toc = TableOfContents()
    toc.levelStyles = [S["toc1"], S["toc2"]]
    toc.dotsMinLevel = 0
    story = [
        Paragraph(esc(title), S["title"]),
        Paragraph(f"HomeGirls KE website learning guide - built {date.today().isoformat()} "
                  f"from the repository code", S["subtitle"]),
        # "Contents" uses a copy of the h1 style under another name so afterFlowable
        # does not add the contents page to its own listing.
        Paragraph("Contents", ParagraphStyle("h1contents", parent=S["h1"])), toc, PageBreak(),
    ] + body
    doc.multiBuild(story, onFirstPage=doc.on_page, onLaterPages=doc.on_page)
    return out


def main(argv):
    targets = sorted(SRC.glob("*.md"))
    if len(argv) > 1:
        targets = [t for t in targets if any(a in t.name for a in argv[1:])]
    for src in targets:
        out = build(src)
        print(f"built {out.relative_to(ROOT)} ({out.stat().st_size // 1024} KB)")


if __name__ == "__main__":
    main(sys.argv)
