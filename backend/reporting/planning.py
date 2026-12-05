"""Derive the public planning view from the portfolio source of truth."""
import json
from pathlib import Path

SOURCE = Path(__file__).resolve().parents[2] / "project-data/portfolio.json"
portfolio = json.loads(SOURCE.read_text(encoding="utf-8"))
capacity = portfolio["capacity"]
directions = []
for direction in portfolio["directions"]:
    packages = [row for row in portfolio["wbs"] if row["id"].startswith(direction["id"] + ".")]
    hours = sum(row["hours"] for row in packages)
    directions.append({**direction, "hours": hours, "packages": [row["result"] for row in packages],
                       "weight": hours / capacity["expanded_hours"] * 100})
PLAN = {
    "directions": directions,
    "releases": portfolio["releases"],
    "capacity": {"available": capacity["historical_total"], "planned": capacity["expanded_hours"],
                 "gap": sum(row["hours"] for row in capacity["defer"]), "accepted": capacity["accepted"],
                 "defer": capacity["defer"]},
    "historical": json.loads(Path(__file__).with_name("plan-historical.json").read_text(encoding="utf-8")),
    "packages": portfolio["wbs"],
}
