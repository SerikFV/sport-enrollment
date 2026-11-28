"""Collect a time-bounded GitHub report. The renderer never supplies missing numbers."""
import argparse
import json
import os
from datetime import UTC, date, datetime, time, timedelta
from pathlib import Path
from urllib.parse import urlencode
from urllib.request import Request, urlopen

PULL_REQUEST = "pull_request"
API = "https://api.github.com"


def collect(resource, params, token):
    results = []
    for page in range(1, 101):
        query = urlencode(dict(params, page=page, per_page=100))
        headers = {"Accept": "application/vnd.github+json", "X-GitHub-Api-Version": "2022-11-28"}
        if token:
            headers["Authorization"] = "Bearer " + token
        request = Request(f"{API}/{resource}?{query}", headers=headers)
        with urlopen(request, timeout=20) as response:
            batch = json.load(response)
        results.extend(batch)
        if len(batch) < 100:
            return results
    raise RuntimeError("GitHub page limit reached; report would be incomplete.")


def facts(repository, branch, period_end, token, period_start=None):
    end = datetime.combine(period_end, time.min, UTC)
    start = datetime.combine(period_start, time.min, UTC) if period_start else end - timedelta(days=7)
    if start >= end:
        raise ValueError("The report end must follow its start.")
    start_iso, end_iso = start.isoformat(), end.isoformat()

    def within(value):
        return value is not None and start <= datetime.fromisoformat(value.replace("Z", "+00:00")) < end

    issues = collect(f"repos/{repository}/issues", {"state": "all", "since": start_iso}, token)
    issues = [row for row in issues if PULL_REQUEST not in row]
    commits = collect(f"repos/{repository}/commits", {"sha": branch, "since": start_iso, "until": end_iso}, token)
    commits = [row for row in commits if within(row["commit"]["committer"]["date"])]
    return {
        "repository": repository, "branch": branch, "start_utc": start_iso, "end_utc_exclusive": end_iso,
        "opened": [row["number"] for row in issues if within(row["created_at"])],
        "closed": [row["number"] for row in issues if within(row["closed_at"])],
        "commits": [row["sha"] for row in commits],
        "risk_flags": [row["number"] for row in issues if row["state"] == "open" and within(row["updated_at"])
                       and {"blocked", "risk"}.intersection(label["name"].lower() for label in row["labels"])],
    }


def render(data):
    return "\n".join([
        "# Апталық статус", "",
        f'Кезең (UTC): {data["start_utc"]} → {data["end_utc_exclusive"]} (соңғы шек кірмейді).',
        f'Ашылған Issue: {len(data["opened"])}. Жабылған Issue: {len(data["closed"])}.',
        f'Коммит: {len(data["commits"])}. Өзгерген ашық тәуекел белгілері: {data["risk_flags"]}.',
        "WIP, cycle time, нақты уақыт үнемі: деректер жоқ.", "",
        "Есеп Python шаблонымен жасалды. AI мәтіні бөлек тексерілуі тиіс.", "",
    ])


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--repository", default="SerikFV/sport-enrollment")
    parser.add_argument("--branch", default="main")
    parser.add_argument("--start", type=date.fromisoformat)
    parser.add_argument("--end", type=date.fromisoformat, default=datetime.now(UTC).date())
    parser.add_argument("--output", default="reports/final/status")
    args = parser.parse_args()
    data = facts(args.repository, args.branch, args.end, os.environ.get("GITHUB_TOKEN"), args.start)
    target = Path(args.output)
    target.parent.mkdir(parents=True, exist_ok=True)
    target.with_suffix(".json").write_text(json.dumps(data, indent=2), encoding="utf-8")
    target.with_suffix(".md").write_text(render(data), encoding="utf-8")
