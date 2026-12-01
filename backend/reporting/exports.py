"""Build UTF-8 JSON, paginated A4 PDF and typed Excel reports from one snapshot."""
import json
from html import escape
from io import BytesIO
from pathlib import Path

import xlsxwriter
from reportlab.graphics.shapes import Circle, Drawing, Line, Rect, String
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

FONT = "SportDejaVu"
pdfmetrics.registerFont(TTFont(FONT, str(Path(__file__).parent / "assets" / "DejaVuSans.ttf")))
GREEN = colors.HexColor("#20583e")
LIGHT = colors.HexColor("#dcefe0")
INK = colors.HexColor("#17352a")
KPI = {"closed": "Аяқталған тапсырмалар", "open": "Ашық тапсырмалар",
       "commits": "Кезеңдегі коммиттер", "risks": "Ашық тәуекелдер"}


def issue_bars(report):
    return [("Ағымдағы ашық", report["kpi"]["open"]), ("Ағымдағы жабық", report["kpi"]["closed"]),
            ("Кезеңде ашылған", report["issue_activity"]["opened"]),
            ("Кезеңде жабылған", report["issue_activity"]["closed"])]


def json_bytes(report):
    return json.dumps(report, ensure_ascii=False, indent=2).encode()


def excel(report):
    data = BytesIO()
    with xlsxwriter.Workbook(data, {"in_memory": True, "strings_to_formulas": False, "strings_to_urls": False}) as book:
        header = book.add_format({"bold": True, "bg_color": "#20583E", "font_color": "#FFFFFF"})
        for name, labels, rows in [
            ("KPI", ["Көрсеткіш", "Мән"], [*[(label, report["kpi"][key]) for key, label in KPI.items()],
                                           *issue_bars(report)[2:], ("Кезең басы", report["start"]),
                                           ("Кезең соңы", report["end"]), ("Жасалған уақыт", report["generated_at"])]),
            ("Issues", ["№", "Атауы", "Күйі", "Белгілер", "Құрылған", "Жабылған", "Өзгерген", "GitHub"],
             [(r["number"], r["title"], r["state"], ", ".join(r["labels"]), r["created_at"], r["closed_at"],
               r["updated_at"], r["url"]) for r in report["issues"]]),
            ("Commits", ["SHA", "Уақыт", "GitHub"], [(r["sha"], r["at"], r["url"]) for r in report["commit_details"]]),
            ("Risks", ["№", "Атауы", "Белгілер", "Күйі", "Өзгерген", "GitHub"],
             [(r["number"], r["title"], ", ".join(r["labels"]), r["state"], r["updated_at"], r["url"])
              for r in report["risks"]]),
        ]:
            sheet = book.add_worksheet(name)
            sheet.write_row(0, 0, labels, header)
            sheet.freeze_panes(1, 0)
            sheet.set_column(0, len(labels) - 1, 27)
            for index, row in enumerate(rows, 1):
                for column, value in enumerate(row):
                    if isinstance(value, str):
                        sheet.write_string(index, column, value)
                    else:
                        sheet.write(index, column, value)
    return data.getvalue()


def bars(report):
    drawing = Drawing(480, 105)
    entries = issue_bars(report)
    ceiling = max(1, *(value for _, value in entries))
    for index, (label, count) in enumerate(entries):
        y = 82 - index * 23
        drawing.add(String(0, y + 3, label, fontName=FONT, fontSize=9))
        drawing.add(Rect(140, y, 292, 14, fillColor=LIGHT, strokeColor=None))
        drawing.add(Rect(140, y, 292 * count / ceiling, 14, fillColor=GREEN, strokeColor=None))
        drawing.add(String(442, y + 3, str(count), fontName=FONT, fontSize=9))
    return drawing


def line_chart(series):
    drawing = Drawing(480, 115)
    ceiling = max(1, *(row["count"] for row in series))
    drawing.add(Line(26, 20, 470, 20, strokeColor=GREEN))
    points = [(26 + i * 440 / max(len(series) - 1, 1), 20 + row["count"] * 78 / ceiling)
              for i, row in enumerate(series)]
    for (x1, y1), (x2, y2) in zip(points, points[1:]):
        drawing.add(Line(x1, y1, x2, y2, strokeColor=GREEN, strokeWidth=1.7))
    if len(points) == 1:
        drawing.add(Circle(*points[0], 2.5, fillColor=GREEN, strokeColor=None))
    for y, value in [(20, 0), (98, ceiling)]:
        drawing.add(String(0, y, str(value), fontName=FONT, fontSize=8))
    drawing.add(String(26, 4, series[0]["date"], fontName=FONT, fontSize=8))
    if len(series) > 1:
        drawing.add(String(410, 4, series[-1]["date"], fontName=FONT, fontSize=8))
    return drawing


def pdf(report):
    buffer = BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=A4, rightMargin=46, leftMargin=46,
                            topMargin=38, bottomMargin=38, title="Спорт · Жобалық есеп")
    body = ParagraphStyle("body", fontName=FONT, fontSize=9, leading=14, textColor=INK)
    heading = ParagraphStyle("heading", parent=body, fontSize=12, leading=16, spaceBefore=12, spaceAfter=5,
                             keepWithNext=True)
    title = ParagraphStyle("title", parent=heading, fontSize=21, leading=26)

    def paragraph(value, style=body):
        return Paragraph(escape(str(value)), style)

    def table(rows, widths):
        result = Table([[paragraph(cell) for cell in row] for row in rows], colWidths=widths,
                       repeatRows=1, splitInRow=True)
        result.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, 0), LIGHT),
                                   ("VALIGN", (0, 0), (-1, -1), "TOP"),
                                   ("LINEBELOW", (0, 0), (-1, -1), .35, LIGHT)]))
        return result

    story = [paragraph("Спорт · Жобалық есеп", title),
             paragraph(f'{report["repository"]} · {report["branch"]}'),
             paragraph(f'Кезең: {report["start"]} — {report["end"]} ({report["timezone"]})'),
             paragraph(f'Жасалған уақыт: {report["generated_at"]}'), Spacer(1, 8),
             table([["Көрсеткіш", "Мән"], *[(label, report["kpi"][key]) for key, label in KPI.items()]], [360, 130]),
             paragraph("Тапсырмалар · ағымдағы күй және кезең", heading), bars(report),
             paragraph("Коммиттер · күн бойынша", heading), line_chart(report["commit_daily"]),
             paragraph("Коммиттер · апта бойынша", heading), line_chart(report["commit_weekly"]),
             paragraph("Ашық тәуекелдер", heading)]
    if report["risks"]:
        story.append(table([["№", "Атауы", "Белгі / күй", "Өзгерген", "Сілтеме"], *[
            [r["number"], r["title"], ", ".join(r["labels"]) + " / Ашық", r["updated_at"], r["url"]]
            for r in report["risks"]]], [30, 155, 65, 75, 165]))
    else:
        story.append(paragraph("Ашық Risk/Blocked мәселелері жоқ."))
    summary = report.get("summary")
    if summary:
        story.append(paragraph("Қорытынды · " + ("Ollama, тексерілді" if summary["source"] == "ollama" else "Python"), heading))
        story.extend(paragraph(line) for line in summary["lines"])
    story.append(paragraph("Дереккөздер", heading))
    story.extend(paragraph(url) for url in report["sources"].values())
    doc.build(story)
    return buffer.getvalue()
