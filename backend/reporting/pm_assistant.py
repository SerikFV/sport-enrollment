"""Arrange GitHub facts with Ollama and verify every sentence before saving the text."""
import argparse
import csv
import json
import os
from pathlib import Path
from statistics import mean
from time import perf_counter
from urllib.request import Request, urlopen

PROMPTS = {
    "v1": "Choose an ordering for these exact Kazakh project statements. Return a JSON array of unchanged strings.",
    "v2": (
        "Write an executive update using only these verified Kazakh sentences. Return a JSON array "
        "containing each sentence exactly once and unchanged. Order by delivery progress, then risks, "
        "then missing metrics. Use no markdown and add no numbers or explanations."
    ),
}


def authorized(data):
    return [
        f'Негізгі кезең: {data.get("start", data["start_utc"])} → {data.get("end", data["end_utc_exclusive"])}.',
        f'Ашылған Issue: {len(data["opened"])}. Жабылған Issue: {len(data["closed"])}.',
        f'Коммиттер саны: {len(data["commits"])}.',
        f'Қазір ашық тәуекелдер: {len(data["risk_flags"])}.',
        f'Назар аудару қажет ашық Risk/Blocked мәселелері: {", ".join(map(str, data["risk_flags"])) or "жоқ"}.',
        "WIP, цикл уақыты және уақыт үнемі: бұл факт көзінде деректер жоқ.",
    ]


def verify(raw, allowed):
    try:
        received = json.loads(raw)
    except json.JSONDecodeError:
        return None, ["Response is not a JSON array."]
    if not isinstance(received, list) or not all(isinstance(item, str) for item in received):
        return None, ["Response is not an array of strings."]
    if sorted(received) != sorted(allowed):
        return None, ["Response changed, added, removed or duplicated a verified statement."]
    return received, []


def generate(model, prompt, allowed, *, timeout=120):
    payload = {"model": model, "stream": False, "options": {"temperature": 0, "seed": 2026},
               "messages": [{"role": "system", "content": prompt}, {
                   "role": "user", "content": json.dumps(allowed, ensure_ascii=False),
               }]}
    endpoint = os.getenv("OLLAMA_URL", "http://127.0.0.1:11434").rstrip("/")
    request = Request(endpoint + "/api/chat", json.dumps(payload).encode(),
                      {"Content-Type": "application/json"})
    with urlopen(request, timeout=timeout) as response:
        return json.load(response)["message"]["content"]


def timing(path, setup_seconds):
    with path.open(encoding="utf-8", newline="") as source:
        rows = list(csv.DictReader(source))
    if len(rows) < 3 or any(not row["source"] for row in rows):
        raise ValueError("At least three measured runs with evidence are required.")
    durations = [[float(row[field]) for field in ("manual_seconds", "generation_seconds", "verification_seconds")]
                 for row in rows]
    if len({row["run_id"] for row in rows}) != len(rows) or any(min(row) < 0 for row in durations):
        raise ValueError("Duplicate run or negative measurement.")
    manual, generated, verified = map(mean, zip(*durations))
    saved = manual - generated - verified
    return {"samples": len(rows), "manual_seconds_mean": manual, "generation_seconds_mean": generated,
            "verification_seconds_mean": verified, "net_seconds_per_report": saved,
            "payback_reports": setup_seconds / saved if saved > 0 and setup_seconds is not None else None}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--facts", type=Path)
    parser.add_argument("--model")
    parser.add_argument("--output", type=Path)
    parser.add_argument("--timing", type=Path)
    parser.add_argument("--setup-seconds", type=float)
    args = parser.parse_args()
    if args.timing:
        if args.setup_seconds is not None and args.setup_seconds < 0:
            parser.error("Setup duration cannot be negative.")
        print(json.dumps(timing(args.timing, args.setup_seconds), indent=2))
        return
    if not (args.facts and args.model and args.output):
        parser.error("Specify --facts, --model and --output.")
    allowed = authorized(json.loads(args.facts.read_text(encoding="utf-8")))
    args.output.mkdir(parents=True, exist_ok=True)
    for variant, prompt in PROMPTS.items():
        start = perf_counter()
        raw = generate(args.model, prompt, allowed)
        generated = perf_counter()
        verified, errors = verify(raw, allowed)
        evidence = {"model": args.model, "variant": variant, "temperature": 0, "seed": 2026,
                    "generation_seconds": generated - start, "verification_seconds": perf_counter() - generated,
                    "facts": str(args.facts), "allowed": allowed, "raw": raw, "errors": errors}
        (args.output / f"{variant}.json").write_text(json.dumps(evidence, indent=2, ensure_ascii=False), encoding="utf-8")
        report = args.output / f"{variant}.md"
        if verified:
            report.write_text("# PM статус\n\nOllama таңдаған және Python тексерген тұжырымдар.\n\n"
                              + "\n".join(f"- {line}" for line in verified) + "\n", encoding="utf-8")
        else:
            report.unlink(missing_ok=True)


if __name__ == "__main__":
    main()
