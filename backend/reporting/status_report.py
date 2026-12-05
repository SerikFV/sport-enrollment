"""Collect GitHub facts for an inclusive calendar window in Qyzylorda."""
import argparse
import json
import os
import re
from collections import Counter
from datetime import UTC, date, datetime, time, timedelta, timezone
from pathlib import Path
from urllib.parse import urlencode
from urllib.request import Request, urlopen

from .planning import PLAN

API = "https://api.github.com"
LOCAL = timezone(timedelta(hours=5), "Asia/Qyzylorda")
DEFAULT_REPOSITORY = "SerikFV/sport-enrollment"
DEFAULT_BRANCH = "main"


def validate_target(repository, branch):
    if not re.fullmatch(r"[\w.-]+/[\w.-]+", repository, flags=re.ASCII) or any(
        part in (".", "..") for part in repository.split("/")
    ):
        raise ValueError("Invalid GitHub repository.")
    if (not re.fullmatch(r"[\w./-]{1,200}", branch, flags=re.ASCII) or ".." in branch
            or any(not part or part.startswith(".") or part.endswith(".lock") for part in branch.split("/"))
            or branch.endswith(".")):
        raise ValueError("Invalid GitHub branch.")


def finish_dates(start, end):
    today = datetime.now(LOCAL).date()
    if start > end or end > today or (end - start).days >= 366:
        raise ValueError("Күн аралығы жарамсыз. 366 күнге дейінгі аралықты таңдаңыз.")
    return start, end


def github(path, token, *, body=None):
    headers = {"Accept": "application/vnd.github+json", "X-GitHub-Api-Version": "2022-11-28",
               "User-Agent": "sport-enrollment-report"}
    if token:
        headers["Authorization"] = "Bearer " + token
    if body is not None:
        headers["Content-Type"] = "application/json"
    request = Request(f"{API}/{path}", data=json.dumps(body).encode() if body is not None else None, headers=headers)
    with urlopen(request, timeout=8) as response:
        return json.load(response)


def collect(resource, params, token):
    results = []
    for page in range(1, 101):
        batch = github(f"{resource}?{urlencode(dict(params, page=page, per_page=100))}", token)
        if not isinstance(batch, list):
            raise ValueError("GitHub response must be a list.")
        results.extend(batch)
        if len(batch) < 100:
            return results
    raise RuntimeError("GitHub page limit reached; report would be incomplete.")


def parse_timestamp(value):
    return datetime.fromisoformat(value.replace("Z", "+00:00"))


def facts(repository, branch, period_end, token, period_start=None):
    """Keep the CLI and API on one collector; period_end is exclusive."""
    validate_target(repository, branch)
    first, last = finish_dates(period_start or period_end - timedelta(days=7), period_end - timedelta(days=1))
    start = datetime.combine(first, time.min, LOCAL).astimezone(UTC)
    end = datetime.combine(period_end, time.min, LOCAL).astimezone(UTC)

    def within(value):
        return value is not None and start <= parse_timestamp(value) < end

    issues = [row for row in collect(f"repos/{repository}/issues", {"state": "all"}, token)
              if "pull_request" not in row]
    commit_rows = collect(f"repos/{repository}/commits", {
        "sha": branch, "since": start.isoformat(), "until": end.isoformat(),
    }, token)
    base = f"https://github.com/{repository}"
    issue_details = [{
        "number": row["number"], "title": row["title"], "state": row["state"],
        "created_at": row["created_at"], "closed_at": row["closed_at"], "updated_at": row["updated_at"],
        "labels": [label["name"] for label in row["labels"]], "url": f'{base}/issues/{row["number"]}',
    } for row in issues]
    risks = [{**row, "labels": [label for label in row["labels"] if label.casefold() in ("risk", "blocked")]}
             for row in issue_details if row["state"] == "open"
             and any(label.casefold() in ("risk", "blocked") for label in row["labels"])]
    commits = [{"sha": row["sha"], "at": row["commit"]["committer"]["date"],
                "url": f'{base}/commit/{row["sha"]}'} for row in commit_rows if within(row["commit"]["committer"]["date"])]
    daily_counts = Counter(parse_timestamp(row["at"]).astimezone(LOCAL).date() for row in commits)
    daily = []
    weekly_counts = Counter()
    day = first
    while day <= last:
        count = daily_counts[day]
        daily.append({"date": day.isoformat(), "count": count})
        weekly_counts[day - timedelta(days=day.weekday())] += count
        day += timedelta(days=1)
    opened = [row["number"] for row in issue_details if within(row["created_at"])]
    closed = [row["number"] for row in issue_details if within(row["closed_at"])]
    return {
        "repository": repository, "branch": branch, "start": first.isoformat(), "end": last.isoformat(),
        "start_utc": start.isoformat(), "end_utc_exclusive": end.isoformat(), "timezone": "Asia/Qyzylorda",
        "generated_at": datetime.now(LOCAL).isoformat(timespec="seconds"),
        "opened": opened, "closed": closed, "commits": [row["sha"] for row in commits],
        "risk_flags": [row["number"] for row in risks],
        "issues": issue_details, "commit_details": commits, "risks": risks,
        "kpi": {"closed": sum(row["state"] == "closed" for row in issue_details),
                "open": sum(row["state"] == "open" for row in issue_details),
                "commits": len(commits), "risks": len(risks)},
        "risk_counts": {label: sum(label in [value.casefold() for value in row["labels"]] for row in risks)
                        for label in ("risk", "blocked")},
        "issue_activity": {"opened": len(opened), "closed": len(closed)},
        "commit_daily": daily,
        "commit_weekly": [{"date": week.isoformat(), "count": count} for week, count in sorted(weekly_counts.items())],
        "sources": {"issues": f"{base}/issues", "commits": f"{base}/commits/{branch}",
                    "plan": f"{base}/blob/{branch}/project-data/portfolio.json"},
        "plan": PLAN,
    }


def render(data):
    return "\n".join([
        "# Спорт · Жобалық есеп", "",
        f'{data["repository"]} · {data["branch"]}',
        f'Кезең: {data["start"]} — {data["end"]} ({data["timezone"]}).',
        f'Ағымдағы ашық: {data["kpi"]["open"]}. Жабық: {data["kpi"]["closed"]}.',
        f'Кезеңде ашылған: {len(data["opened"])}. Жабылған: {len(data["closed"])}.',
        f'Коммиттер: {len(data["commits"])}. Ашық тәуекелдер: {data["risk_flags"]}.',
        f'Жасалған уақыт: {data["generated_at"]}.', "",
        "Тапсырма күйлері есеп жасалған сәтке тиесілі. Жабылу оқиғасы GitHub closed_at өрісінен алынады.",
        "Күндік коммиттер: " + ", ".join(f'{row["date"]}: {row["count"]}' for row in data["commit_daily"]),
        "Апталық коммиттер: " + ", ".join(f'{row["date"]}: {row["count"]}' for row in data["commit_weekly"]),
        "Дереккөздер: " + ", ".join(data["sources"].values()), "",
    ])


def main():
    import sys
    from urllib.error import URLError

    from .exports import pdf

    parser = argparse.ArgumentParser()
    parser.add_argument("--repository", default=DEFAULT_REPOSITORY)
    parser.add_argument("--branch", default=DEFAULT_BRANCH)
    parser.add_argument("--start", type=date.fromisoformat)
    parser.add_argument("--end", type=date.fromisoformat, default=datetime.now(LOCAL).date(),
                        help="Exclusive end date; default reports the last seven complete local days.")
    parser.add_argument("--output", default="reports/final/status")
    args = parser.parse_args()
    try:
        data = facts(args.repository, args.branch, args.end, os.environ.get("GITHUB_TOKEN"), args.start)
    except (URLError, TimeoutError, ValueError, KeyError, TypeError, RuntimeError):
        sys.exit("GitHub деректері алынбады. API қолжетімділігі мен есеп параметрлерін тексеріңіз.")
    rendered = pdf(data)
    target = Path(args.output)
    target.parent.mkdir(parents=True, exist_ok=True)
    target.with_suffix(".json").write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    target.with_suffix(".md").write_text(render(data), encoding="utf-8")
    target.with_suffix(".pdf").write_bytes(rendered)
