"""Export the English Markdown UI specification as a draft PDF.

Run from repository root with reportlab installed. Markdown remains authoritative.
Windows Arial is used for Unicode names; provide another installed TTF if porting.
"""
from pathlib import Path
import re
from xml.sax.saxutils import escape

from reportlab.lib import colors
from reportlab.lib.enums import TA_LEFT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, PageBreak

ROOT = Path(__file__).resolve().parents[2]
SOURCE = ROOT / "docs/frontend/UI_SPEC_LITE.md"
OUTPUT = ROOT / "output/pdf/UI_SPEC_LITE.pdf"


def main():
    pdfmetrics.registerFont(TTFont("UIArial", "C:/Windows/Fonts/arial.ttf"))
    pdfmetrics.registerFont(TTFont("UIArialBold", "C:/Windows/Fonts/arialbd.ttf"))
    body = ParagraphStyle("Body", fontName="UIArial", fontSize=9, leading=13, spaceAfter=7, alignment=TA_LEFT, textColor=colors.HexColor("#20343f"))
    title = ParagraphStyle("Title", parent=body, fontName="UIArialBold", fontSize=21, leading=27, spaceAfter=16, textColor=colors.HexColor("#0f766e"))
    heading = ParagraphStyle("Heading", parent=body, fontName="UIArialBold", fontSize=11, leading=15, spaceBefore=7, spaceAfter=5, keepWithNext=True)
    story = []

    def clean(text):
        text = re.sub(r"\[([^]]+)\]\(([^)]+)\)", r"\1", text)
        text = text.replace("`", "").replace("**", "")
        for dash in ("\u2011", "\u2013", "\u2014"):
            text = text.replace(dash, "-")
        return escape(text)

    story.append(Paragraph("HireTrack - UI Spec Lite", title))
    story.append(Paragraph("DRAFT EXPORT - 1 November 2026. Design proposal and frontend preparation; independent review and live API acceptance remain pending. Source: docs/frontend/UI_SPEC_LITE.md. This PDF is not a course submission receipt.", body))
    source = SOURCE.read_text(encoding="utf-8-sig")
    chunks = re.split(r"(?m)^# Screen: ", source)
    for index, chunk in enumerate(chunks):
        if index:
            story.append(PageBreak())
            name, _, chunk = chunk.partition("\n")
            story.append(Paragraph(clean(name), title))
        pending = []

        def flush():
            if pending:
                story.append(Paragraph(clean(" ".join(pending)), body))
                pending.clear()

        for line in chunk.splitlines():
            line = line.strip()
            if not line or line == "---":
                flush()
            elif line.startswith("## ") or line.startswith("# "):
                flush()
                story.append(Paragraph(clean(line.lstrip("# ")), heading))
            elif line.startswith("- "):
                flush()
                story.append(Paragraph("- " + clean(line[2:]), body))
            else:
                pending.append(line)
        flush()
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)

    def footer(canvas, doc):
        canvas.setFont("UIArial", 8)
        canvas.setFillColor(colors.HexColor("#647780"))
        canvas.drawString(42, 26, "HireTrack | English UI design specification | Draft 2026-11-01")
        canvas.drawRightString(A4[0] - 42, 26, str(doc.page))

    doc = SimpleDocTemplate(str(OUTPUT), pagesize=A4, rightMargin=42, leftMargin=42, topMargin=40, bottomMargin=45, title="HireTrack UI Spec Lite - Draft", author="HireTrack - Barkin Yilmaz")
    doc.build(story, onFirstPage=footer, onLaterPages=footer)
    print(OUTPUT)


if __name__ == "__main__":
    main()
