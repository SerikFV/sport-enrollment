"""Measure one authenticated read endpoint with bounded concurrency."""
import argparse
import json
from concurrent.futures import ThreadPoolExecutor
from os import environ
from time import perf_counter
from urllib.request import Request, urlopen

parser = argparse.ArgumentParser()
parser.add_argument("--base", default="http://127.0.0.1:8080")
parser.add_argument("--requests", type=int, default=100)
parser.add_argument("--workers", type=int, default=8)
args = parser.parse_args()
if not 1 <= args.requests <= 1000 or not 1 <= args.workers <= 32:
    parser.error("Use 1–1000 requests and 1–32 workers.")


def sample(_):
    start = perf_counter()
    request = Request(args.base + "/api/groups", headers={"Authorization": "Bearer " + environ["SPORT_TOKEN"]})
    with urlopen(request, timeout=10) as response:
        assert isinstance(json.load(response), list)
    return (perf_counter() - start) * 1000


with ThreadPoolExecutor(max_workers=args.workers) as pool:
    times = sorted(pool.map(sample, range(args.requests)))
print(json.dumps({"requests": len(times), "workers": args.workers,
                  "p95_ms": round(times[(95 * len(times) + 99) // 100 - 1], 2)}))
