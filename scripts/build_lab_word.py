"""Build 15 separate Word handouts from the matching Markdown reports."""
import re
from io import BytesIO
from pathlib import Path
from zipfile import ZipFile

from docx import Document
from docx.enum.section import WD_ORIENT
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Inches, Pt, RGBColor

ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "reports/labs"


def plain(text):
    return re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", text).replace("**", "").replace(chr(96), "")


def shade(cell, color):
    attr = OxmlElement("w:shd")
    attr.set(qn("w:fill"), color)
    cell._tc.get_or_add_tcPr().append(attr)


def add_table(doc, lines):
    rows = [[plain(x.strip()) for x in line.strip("|").split("|")]
            for line in lines if not re.fullmatch(r"\|[\s|:-]+", line)]
    table = doc.add_table(rows=0, cols=len(rows[0]))
    table.style = "Table Grid"
    for index, cells in enumerate(rows):
        if len(cells) != len(rows[0]):
            raise ValueError(f"Invalid Word table row: {cells}")
        row = table.add_row()
        props = row._tr.get_or_add_trPr()
        props.append(OxmlElement("w:cantSplit"))
        if index == 0:
            props.append(OxmlElement("w:tblHeader"))
        for cell, text in zip(row.cells, cells, strict=True):
            run = cell.paragraphs[0].add_run(text)
            run.bold = index == 0
            shade(cell, "D6EAF8" if index == 0 else ("F4F9FC" if index % 2 else "FFFFFF"))


def add_picture(doc, data, source):
    from PIL import Image

    with Image.open(BytesIO(data)) as image:
        width, height = image.size
    doc.add_picture(BytesIO(data), width=Inches(min(9.8, 5.9 * width / height)))
    doc.add_paragraph(plain(source))


def build(index):
    source = ROOT / f"docs/labs/lab-{index:02}/FULL_REPORT.md"
    doc = Document()
    sec = doc.sections[0]
    sec.orientation = WD_ORIENT.LANDSCAPE
    sec.page_width, sec.page_height = Inches(11.69), Inches(8.27)
    sec.left_margin = sec.right_margin = Inches(.65)
    sec.top_margin = sec.bottom_margin = Inches(.55)
    for style in ("Normal", "Title", "Heading 1", "Heading 2", "List Bullet"):
        font = doc.styles[style].font
        font.name, font.size, font.color.rgb = "Times New Roman", Pt(14), RGBColor(0, 0, 0)
        fonts = doc.styles[style]._element.get_or_add_rPr().rFonts
        fonts.set(qn("w:eastAsia"), "Times New Roman")
    doc.core_properties.title = f"Спорт · {index:02}-ЗЖ"
    doc.core_properties.author = "Файзуллаев Серик"

    old_diagrams = []
    if index == 5:
        with ZipFile(ROOT / "reports/final/sport-lab05-report.docx") as archive:
            old_diagrams = [archive.read(n) for n in archive.namelist() if n.startswith("word/media/")]
    lines = source.read_text(encoding="utf-8").splitlines()
    i = 0
    while i < len(lines):
        line = lines[i]
        if line.startswith("|"):
            end = i
            while end < len(lines) and lines[end].startswith("|"):
                end += 1
            add_table(doc, lines[i:end])
            i = end
            continue
        if line.startswith(chr(96) * 3):
            end = lines.index(chr(96) * 3, i + 1)
            if line.endswith("mermaid") and old_diagrams:
                add_picture(doc, old_diagrams.pop(0), "Дерек: 5-ЗЖ Word диаграммасы")
            else:
                doc.add_paragraph("\n".join(lines[i+1:end]))
            i = end + 1
            continue
        image = re.fullmatch(r"!\[([^\]]+)\]\(([^)]+)\)", line)
        if image:
            add_picture(doc, (source.parent / image[2]).read_bytes(), image[1])
        elif line.startswith("# "):
            doc.add_heading(plain(line[2:]), 0)
        elif line.startswith("## "):
            doc.add_heading(plain(line[3:]), 1)
        elif line.startswith("### "):
            doc.add_heading(plain(line[4:]), 2)
        elif line.startswith("- "):
            doc.add_paragraph(plain(line[2:]), style="List Bullet")
        elif line:
            doc.add_paragraph(plain(line))
        i += 1
    doc.save(OUTPUT / f"Файзуллаев_С_ЗЖ_{index:02}.docx")


if __name__ == "__main__":
    OUTPUT.mkdir(parents=True, exist_ok=True)
    for lab in range(1, 16):
        build(lab)
