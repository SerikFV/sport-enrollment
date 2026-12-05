"""Fail CI when portfolio identifiers, arithmetic, files or evidence claims diverge."""
import json
import re
from collections import Counter
from pathlib import Path
from zipfile import ZipFile

from business_case import model
from schedule_forecast import SYNTHETIC, forecast

ROOT = Path(__file__).resolve().parents[1]


def read(path):
    return json.loads((ROOT / path).read_text(encoding="utf-8"))


def require(condition, message):
    if not condition:
        raise ValueError(message)


def package_total(packages):
    return sum(row["hours"] for row in packages)


def validate():
    data = read("project-data/portfolio.json")
    packages = {row["id"]: row for row in data["wbs"]}
    require(len(packages) == len(data["wbs"]) == 24, "WBS must have 24 unique packages")
    require(all(re.fullmatch(r"1\.[1-8]\.[1-3]", key) for key in packages), "Invalid WBS ID")
    require(all(row["hours"] > 0 for row in packages.values()), "Invalid WBS estimate")
    capacity = data["capacity"]
    historical = (15 * 10 - 2 * (10 - 5)) * 85 // 100
    require(historical == capacity["historical_total"], "Historical capacity calculation")
    require(capacity["historical_total"] - capacity["historical_work"] == capacity["historical_reserve"],
            "Historical reserve calculation")
    require(package_total(packages.values()) == capacity["expanded_hours"], "WBS total mismatch")
    defer = capacity["defer"]
    require(len({row["package"] for row in defer}) == len(defer), "Duplicate scope deferrals")
    require(all(0 < row["hours"] <= packages[row["package"]]["hours"] for row in defer),
            "Scope deferral exceeds package estimate")
    require(capacity["expanded_hours"] - package_total(defer) == historical, "Scope does not fit capacity")
    require(capacity["accepted"] is False, "Scope proposal lacks external approval")

    allocation = Counter()
    for window in capacity["calendar"].values():
        require(sum(window["allocations"].values()) == window["available"], "Release window exceeds capacity")
        allocation.update(window["allocations"])
    deferred_hours = {row["package"]: row["hours"] for row in defer}
    require(all(allocation[key] + deferred_hours.get(key, 0) == row["hours"] for key, row in packages.items()),
            "Calendar does not cover retained scope")

    releases = data["releases"]
    require([row["id"] for row in releases] == ["R1", "R2", "R3"], "Missing release")
    require(Counter(key for release in releases for key in release["packages"]) == Counter(packages.keys()),
            "Each WBS package must belong to one release")
    for release in releases:
        require(package_total(packages[key] for key in release["packages"]) == release["hours"], "Release estimate mismatch")
    wbs_table = (ROOT / "docs/planning/WBS.md").read_text(encoding="utf-8")
    table_hours = {key: int(hours) for key, hours in re.findall(r"^\| (1\.\d\.\d) \| [^|]+ \| (\d+) \|", wbs_table, re.M)}
    require(table_hours == {k: v["hours"] for k, v in packages.items()}, "WBS Markdown and JSON differ")
    require(re.findall(r"\*\*(1\.\d)\*\* \| [^|]+ \| \*\*(\d+)\*\*", wbs_table) == [
        (f"1.{i}", str(package_total(v for k, v in packages.items() if k.startswith(f"1.{i}."))))
        for i in range(1, 9)], "WBS direction totals differ")

    import sys
    sys.path.insert(0, str(ROOT / "backend"))
    from reporting.planning import PLAN
    require(len(PLAN["directions"]) == 8 and len(PLAN["packages"]) == 24, "API plan differs from portfolio")
    require(sum(row["hours"] for row in PLAN["directions"]) == 161, "Direction hours mismatch")
    require(PLAN["capacity"]["gap"] == 42 and PLAN["capacity"]["available"] == 119, "Dashboard capacity mismatch")
    for row in data["wbs"]:
        require(row["deferred_hours"] == deferred_hours.get(row["id"], 0), "WBS deferral mismatch")
        require(row["actual_hours"] is None and row["timesheet_available"] is False, "Unverified actual effort")
        require(all((ROOT / path).exists() for path in row["test_evidence"]), "Missing package evidence")
    require(not {"1.5.2", "1.5.3"}.intersection(deferred_hours), "Implemented reports were deferred")
    tests = data["tests"]
    require(all((ROOT / path).is_file() for path in tests.values()), "Missing test evidence path")
    backlog = data["backlog"]
    stories = {item["id"] for item in backlog}
    require(stories == {f"US-{i:02}" for i in range(1, 19)} and len(backlog) == len(stories), "Invalid Story IDs")
    for item in backlog:
        require(item["wbs"] in packages, f'{item["id"]}: missing WBS')
        require(item["scope"] != "MVP" or item["test"] in tests, f'{item["id"]}: missing MVP test')
    nfr = data["requirements"]
    require({item["id"] for item in nfr} == {f"NFR-{i:02}" for i in range(1, 13)} and len(nfr) == 12, "Invalid NFR IDs")
    require(all(item["test"] in tests or item["test"] is None and item["note"] for item in nfr), "Broken NFR trace")
    require({u["id"] for u in data["uat"]} == {f"U{i:02}" for i in range(1, 11)}, "UAT coverage missing")
    require(not any(u["signed"] for u in data["uat"]), "External signatures are unverified")

    require(read("project-data/budget.json") == model(), "Budget differs from Python formulas")
    require(read("project-data/forecast.json") == json.loads(json.dumps(forecast(SYNTHETIC))), "Forecast differs")
    require(data["metrics"]["forecast_historical"]["basis"] != read("project-data/forecast.json")["basis"],
            "Historical and synthetic forecast mixed")
    require(read("project-data/sprint-learning.json")["event_source"].endswith("sprint-learning.csv"),
            "Simulation must cite a labeled source")
    for sprint in data["sprints"]:
        require(set(sprint["stories"]) <= stories and sprint["fact"] is None, "Sprint claims need actual events")
        report = read(sprint["snapshot"])
        require(report["branch"] == data["project"]["branch"] == "main", "Report branch mismatch")
        require(sum(row["count"] for row in report["commit_daily"]) == len(report["commits"]) == report["kpi"]["commits"],
                "GitHub snapshot counts mismatch")
    dora = data["metrics"]["dora"]
    evidence = {row["id"]: row for row in data["evidence"]}
    require(evidence[dora["source"]]["kind"] == "deployment_registry", "CI cannot count as production")
    require(dora["visible_production_records"] == evidence[dora["source"]]["records"], "DORA source count mismatch")
    for key in ("lead_time_hours_median", "change_failure_rate_pct", "time_to_restore_hours_median"):
        require(dora[key] is None, f"{key} lacks deployment evidence")
    ai = data["metrics"]["ai"]
    require(ai["labels"] == read(ai["source"])["labels"] == "unverified" and ai["decision"] == "NO-GO",
            "AI results cannot be promoted without gold labels")
    app = (ROOT / "dashboard/app.py").read_text(encoding="utf-8")
    require(all(path in app for path in ("project-data/portfolio.json", "project-data/budget.json", "project-data/forecast.json")),
            "Dashboard must consume the published model")

    with ZipFile(ROOT / "reports/final/sport-defense-task2.pptx") as deck:
        require(deck.testzip() is None, "Invalid presentation")
        slides = b"".join(deck.read(path) for path in deck.namelist()
                          if re.fullmatch(r"ppt/slides/slide\d+.xml", path))
        values = [capacity["expanded_hours"], capacity["historical_total"], package_total(defer)]
        require(all(str(value).encode() in slides for value in values), "Presentation capacity figures differ")
    for path in [ROOT / "README.md", *(ROOT / "docs").rglob("*.md")]:
        for link in re.findall(r"\]\(([^)]+)\)", path.read_text(encoding="utf-8")):
            if "://" not in link and not link.startswith("#"):
                require((path.parent / link.split("#")[0]).exists(), f"{path.relative_to(ROOT)}: missing {link}")
    issues = read("reports/labs/evidence/issues-current.json")
    current = read("reports/labs/evidence/current-status.json")
    opened = [row for row in issues if row["state"] == "OPEN"]
    risks = [row for row in opened if any(label["name"].casefold() in ("risk", "blocked") for label in row["labels"])]
    require(current["kpi"]["open"] == len(opened), "Issue snapshot open count differs")
    require(current["kpi"]["closed"] == len(issues) - len(opened), "Issue snapshot closed count differs")
    require(set(current["risk_flags"]) == {row["number"] for row in risks}, "Risk labels and snapshot differ")
    raw_trivy = read("reports/labs/evidence/trivy.json")
    require(not any(row.get("Vulnerabilities") for row in raw_trivy.get("Results", [])), "Trivy raw findings")
    require(read("reports/labs/evidence/gitleaks.json") == [], "Gitleaks raw findings")
    jobs = read("reports/labs/evidence/security-workflow.json")["jobs"]
    steps = {step["name"]: step["conclusion"] for job in jobs for step in job["steps"]}
    require(all(steps.get(name) == "success" for name in
                ("Trivy tracked source scan", "Gitleaks history scan", "Record scanner evidence")),
            "Scanner workflow step did not pass")
    for row in read("reports/labs/evidence/security-scans.json"):
        require(row["result"] == "pass" and row["finding_count"] == 0, "Scanner has unresolved findings")
        require(len(row["commit_sha"]) == 40 and row["workflow_run_url"].startswith("https://github.com/"),
                "Missing scanner provenance")
    for i in range(1, 16):
        source = ROOT / f"docs/labs/lab-{i:02}/FULL_REPORT.md"
        require(source.is_file() and source.read_text(encoding="utf-8").count("\n## ") >= 4, f"Lab {i}: report incomplete")
        with ZipFile(ROOT / f"reports/labs/Файзуллаев_С_ЗЖ_{i:02}.docx") as word:
            require(word.testzip() is None, f"Lab {i}: invalid Word ZIP")
            require(b"Times New Roman" in word.read("word/styles.xml") and b'w:val="28"' in word.read("word/styles.xml"),
                    f"Lab {i}: Word typography")
            require(b"<w:tbl>" in word.read("word/document.xml"), f"Lab {i}: missing Word table")
            xml = word.read("word/document.xml").decode("utf-8")
            require("8 бағыт" in xml and "24 пакет" in xml and "161" in xml and "119" in xml and "42" in xml,
                    f"Lab {i}: current figures missing from Word")


if __name__ == "__main__":
    validate()
    print("15 Markdown/Word reports; WBS, tests, budgets, evidence, Dashboard and defense checks passed.")
