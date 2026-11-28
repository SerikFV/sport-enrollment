"""Bootstrap completed work per week using synthetic history by default."""
import argparse
import csv
import json
import math
import random

parser = argparse.ArgumentParser()
parser.add_argument("--history", help="CSV containing a throughput column, one row per week")
parser.add_argument("--remaining", default=24, type=int)
parser.add_argument("--samples", default=10000, type=int)
args = parser.parse_args()
history = [2, 4, 3, 0, 5, 3, 2, 4]
if args.history:
    with open(args.history, newline="", encoding="utf-8") as stream:
        history = [int(row["throughput"]) for row in csv.DictReader(stream)]
if args.remaining < 1 or args.samples < 1 or not history or min(history) < 0 or max(history) == 0:
    parser.error("Require positive remaining/samples and nonnegative history with positive observations.")
rng = random.Random(2026)
samples = []
for _ in range(args.samples):
    completed = weeks = 0
    while completed < args.remaining:
        completed += rng.choice(history)
        weeks += 1
    samples.append(weeks)
samples.sort()
histogram = {week: samples.count(week) for week in sorted(set(samples))}
print(json.dumps({"basis": "user-supplied" if args.history else "synthetic",
                  "samples": len(samples), "p50_weeks": samples[math.ceil(.50 * len(samples)) - 1],
                  "p85_weeks": samples[math.ceil(.85 * len(samples)) - 1],
                  "deterministic_weeks": math.ceil(args.remaining / (sum(history) / len(history))),
                  "histogram": histogram}, indent=2))
