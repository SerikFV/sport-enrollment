"""Render the forecast histogram stored by schedule_forecast.py."""
import argparse
import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--input", type=Path, default=Path("reports/final/schedule-simulation.json"))
parser.add_argument("--output", type=Path, default=Path("reports/final/schedule-simulation.png"))
args = parser.parse_args()
data = json.loads(args.input.read_text(encoding="utf-8"))
fig, axis = plt.subplots(figsize=(8, 4.5), layout="constrained")
axis.bar([int(week) for week in data["histogram"]], list(data["histogram"].values()), color="#20583e")
axis.axvline(data["p50_weeks"], linestyle="--", color="#bf7724", label=f'P50 = {data["p50_weeks"]}')
axis.axvline(data["p85_weeks"], linestyle=":", color="#3b489e", label=f'P85 = {data["p85_weeks"]}')
axis.set(xlabel="Аяқтауға дейінгі апта", ylabel="Симуляция саны",
         title="Синтетикалық throughput" if data["basis"] == "synthetic" else "CSV throughput")
axis.legend()
fig.savefig(args.output, dpi=150)
