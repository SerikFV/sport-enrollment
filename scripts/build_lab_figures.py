"""Render report figures, a runnable notebook and one sponsor slide from portfolio sources."""
import csv
import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from pptx import Presentation

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "reports/labs"
FIG = OUT / "figures"
FIG.mkdir(parents=True, exist_ok=True)


def read(name):
    return json.loads((ROOT / "project-data" / f"{name}.json").read_text(encoding="utf-8"))


def save(fig, name):
    fig.savefig(FIG / f"{name}.png", dpi=160, bbox_inches="tight", facecolor="white")
    plt.close(fig)


def flow(name, labels, title):
    fig, ax = plt.subplots(figsize=(10, 2.35))
    ax.axis("off")
    ax.set_title(title, loc="left", color="#163d33", fontsize=15)
    for i, label in enumerate(labels):
        x = (i + .5) / len(labels)
        ax.text(x, .47, label, transform=ax.transAxes, ha="center", va="center", fontsize=10,
                bbox={"boxstyle": "round,pad=.55", "facecolor": "#e7f3fa", "edgecolor": "#5191a8"})
        if i:
            ax.annotate("", xy=(i/len(labels)+.025, .47), xytext=(i/len(labels)-.025, .47),
                        xycoords=ax.transAxes, arrowprops={"arrowstyle": "->", "color": "#20583e"})
    save(fig, name)


def main():
    forecast = read("forecast")
    hist = forecast["histogram"]
    fig, ax = plt.subplots(figsize=(7.4, 4))
    ax.bar(list(map(int, hist)), list(hist.values()), color="#20583e")
    ax.set(xlabel="Апта", ylabel="Сынақ саны", title="Оқу Monte Carlo · histogram")
    save(fig, "forecast-histogram")
    fig, ax = plt.subplots(figsize=(7.4, 4))
    ax.step([item["week"] for item in forecast["cdf"]], [item["probability"] for item in forecast["cdf"]],
            where="post", color="#20583e", linewidth=2)
    ax.set(xlabel="Апта", ylabel="Жинақталған ықтималдық", ylim=(0, 1.02), title="Оқу Monte Carlo · CDF")
    save(fig, "forecast-cdf")

    fig, axes = plt.subplots(1, 2, figsize=(10, 4), sharey=True)
    for i, (ax, sprint) in enumerate(zip(axes, read("sprint-learning")["sprints"], strict=True), 1):
        rows = sprint["cfd"]
        stages = ("Done", "Review", "In Progress", "Ready", "Backlog")
        ax.stackplot(range(1, len(rows)+1), *[[row[key] for row in rows] for key in stages],
                     labels=stages, step="post", colors=["#20583e","#67a179","#93c3a0","#a6cce2","#dfebf3"])
        ax.set(xlabel="Күн", title=f"S{i} · синтетикалық")
    axes[0].set_ylabel("Issue саны")
    axes[1].legend(loc="upper left", fontsize=7)
    save(fig, "sprint-cfd")

    with (ROOT / "dashboard/wsjf.csv").open(encoding="utf-8") as stream:
        scores = sorted((sum(int(r[key]) for key in ("value","urgency","risk_reduction")) / int(r["size"]),
                         r["initiative"]) for r in csv.DictReader(stream))
    fig, ax = plt.subplots(figsize=(8.2, 4.8))
    ax.barh([label for _, label in scores], [value for value, _ in scores], color="#20583e")
    ax.set(xlabel="WSJF", title="Оқу бастамаларының басымдығы")
    save(fig, "wsjf")
    flow("story-map", ["Аккаунт", "Каталог", "Өтініш", "Шешім", "Қатысу"], "Студентке арналған негізгі жол")
    flow("stride", ["Браузер\nSpoofing", "FastAPI\nRBAC, DoS", "PostgreSQL\nIntegrity", "GitHub/Ollama\nСыртқы дерек"],
         "STRIDE сенім шекаралары")

    source = """import sys
from pathlib import Path
root = next(p for p in (Path.cwd(), *Path.cwd().parents) if (p / 'scripts/schedule_forecast.py').is_file())
sys.path.insert(0, str(root / 'scripts'))
from schedule_forecast import SYNTHETIC, forecast
result = forecast(SYNTHETIC, remaining=24, samples=10000, seed=2026)
assert [result[f'p{p}_weeks'] for p in (50, 70, 85, 95)] == [9, 9, 10, 11]
print([(p, result[f'p{p}_weeks']) for p in (50, 70, 85, 95)])
"""
    output = "[(50, 9), (70, 9), (85, 10), (95, 11)]\n"
    notebook = {"nbformat": 4,"nbformat_minor": 5,
        "metadata":{"kernelspec":{"display_name":"Python 3","language":"python","name":"python3"}},
        "cells":[{"cell_type":"markdown","id":"scope","metadata":{},"source":["# «Спорт» оқу Monte Carlo\n","Синтетикалық throughput; тарихи Word үлгісінен бөлек."]},
                 {"cell_type":"code","id":"bootstrap","metadata":{},"execution_count":1,
                  "source":source.splitlines(keepends=True),
                  "outputs":[{"output_type":"stream","name":"stdout","text":[output]}]}]}
    namespace = {}
    exec(compile(source, "forecast-ipynb", "exec"), namespace)
    assert [namespace["result"][f"p{p}_weeks"] for p in (50,70,85,95)] == [forecast[f"p{p}_weeks"] for p in (50,70,85,95)]
    (OUT / "forecast.ipynb").write_text(json.dumps(notebook,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    deck = Presentation()
    slide = deck.slides.add_slide(deck.slide_layouts[1])
    slide.shapes.title.text = "«Спорт» · мерзім үлгісі"
    slide.placeholders[1].text = (
        "Оқу сценарийі: 24 элемент, 10 000 симуляция, seed 2026\n"
        f"P50 — {forecast['p50_weeks']} апта; P85 — {forecast['p85_weeks']}; P95 — {forecast['p95_weeks']}\n"
        "Тарихи Word үзіндісі бөлек сақталған. Бұл нақты Projects throughput емес.\n"
        "Дерек: project-data/forecast.json")
    deck.save(OUT / "forecast-sponsor.pptx")


if __name__ == "__main__":
    main()
