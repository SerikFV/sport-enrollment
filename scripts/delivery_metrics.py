"""Calculate two restartable sprint reports from an exported state-event history."""
import argparse
import csv
import json
from collections import Counter
from datetime import UTC, date, datetime, time, timedelta
from pathlib import Path
from statistics import median

STATES = ("Backlog", "Ready", "In Progress", "Review", "Done")


def timestamp(value):
    result = datetime.fromisoformat(value)
    if result.tzinfo is None:
        raise ValueError(f"Timestamp needs a UTC offset: {value}")
    return result.astimezone(UTC)


def read_events(path):
    with path.open(encoding="utf-8", newline="") as source:
        rows = [(timestamp(row["at"]), row["issue"], row["state"]) for row in csv.DictReader(source)]
    if not rows or any(not issue or state not in STATES for _, issue, state in rows):
        raise ValueError("Export must contain issue, at and a recognized state for every row.")
    if len({(at, issue) for at, issue, _ in rows}) != len(rows):
        raise ValueError("An issue has conflicting events at the same timestamp.")
    return sorted(rows)


def summarize(events, start_date, finish_date):
    if start_date >= finish_date:
        raise ValueError("The end date must follow the start date.")
    start, end = (datetime.combine(day, time.min, UTC) for day in (start_date, finish_date))
    state, began, completed = {}, {}, {}
    cursor = 0
    cfd = []
    day = start
    while day < end:
        cutoff = day + timedelta(days=1)
        while cursor < len(events) and events[cursor][0] < cutoff:
            at, issue, stage = events[cursor]
            previous = state.get(issue)
            state[issue] = stage
            if stage == "In Progress" and issue not in began:
                began[issue] = at
            if stage == "Done" and previous != "Done":
                if at >= start:
                    completed[issue] = at
            elif previous == "Done":
                completed.pop(issue, None)
                if stage == "In Progress":
                    began[issue] = at
                else:
                    began.pop(issue, None)
            cursor += 1
        counts = Counter(state.values())
        cfd.append({"day": day.date().isoformat(), **{stage: counts[stage] for stage in STATES}})
        day = cutoff
    durations = [(at - began[issue]).total_seconds() / 3600 for issue, at in completed.items() if issue in began]
    return {
        "start_utc": start.isoformat(), "end_utc_exclusive": end.isoformat(),
        "throughput": len(completed), "done_issue_ids": sorted(completed),
        "wip_at_end": sum(state[issue] in ("In Progress", "Review") for issue in state),
        "cycle_time_hours_median": round(median(durations), 2) if durations else None,
        "cycle_time_sample_size": len(durations), "cfd": cfd,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("events", type=Path)
    parser.add_argument("--sprint", nargs=2, type=date.fromisoformat, action="append", required=True,
                        metavar=("START", "END_EXCLUSIVE"))
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    if len(args.sprint) != 2:
        parser.error("Provide two sprint windows.")
    reports = [summarize(read_events(args.events), *window) for window in args.sprint]
    args.output.write_text(json.dumps({"event_source": str(args.events), "sprints": reports}, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
