"""Bootstrap completed work per week using a labeled throughput series."""
import argparse
import csv
import json
import math
import random
from collections import Counter

SYNTHETIC = [2, 4, 3, 0, 5, 3, 2, 4]
DEFAULT_SEED = 2026


def forecast(history, remaining=24, samples=10_000, seed=DEFAULT_SEED, basis="synthetic"):
    if remaining < 1 or samples < 1 or not history or min(history) < 0 or max(history) == 0:
        raise ValueError("Require positive remaining/samples and nonnegative history with positive observations.")
    rng = random.Random(seed)
    histogram = Counter()
    for _ in range(samples):
        completed = weeks = 0
        while completed < remaining:
            completed += rng.choice(history)
            weeks += 1
        histogram[weeks] += 1
    ordered = sorted(histogram.items())
    running = 0
    cdf = []
    for week, count in ordered:
        running += count
        cdf.append({"week": week, "probability": running / samples})
    return {
        "basis": basis, "history": history, "remaining": remaining, "samples": samples, "seed": seed,
        **{f"p{p}_weeks": next(item["week"] for item in cdf if item["probability"] >= p / 100)
           for p in (50, 70, 85, 95)},
        "deterministic_weeks": math.ceil(remaining / (sum(history) / len(history))),
        "histogram": dict(ordered), "cdf": cdf,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--history", help="CSV containing a throughput column, one row per week")
    parser.add_argument("--remaining", default=24, type=int)
    parser.add_argument("--samples", default=10_000, type=int)
    parser.add_argument("--seed", default=DEFAULT_SEED, type=int)
    args = parser.parse_args()
    history = SYNTHETIC
    if args.history:
        with open(args.history, newline="", encoding="utf-8") as stream:
            history = [int(row["throughput"]) for row in csv.DictReader(stream)]
    try:
        result = forecast(history, args.remaining, args.samples, args.seed, "user-supplied" if args.history else "synthetic")
    except ValueError as error:
        parser.error(str(error))
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
