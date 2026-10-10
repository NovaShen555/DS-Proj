"""Build the Chinese report from Markdown, including rendered LaTeX math.

Normal use: python scripts/build_report.py
Split runtimes: --math-only then --pdf-only (reuse tmp/report-math).
This is a document renderer, not a recommendation algorithm implementation.
"""
from __future__ import annotations

import argparse
import hashlib
import html
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "docs" / "调研报告.md"
OUTPUT = ROOT / "output" / "pdf" / "推荐引擎课程项目调研报告.pdf"
CACHE = ROOT / "tmp" / "report-math"


def key(formula: str) -> str:
    return hashlib.sha256(formula.strip().encode()).hexdigest()[:20]


def render_math(source: str) -> None:
    import matplotlib
    matplotlib.use("Agg")
    from matplotlib.font_manager import FontProperties
    from matplotlib.mathtext import math_to_image
    from PIL import Image

    CACHE.mkdir(parents=True, exist_ok=True)
    formulas = re.findall(r"\$\$(.*?)\$\$|(?<!\$)\$([^$\n]+)\$(?!\$)", source, re.S)
    manifest = {}
    for display, inline in formulas:
        formula = (display or inline).strip()
        digest = key(formula)
        path = CACHE / f"{digest}.png"
        math_to_image("$" + formula + "$", str(path),
                      prop=FontProperties(size=11), dpi=220, format="png", color="#172B43")
        with Image.open(path) as im:
            width, height = im.size
        manifest[digest] = {"width": width * 72 / 220, "height": height * 72 / 220,
                            "formula": formula}
    (CACHE / "manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Rendered {len(manifest)} distinct formulas")


def render_pdf(source: str, body_font: str | None, bold_font: str | None) -> None:
    from reportlab.lib import colors
    from reportlab.lib.enums import TA_CENTER
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.styles import ParagraphStyle
    from reportlab.pdfbase import pdfmetrics
    from reportlab.pdfbase.ttfonts import TTFont
    from reportlab.platypus import (BaseDocTemplate, Frame, PageTemplate, Paragraph as RLParagraph,
                                   Spacer, PageBreak, CondPageBreak, Table, TableStyle, Image, KeepTogether)
    from reportlab.platypus.tableofcontents import TableOfContents

    class Paragraph(RLParagraph):
        """Make embedded images safe for ReportLab's CJK line splitter."""
        def __init__(self, *args, **kwargs):
            super().__init__(*args, **kwargs)
            for frag in self.frags:
                if hasattr(frag, "cbDefn") and not frag.text:
                    # The splitter requires a character; image drawing uses cbDefn.
                    frag.text = "\ufffc"

    body_path = Path(body_font or "C:/Windows/Fonts/simsun.ttc")
    bold_path = Path(bold_font or "C:/Windows/Fonts/simhei.ttf")
    if not body_path.exists() or not bold_path.exists():
        raise SystemExit("Please supply Chinese TrueType fonts via --font and --bold-font")
    pdfmetrics.registerFont(TTFont("BodyCN", str(body_path), subfontIndex=0))
    pdfmetrics.registerFont(TTFont("BoldCN", str(bold_path)))
    pdfmetrics.registerFontFamily("BodyCN", normal="BodyCN", bold="BoldCN", italic="BodyCN", boldItalic="BoldCN")
    ink = colors.HexColor("#172B43")
    teal = colors.HexColor("#087F8C")
    muted = colors.HexColor("#63758A")
    width, height = A4
    usable = width - 108
    styles = {
        "body": ParagraphStyle("body", fontName="BodyCN", fontSize=10.2, leading=16.3,
                               textColor=ink, wordWrap="CJK", spaceAfter=7),
        "h1": ParagraphStyle("h1", fontName="BoldCN", fontSize=20, leading=28,
                             textColor=ink, spaceBefore=16, spaceAfter=18, keepWithNext=True),
        "h2": ParagraphStyle("h2", fontName="BoldCN", fontSize=12.2, leading=19,
                             textColor=teal, spaceBefore=10, spaceAfter=7, keepWithNext=True),
        "cell": ParagraphStyle("cell", fontName="BodyCN", fontSize=8.7, leading=13.2,
                               textColor=ink, wordWrap="CJK"),
        "th": ParagraphStyle("th", fontName="BoldCN", fontSize=9, leading=13.5,
                             textColor=colors.white, wordWrap="CJK"),
        "list": ParagraphStyle("list", fontName="BodyCN", fontSize=10.2, leading=16.3,
                               textColor=ink, wordWrap="CJK", leftIndent=12, spaceAfter=6),
        "cover": ParagraphStyle("cover", fontName="BoldCN", fontSize=31, leading=43,
                                textColor=ink, spaceAfter=24),
        "subtitle": ParagraphStyle("subtitle", fontName="BodyCN", fontSize=15, leading=24,
                                   textColor=muted, spaceAfter=18),
        "small": ParagraphStyle("small", fontName="BodyCN", fontSize=9, leading=15,
                                textColor=muted, wordWrap="CJK", spaceAfter=8),
    }
    manifest = json.loads((CACHE / "manifest.json").read_text(encoding="utf-8"))

    def rich(s: str) -> str:
        saved = []
        def hold(value):
            saved.append(value)
            return f"ZZTOKEN{len(saved)-1}ZZ"
        def math_inline(m):
            digest = key(m.group(1))
            meta = manifest[digest]
            h = min(meta["height"], 15)
            w = meta["width"] * h / meta["height"]
            return hold(f'<img src="{html.escape(str(CACHE / (digest + ".png")), quote=True)}" width="{w:.2f}" height="{h:.2f}" valign="-3"/>')
        s = re.sub(r"\$([^$\n]+)\$", math_inline, s)
        def link(m):
            return hold(f'<link href="{html.escape(m.group(2), quote=True)}" color="#087F8C"><u>{html.escape(m.group(1))}</u></link>')
        s = re.sub(r"\[([^\]]+)\]\(([^)]+)\)", link, s)
        s = html.escape(s)
        s = re.sub(r"\*\*(.+?)\*\*", r'<b>\1</b>', s)
        s = re.sub(r"`([^`]+)`", r'<font name="Helvetica" size="9">\1</font>', s)
        for i, value in enumerate(saved):
            s = s.replace(f"ZZTOKEN{i}ZZ", value)
        return s

    class ReportDoc(BaseDocTemplate):
        def afterFlowable(self, flow):
            if isinstance(flow, Paragraph) and flow.style.name == "h1" and re.match(r"^\d+\.", flow.getPlainText()):
                title = flow.getPlainText()
                bookmark = "section-" + hashlib.sha1(title.encode()).hexdigest()[:12]
                self.canv.bookmarkPage(bookmark)
                self.canv.addOutlineEntry(title, bookmark, level=0)
                self.notify("TOCEntry", (0, title, self.page, bookmark))

    def page(canvas, doc):
        canvas.saveState()
        if doc.page > 1:
            canvas.setStrokeColor(colors.HexColor("#D7E2EC"))
            canvas.line(54, height - 40, width - 54, height - 40)
            canvas.setFont("BodyCN", 8)
            canvas.setFillColor(muted)
            canvas.drawString(54, height - 31, "数据结构与算法课程项目  /  实时推荐引擎调研")
            canvas.drawString(54, 30, "调研与实验设计  ·  2026-10-10")
            canvas.drawRightString(width - 54, 30, str(doc.page))
        else:
            canvas.setFillColor(teal)
            canvas.rect(0, height - 18, width, 18, fill=1, stroke=0)
        canvas.restoreState()

    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    doc = ReportDoc(str(OUTPUT), pagesize=A4, leftMargin=54, rightMargin=54,
                    topMargin=58, bottomMargin=52, title="亿级流量实时推荐引擎：课程项目调研报告",
                    author="DS-Proj", subject="数据结构、推荐系统与近似检索：调研和实验设计")
    doc.addPageTemplates(PageTemplate(id="report", frames=[Frame(54, 52, usable, height - 110,
                          leftPadding=0, rightPadding=0, topPadding=0, bottomPadding=0)], onPage=page))
    story = [Spacer(1, 68), Paragraph("亿级流量<br/>实时推荐引擎", styles["cover"]),
             Paragraph("课程项目调研报告", styles["subtitle"]), Spacer(1, 18),
             Paragraph("从稀疏向量与安全剪枝，到多路召回、分布式 Top-K 和 ANN 检索", styles["subtitle"]),
             Spacer(1, 42), Paragraph("数据结构与算法课程项目<br/>调研日期：2026年10月10日", styles["body"]),
             Spacer(1, 15), Paragraph("依据戴波2026年3月课程课件，结合原始论文、官方文档与公开数据发布页。", styles["small"]),
             Paragraph("本报告为调研与实验设计；性能数字区分课件目标、理论估算和建议口径，不代表已完成实测。", styles["small"]),
             PageBreak(), Paragraph("阅读导航", styles["h1"])]
    toc = TableOfContents()
    toc.levelStyles = [ParagraphStyle("toc", fontName="BodyCN", fontSize=10.5, leading=23,
                                      textColor=ink, wordWrap="CJK")]
    story.extend([toc, Spacer(1, 20), Paragraph("建议先阅读第1章把握范围，再读第2章补齐术语；第5–9章对应五个实验阶段，第10–12章用于数据准备、验收和规划。文中引用编号对应第13章。课件页码按原始PDF实际页序计数。", styles["small"])])
    # Cover contains the initial metadata. Body starts at the first numbered chapter.
    lines = source[source.index("## 1."):].splitlines()
    i = 0
    while i < len(lines):
        line = lines[i].strip()
        if not line:
            i += 1
            continue
        if line.startswith("## "):
            story.append(PageBreak() if line.startswith(("## 1.", "## 2.")) else CondPageBreak(260))
            story.append(Paragraph(rich(line[3:]), styles["h1"]))
        elif line.startswith("### "):
            story.append(Paragraph(rich(line[4:]), styles["h2"]))
        elif line == "$$":
            i += 1
            eq = []
            while i < len(lines) and lines[i].strip() != "$$":
                eq.append(lines[i].strip())
                i += 1
            digest = key("\n".join(eq))
            meta = manifest[digest]
            scale = min(1.15, (usable - 12) / meta["width"])
            formula_image = Image(str(CACHE / f"{digest}.png"), width=meta["width"] * scale,
                                  height=meta["height"] * scale, hAlign="CENTER")
            story.append(KeepTogether([Spacer(1, 4), formula_image, Spacer(1, 11)]))
        elif line.startswith("|"):
            rows = []
            while i < len(lines) and lines[i].strip().startswith("|"):
                cells = [x.strip() for x in lines[i].strip().strip("|").split("|")]
                if not all(re.fullmatch(r":?-+:?", c.replace(" ", "")) for c in cells):
                    rows.append(cells)
                i += 1
            i -= 1
            cols = len(rows[0])
            ratios = [0.23, 0.40, 0.37] if cols == 3 else [1 / cols] * cols
            table_rows = [[Paragraph(rich(c), styles["th" if r == 0 else "cell"]) for c in row]
                          for r, row in enumerate(rows)]
            table = Table(table_rows, colWidths=[usable * r for r in ratios], repeatRows=1,
                          hAlign="LEFT", spaceBefore=4, spaceAfter=12)
            table.setStyle(TableStyle([
                ("BACKGROUND", (0, 0), (-1, 0), ink), ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.HexColor("#F1F6FA"), colors.white]),
                ("LEFTPADDING", (0, 0), (-1, -1), 8), ("RIGHTPADDING", (0, 0), (-1, -1), 8),
                ("TOPPADDING", (0, 0), (-1, -1), 7), ("BOTTOMPADDING", (0, 0), (-1, -1), 7),
                ("LINEBELOW", (0, 0), (-1, 0), 0.6, teal),
                ("LINEBELOW", (0, 1), (-1, -1), 0.3, colors.HexColor("#D7E2EC")),
            ]))
            story.append(table)
        else:
            is_list = bool(re.match(r"^(\d+\. |[-*] )", line))
            paragraph = Paragraph(rich(line), styles["list" if is_list else "body"])
            next_line = next((s.strip() for s in lines[i + 1:] if s.strip()), "")
            if next_line == "$$":
                paragraph.keepWithNext = True
            story.append(paragraph)
        i += 1
    doc.multiBuild(story)
    print(f"Created {OUTPUT}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    phases = parser.add_mutually_exclusive_group()
    phases.add_argument("--math-only", action="store_true")
    phases.add_argument("--pdf-only", action="store_true")
    parser.add_argument("--font")
    parser.add_argument("--bold-font")
    args = parser.parse_args()
    source = SOURCE.read_text(encoding="utf-8")
    if not args.pdf_only:
        render_math(source)
    if not args.math_only:
        render_pdf(source, args.font, args.bold_font)


if __name__ == "__main__":
    main()
