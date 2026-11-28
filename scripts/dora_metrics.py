"""Calculate DORA only from recorded production deployments and incident evidence."""
import argparse
import csv
import json
from datetime import UTC, date, datetime, time
from pathlib import Path
from statistics import median

from delivery_metrics import timestamp


def summarize(rows, start_date, end_date):
    if start_date >= end_date:
        raise ValueError("The end date must follow the start date.")
    start, end = (datetime.combine(day, time.min, UTC) for day in (start_date, end_date))
    production = []
    for row in rows:
        if row["environment"] != "production":
            continue
        deployed = timestamp(row["deployed_at"])
        if start <= deployed < end:
            production.append((deployed, row))
    if len({row["deployment_id"] for _, row in production}) != len(production):
        raise ValueError("Duplicate deployment ID.")
    leads, restores, known_failures = [], [], []
    for deployed, row in production:
        if row["change_at"]:
            hours = (deployed - timestamp(row["change_at"])).total_seconds() / 3600
            if hours < 0:
                raise ValueError("Change timestamp follows deployment.")
            leads.append(hours)
        if row["failed"] not in ("", "yes", "no"):
            raise ValueError("failed must be yes, no or empty.")
        if row["failed"]:
            known_failures.append(row["failed"] == "yes")
        if row["failed"] == "yes" and row["incident_at"] and row["restored_at"]:
            hours = (timestamp(row["restored_at"]) - timestamp(row["incident_at"])).total_seconds() / 3600
            if hours < 0:
                raise ValueError("Recovery timestamp precedes incident.")
            restores.append(hours)
    count = len(production)
    return {
        "deployment_count": count,
        "deployments_per_week": round(count * 7 / (end_date - start_date).days, 2),
        "lead_time_hours_median": round(median(leads), 2) if leads else None,
        "change_failure_rate_pct": round(100 * sum(known_failures) / count, 2)
        if count and len(known_failures) == count else None,
        "time_to_restore_hours_median": round(median(restores), 2) if restores else None,
        "lead_time_samples": len(leads), "failure_status_samples": len(known_failures), "restore_samples": len(restores),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("deployments", type=Path)
    parser.add_argument("--start", type=date.fromisoformat, required=True)
    parser.add_argument("--end", type=date.fromisoformat, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    with args.deployments.open(encoding="utf-8", newline="") as source:
        result = summarize(csv.DictReader(source), args.start, args.end)
    report = {"source": str(args.deployments), "start": str(args.start), "end_exclusive": str(args.end), **result}
    args.output.write_text(json.dumps(report, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
