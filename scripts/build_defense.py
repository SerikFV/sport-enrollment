"""Build the Kazakh defense deck and Word speaking notes."""
import json
from pathlib import Path

from docx import Document
from docx.shared import Pt, RGBColor as WordColor
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.util import Inches, Pt as SlidePt

ROOT = Path(__file__).resolve().parents[1]
TARGET = ROOT / "reports/final"
DATA = json.loads((ROOT / "project-data/portfolio.json").read_text(encoding="utf-8"))
CAPACITY = DATA["capacity"]
BUDGET = json.loads((ROOT / "project-data/budget.json").read_text(encoding="utf-8"))["options"]["build"]
COUNTS = DATA["metrics"]["test_run"]
PAGES = [
    ("Спорт", ["Студенттерді спорт секцияларына онлайн тіркеу", "Файзуллаев Серик · 15 минуттық қорғау"], "README.md"),
    ("Мәселе және KPI", ["Өтініш, орын саны және қатысу есебі бір жүйеде", "Мақсат: өтініш өңдеу аптасына 6 сағаттан 1 сағатқа", "Кафедрадағы бастапқы және нақты өлшемдер күтілуде"], "docs/portfolio/INITIATION.md"),
    ("Бизнес-кейс", [f'3 жылдық TCO: {BUDGET["tco"]:,} ₸', f'Болжамды ROI: {BUDGET["roi_pct"]:g}%' , "Нақты шығын мен жұмыс уақыты тіркелмеген"], "reports/final/finance-scenarios.json"),
    ("Архитектура және рөлдер", ["React → FastAPI → PostgreSQL", "Студент, әкімші және жаттықтырушы", "Қатар қабылданатын өтініштер топ жолын құлыптайды"], "docs/architecture/README.md"),
    ("MVP көрсетілімі", ["Студент: үстел теннисіне өтініш", "Әкімші: себеп жазып, өтінішті қабылдау", "Студент: хабарлама мен өз кестесі"], "docs/portfolio/DEFENSE.md"),
    ("Сапа дәлелі", [f'Pytest: PostgreSQL {COUNTS["backend_postgresql"]}, SQLite {COUNTS["backend_sqlite"]} · Playwright: {COUNTS["playwright"]}' , "Соңғы орынға екі сұрау: 200 және 409", "Жергілікті каталог: 100 сұрау, 8 worker, p95 74.3 мс"], "docs/portfolio/VERIFICATION.md; reports/final/catalog-load-task2.json"),
    ("Жоспар, спринт және DORA", [f'8 WBS бағыты, {len(DATA["wbs"])} пакет · R1 1–5, R2 6–10, R3 11–15 апта', "Projects журналынсыз WIP, throughput және cycle time расталмады", "Өндірістік релиз дерегі жоқ, DORA есептелмеді"], "docs/planning/IMPLEMENTATION_STATUS.md; docs/portfolio/OPERATIONS.md"),
    ("Тәуекел және бюджет", ["Бюджет жоспары: бірінші жыл 240 000 ₸", "Бюджет фактісі мен сыртқы UAT күтілуде", "Жеке дерек: backend рөл тексеруі және демо деректері"], "docs/finance/PLAN.md; docs/security/THREATS.md"),
    ("AI шешімі · NO-GO", ["Тарихи TF-IDF: 80% accuracy, 90% қабылдау шегі", "Кандидат деректерде keyword baseline: 27/30", "Адам бекіткен эталон және жаңа LLM нәтижесі күтілуде"], "docs/adr/ADR-002-ai-classification.md"),
    ("Қабылдау сценарийлері", ["10 қолмен тексеру сценарийі", "Сыртқы UAT күтілуде", "360 px экран және бірінші Tab фокусы тексерілді"], "docs/portfolio/FINAL_ACCEPTANCE.md"),
    ("Қауіпсіздік және аккаунттар", ["Жаңа құпиясөздер кемінде 12 таңба", "Ескі аккаунттар бұрынғы құпиясөзбен кіре алады", "Argon2, 8 сағаттық токен, кіру лимиті"], "docs/security/THREATS.md"),
    ("Мерзім болжамы", ["6-ЗЖ үзіндісі · 10 000 оқу симуляциясы", "P50/P70/P85/P95 — 10/11/12/13 апта", f'Жаңа жұмыс {CAPACITY["expanded_hours"]} сағ / Capacity {CAPACITY["historical_total"]} сағ · тапшылық {CAPACITY["expanded_hours"]-CAPACITY["historical_total"]} сағ'], "docs/labs/lab-06/README.md; docs/planning/IMPLEMENTATION_STATUS.md"),
    ("Жоспар және факт", ["Бірінші жыл жоспары — 240 000 ₸", "Факт: шығын, уақыт және өндірістік deploy деректері жоқ", "WSJF қарастырған 10 бастама дашбордта"], "docs/portfolio/METRICS.md; dashboard/wsjf.csv"),
    ("Демо резерві", ["Playwright HTML есебі", "Windows SQLite базасының демо көшірмесі", "Тексерілген нұсқа, PowerPoint және Word"], "docs/portfolio/DEFENSE.md"),
    ("Қорытынды және сабақтар", ["Қатар сұрауларды нақты PostgreSQL-де тексеру", "Әр спринтте оқиға деректері мен шығынды сақтау", "Келесі меже: кафедра демосы, UAT және KPI өлшеу"], "docs/portfolio/DEFENSE.md"),
]

deck = Presentation()
deck.slide_width, deck.slide_height = Inches(13.333), Inches(7.5)


def textbox(slide, value, x, y, w, h, size, color, bold=False):
    shape = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    shape.text_frame.word_wrap = True
    paragraph = shape.text_frame.paragraphs[0]
    run = paragraph.add_run()
    run.text = value
    run.font.name = "Aptos"
    run.font.size = SlidePt(size)
    run.font.bold = bold
    run.font.color.rgb = RGBColor.from_string(color)


for index, (title, lines, source) in enumerate(PAGES, 1):
    slide = deck.slides.add_slide(deck.slide_layouts[6])
    slide.background.fill.solid()
    slide.background.fill.fore_color.rgb = RGBColor.from_string("14392A")
    textbox(slide, title, .75, .8, 11.8, 1.2, 38, "D4F98A", True)
    for line_num, line in enumerate(lines):
        textbox(slide, line, .8, 2.15 + line_num * 1.03, 11.7, .95, 23, "FFFFFF")
    textbox(slide, f"{index:02d}  ·  {source}", .8, 6.75, 11.8, .45, 11, "CBE1D1")
deck.save(TARGET / "sport-defense-task2.pptx")

notes = Document()
for style in ["Normal", "Title", "Heading 1", "Heading 2"]:
    font = notes.styles[style].font
    font.name = "Times New Roman"
    font.size = Pt(14)
    font.color.rgb = WordColor(0, 0, 0)

for line in (ROOT / "docs/portfolio/DEFENSE.md").read_text(encoding="utf-8").splitlines():
    if not line.strip() or line.startswith("|---"):
        continue
    if line.startswith("# "):
        notes.add_heading(line[2:], 0)
    elif line.startswith("## "):
        notes.add_heading(line[3:], 1)
    elif line.startswith("|"):
        cells = [cell.strip() for cell in line.strip("|").split("|")]
        if cells[0] != "Минут":
            notes.add_heading(" · ".join(cells[:2]), 1)
            notes.add_paragraph(cells[2])
    else:
        notes.add_paragraph(line.replace("**", ""))
notes.save(TARGET / "sport-defense-notes-task2.docx")
