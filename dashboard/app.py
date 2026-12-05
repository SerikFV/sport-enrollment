import csv
import json
import sys
from collections import defaultdict
from decimal import Decimal
from pathlib import Path

import streamlit as st

root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root))
sys.path.insert(0, str(root / "backend"))
from reporting.planning import PLAN  # noqa: E402
from scripts.finance import monthly_plan  # noqa: E402

NO_DATA = "Деректер жоқ"


def report(name):
    path = root / "reports/final" / f"{name}.json"
    return json.loads(path.read_text(encoding="utf-8")) if path.is_file() else None


def csv_rows(path):
    with path.open(encoding="utf-8", newline="") as source:
        return list(csv.DictReader(source))


def display(value):
    return NO_DATA if value is None else str(value)


portfolio = json.loads((root / "project-data/portfolio.json").read_text(encoding="utf-8"))
budget = json.loads((root / "project-data/budget.json").read_text(encoding="utf-8"))
data = json.loads((root / "dashboard/progress.json").read_text(encoding="utf-8"))
st.set_page_config(page_title="Спорт · Жоба барысы", layout="wide")
st.title("Спорт · Жоба барысы")
st.write("MVP негізгі main тармағында. Пән бойынша толық қабылдау үшін бастапқы материалдар мен нақты деректер қажет.")
st.subheader("Межелер")
st.table([{"Меже": name, "Күйі": status} for name, status in data["milestones"]])

st.subheader("GitHub Issues және коммиттер")
facts = report("status") or json.loads((root / "reports/labs/evidence/current-status.json").read_text(encoding="utf-8"))
if facts:
    st.write(f'{facts["start_utc"]} → {facts["end_utc_exclusive"]}')
    st.write({"Ашылған": len(facts["opened"]), "Жабылған": len(facts["closed"]), "Коммиттер": len(facts["commits"])})
    st.dataframe([{"Commit SHA": item} for item in facts["commits"]], hide_index=True)
else:
    st.info("GitHub Issues API есебі жүктелмеген.")
    history = report("commit-evidence")
    if history:
        st.caption(history["source"])
        st.dataframe(history["commits"], hide_index=True)

st.subheader("Спринт метрикалары")
sprints = report("sprints")
if sprints:
    for row in sprints["sprints"]:
        st.write(f'{row["start_utc"]} → {row["end_utc_exclusive"]}')
        st.write({"Throughput": row["throughput"], "WIP": row["wip_at_end"],
                  "Cycle time (сағат, медиана)": display(row["cycle_time_hours_median"]),
                  "Cycle time дерек саны": row["cycle_time_sample_size"]})
        st.bar_chart(row["cfd"], x="day", y=["Backlog", "Ready", "In Progress", "Review", "Done"], stack=True)
else:
    st.info("Throughput, WIP, cycle time және CFD үшін Projects оқиғалары жүктелмеген.")

st.subheader("Мерзім симуляциясы")
simulation = json.loads((root / "project-data/forecast.json").read_text(encoding="utf-8"))
st.write(f'Синтетикалық сценарий · P50 {simulation["p50_weeks"]} апта · P85 {simulation["p85_weeks"]} апта')
st.bar_chart([{"Апта": int(week), "Саны": count} for week, count in simulation["histogram"].items()], x="Апта", y="Саны")

st.subheader("DORA")
dora = report("dora") or portfolio["metrics"]["dora"]
st.caption(f'Тексерген кездегі GitHub production жазбалары: {portfolio["metrics"]["dora"]["visible_production_records"]}.')
st.table([{"Көрсеткіш": name, "Мәні": display(dora.get(key))} for name, key in [
    ("Deploy / апта", "deployments_per_week"), ("Lead time, сағат", "lead_time_hours_median"),
    ("Ақаулы deploy, %", "change_failure_rate_pct"), ("Қалпына келтіру, сағат", "time_to_restore_hours_median"),
]])

st.subheader("Бюджет, теңге")
actual_path = root / "reports/final/actual-costs.csv"
actual = defaultdict(Decimal)
if actual_path.is_file():
    for row in csv_rows(actual_path):
        actual[int(row["month"])] += Decimal(row["amount_kzt"])
st.table([{"Ай": row["month"], "Жоспар": row["planned_kzt"],
           "Тіркелген нақты": display(actual.get(row["month"]))} for row in monthly_plan()])
st.write(f'Үш жылдық болжамды TCO — {budget["options"]["build"]["tco"]:,} ₸.')

st.subheader("WBS және Capacity")
capacity = portfolio["capacity"]
st.metric("Кеңейтілген жұмыс, сағ", PLAN["capacity"]["planned"])
st.write(f'{len(PLAN["directions"])} бағыт · {len(PLAN["packages"])} пакет · {len(PLAN["releases"])} релиз')
st.table([{"Бағыт": row["name"], "Сағат": row["hours"]} for row in PLAN["directions"]])
st.write(f'Тиімді Capacity: {capacity["historical_total"]} сағ. Бастапқы жұмыс: {capacity["historical_work"]} сағ; резерв: {capacity["historical_reserve"]} сағ.')
st.write(f'Кейінге кезеңдеуге ұсынылған көлем: {sum(item["hours"] for item in capacity["defer"])} сағ. Бекіту күтілуде.')

st.subheader("WSJF")
scores = []
for item in csv_rows(root / "dashboard/wsjf.csv"):
    delay = sum(int(item[key]) for key in ("value", "urgency", "risk_reduction"))
    size = int(item["size"])
    scores.append({"Бастама": item["initiative"], "Cost of Delay": delay, "Job Size": size,
                   "WSJF": round(delay / size, 2)})
st.table(sorted(scores, key=lambda row: row["WSJF"], reverse=True))

st.subheader("Тәуекелдер")
st.write(facts["risk_counts"])
st.dataframe(facts["risks"], hide_index=True)
st.table([{"ID": key, "Қауіп": risk, "Жауап": action} for key, risk, action in data["risks"]])
st.subheader("Тәуелділіктер")
for item in data["dependencies"]:
    st.write(f"• {item}")
