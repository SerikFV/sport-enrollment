import json
import sys
from pathlib import Path

import streamlit as st

root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root))
from scripts.finance import forecast  # noqa: E402

data = json.loads((root / "dashboard/progress.json").read_text(encoding="utf-8"))
st.set_page_config(page_title="Спорт · Жоба барысы", layout="wide")
st.title("Спорт · Жоба барысы")
st.write("MVP жұмыс тармағында. Пән бойынша толық қабылдау үшін бастапқы материалдар мен нақты деректер қажет.")
st.subheader("Межелер")
st.table([{"Меже": name, "Күйі": status} for name, status in data["milestones"]])
status = root / "reports/final/status.json"
st.subheader("GitHub Issues және спринт")
if status.is_file():
    facts = json.loads(status.read_text(encoding="utf-8"))
    st.write(f'{facts["start_utc"]} → {facts["end_utc_exclusive"]}')
    st.write({"Ашылған": len(facts["opened"]), "Жабылған": len(facts["closed"]), "Коммиттер": len(facts["commits"])})
else:
    st.info("GitHub API есебі жүктелмеген.")
st.write("Throughput, cycle time, WIP, CFD: Projects оқиғалары жоқ.")
st.subheader("Мерзім симуляциясы")
simulation = json.loads((root / "reports/final/schedule-simulation.json").read_text(encoding="utf-8"))
st.write(f'Синтетикалық сценарий · P50 {simulation["p50_weeks"]} апта · P85 {simulation["p85_weeks"]} апта')
st.bar_chart([{"Апта": int(week), "Саны": count} for week, count in simulation["histogram"].items()], x="Апта", y="Саны")
st.subheader("DORA")
st.table([{"Көрсеткіш": item, "Мәні": "Деректер жоқ"} for item in
          ["Deploy жиілігі", "Коммиттен deploy-ға дейін", "Ақаулы deploy үлесі", "Қалпына келтіру уақыты"]])
st.subheader("Бюджет, теңге")
st.table([{"Жыл": row["year"], "Жоспар": row["annual_cost"], "Нақты": "Деректер жоқ"} for row in forecast()])
st.subheader("Тәуекелдер")
st.table([{"ID": key, "Қауіп": risk, "Жауап": action} for key, risk, action in data["risks"]])
st.subheader("Тәуелділіктер")
for item in data["dependencies"]:
    st.write(f"• {item}")
