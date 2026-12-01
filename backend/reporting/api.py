"""Fetch and export a bounded, administrator-owned report snapshot."""
import os
from collections import OrderedDict
from datetime import date, timedelta
from secrets import token_urlsafe
from threading import Lock
from time import monotonic
from typing import Literal
from urllib.error import URLError

from fastapi import HTTPException, Response

from . import exports, pm_assistant, projects, status_report

CACHE_TTL = 900
CACHE_SIZE = 24
snapshots = OrderedDict()
cache_lock = Lock()


def collect_report(owner, start: date, end: date, ai: bool):
    try:
        status_report.finish_dates(start, end)
    except ValueError as error:
        raise HTTPException(422, str(error)) from None
    repository = os.getenv("SPORT_REPORT_REPOSITORY", status_report.DEFAULT_REPOSITORY)
    branch = os.getenv("SPORT_REPORT_BRANCH", status_report.DEFAULT_BRANCH)
    token = os.getenv("GITHUB_TOKEN")
    try:
        report = status_report.facts(repository, branch, end + timedelta(days=1), token, start)
    except (URLError, TimeoutError, RuntimeError, KeyError, TypeError, ValueError):
        raise HTTPException(502, "Деректер алынбады. GitHub API байланысын тексеріп, қайталап көріңіз.") from None
    report["sprint"] = projects.sprint(repository, token)
    report["summary"] = summarize(report, ai)
    key = token_urlsafe(18)
    with cache_lock:
        now = monotonic()
        while snapshots and (len(snapshots) >= CACHE_SIZE or next(iter(snapshots.values()))[1] <= now):
            snapshots.popitem(last=False)
        snapshots[key] = (owner, now + CACHE_TTL, report)
    return {"id": key, **report}


def summarize(report, ai):
    lines = pm_assistant.authorized(report)
    summary = {"source": "python", "lines": lines, "error": None}
    if not ai:
        return summary
    model = os.getenv("OLLAMA_MODEL")
    if not model:
        return {**summary, "error": "Ollama моделі бапталмаған. Python есебі көрсетілді."}
    try:
        raw = pm_assistant.generate(model, pm_assistant.PROMPTS["v2"], lines, timeout=12)
        verified, _ = pm_assistant.verify(raw, lines)
        if verified:
            return {"source": "ollama", "lines": verified, "error": None}
    except (URLError, TimeoutError, KeyError, TypeError, ValueError):
        pass
    return {**summary, "error": "Ollama қорытындысы алынбады немесе тексерістен өтпеді. Python есебі көрсетілді."}


def export_report(owner, report_id, kind: Literal["json", "pdf", "xlsx"]):
    with cache_lock:
        snapshot = snapshots.get(report_id)
        if not snapshot or snapshot[0] != owner or snapshot[1] <= monotonic():
            raise HTTPException(404, "Есептің мерзімі аяқталды. Есепті қайта жаңартыңыз.")
        report = snapshot[2]
    render, media = {
        "json": (exports.json_bytes, "application/json"),
        "pdf": (exports.pdf, "application/pdf"),
        "xlsx": (exports.excel, "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"),
    }[kind]
    return Response(render(report), media_type=media, headers={
        "Cache-Control": "no-store",
        "Content-Disposition": f'attachment; filename="sport-report-{report["start"]}-{report["end"]}.{kind}"',
    })
