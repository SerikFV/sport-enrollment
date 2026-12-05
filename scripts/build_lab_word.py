"""Build 15 separate Word handouts from the matching Markdown reports."""
import re
from io import BytesIO
from pathlib import Path
from urllib.parse import quote, urlsplit
from zipfile import ZipFile

from docx import Document
from docx.enum.section import WD_ORIENT
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.opc.constants import RELATIONSHIP_TYPE as RT
from docx.shared import Inches, Pt, RGBColor

ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "reports/labs"
REPOSITORY = "https://github.com/SerikFV/sport-enrollment"
INLINE = re.compile(r"(!?)\[([^\]]+)\]\(([^)]+)\)")


def plain(text):
    return re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", text).replace("**", "").replace(chr(96), "")


def shade(cell, color):
    attr = OxmlElement("w:shd")
    attr.set(qn("w:fill"), color)
    cell._tc.get_or_add_tcPr().append(attr)


def add_text(paragraph, text, source):
    end = 0
    for match in INLINE.finditer(text):
        paragraph.add_run(plain(text[end:match.start()]))
        kind, label, target = match.groups()
        if kind:
            paragraph.add_run(plain(label))
        else:
            if not urlsplit(target).scheme:
                path, separator, fragment = target.partition("#")
                file_path = (source.parent / path).resolve() if path else source
                relative = file_path.relative_to(ROOT).as_posix()
                view = "tree" if file_path.is_dir() else "blob"
                target = f"{REPOSITORY}/{view}/main/{quote(relative)}{separator}{fragment}"
            link = OxmlElement("w:hyperlink")
            link.set(qn("r:id"), paragraph.part.relate_to(target, RT.HYPERLINK, is_external=True))
            run = paragraph.add_run(plain(label))
            run.underline = True
            link.append(run._r)
            paragraph._p.append(link)
        end = match.end()
    paragraph.add_run(plain(text[end:]))


def add_table(doc, lines, source):
    rows = [[x.strip() for x in line.strip("|").split("|")]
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
            paragraph = cell.paragraphs[0]
            paragraph.paragraph_format.space_after = Pt(2)
            paragraph.paragraph_format.line_spacing = 1
            add_text(paragraph, text, source)
            if index == 0:
                for run in paragraph.runs:
                    run.bold = True
            shade(cell, "D6EAF8" if index == 0 else ("F4F9FC" if index % 2 else "FFFFFF"))


def add_picture(doc, data, source):
    from PIL import Image

    with Image.open(BytesIO(data)) as image:
        width, height = image.size
    doc.add_picture(BytesIO(data), width=Inches(min(9.8, 5 * width / height)))
    doc.add_paragraph(plain(source))


def build(index):
    source = ROOT / f"docs/labs/lab-{index:02}/FULL_REPORT.md"
    doc = Document()
    sec = doc.sections[0]
    sec.orientation = WD_ORIENT.LANDSCAPE
    sec.page_width, sec.page_height = Inches(11.69), Inches(8.27)
    sec.left_margin = sec.right_margin = Inches(.65)
    sec.top_margin = sec.bottom_margin = Inches(.55)
    doc.styles["Normal"].paragraph_format.space_after = Pt(5)
    for style in ("Normal", "Title", "Heading 1", "Heading 2", "List Bullet"):
        font = doc.styles[style].font
        font.name, font.size, font.color.rgb = "Times New Roman", Pt(14), RGBColor(0, 0, 0)
        fonts = doc.styles[style]._element.get_or_add_rPr().rFonts
        for attribute in ("asciiTheme", "hAnsiTheme", "eastAsiaTheme", "cstheme"):
            fonts.attrib.pop(qn(f"w:{attribute}"), None)
        for attribute in ("eastAsia", "cs"):
            fonts.set(qn(f"w:{attribute}"), "Times New Roman")
    doc.core_properties.title = f"Спорт · {index:02}-ЗЖ"
    doc.core_properties.author = "Файзуллаев Серик"

    old_diagrams = []
    if index == 5:
        with ZipFile(ROOT / "reports/final/sport-lab05-report.docx") as archive:
            old_diagrams = [archive.read(n) for n in archive.namelist() if n.startswith("word/media/")]
    lines = source.read_text(encoding="utf-8").splitlines()
    i = 0
    page_break = False
    while i < len(lines):
        line = lines[i]
        if line.startswith("|"):
            end = i
            while end < len(lines) and lines[end].startswith("|"):
                end += 1
            add_table(doc, lines[i:end], source)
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
        if line == "<!-- pagebreak -->":
            page_break = True
        elif image:
            add_picture(doc, (source.parent / image[2]).read_bytes(), image[1])
        elif line.startswith("# "):
            doc.add_heading(plain(line[2:]), 0)
        elif line.startswith("## "):
            heading = doc.add_heading(plain(line[3:]), 1)
            if page_break:
                heading.paragraph_format.page_break_before = True
                page_break = False
        elif line.startswith("### "):
            doc.add_heading(plain(line[4:]), 2)
        elif line.startswith("- "):
            add_text(doc.add_paragraph(style="List Bullet"), line[2:], source)
        elif line:
            add_text(doc.add_paragraph(), line, source)
        i += 1
    doc.save(OUTPUT / f"Файзуллаев_С_ЗЖ_{index:02}.docx")


if __name__ == "__main__":
    OUTPUT.mkdir(parents=True, exist_ok=True)
    for lab in range(1, 16):
        build(lab)
