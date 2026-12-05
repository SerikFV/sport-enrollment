from datetime import date, timedelta
from io import BytesIO
from urllib.error import URLError
from zipfile import ZipFile

from reporting import pm_assistant, projects, status_report

from .helpers import sign_in, sign_up

URL = "/api/admin/project-reports"
START = date(2026, 11, 22)
END = date(2026, 11, 28)


def response_query(client, headers, **options):
    return client.get(URL, params={"start": START.isoformat(), "end": END.isoformat(), **options}, headers=headers)


def github_fixture(resource, params, token):
    if resource.endswith("/issues"):
        return [
            {"number": 1, "title": "{=1+2}", "state": "open", "created_at": "2026-11-21T18:59:59Z",
             "closed_at": None, "updated_at": "2026-11-28T18:22:00Z", "labels": [{"name": "Blocked"}]},
            {"number": 2, "title": "Қазақстан · Өтініш", "state": "closed", "created_at": "2026-11-21T19:00:00Z",
             "closed_at": "2026-11-28T18:59:59Z", "updated_at": "2026-11-28T18:59:59Z", "labels": []},
            {"number": 3, "pull_request": {}, "state": "open"},
        ]
    assert params["until"] == "2026-11-28T19:00:00+00:00"
    return [{"sha": number * 40, "commit": {"committer": {"date": when}}} for number, when in [
        ("a", "2026-11-21T19:00:00Z"), ("b", "2026-11-28T18:59:59Z"), ("c", "2026-11-28T19:00:00Z"),
    ]]


def test_dashboard_and_downloads_use_one_authorized_snapshot(client, monkeypatch, tmp_path):
    monkeypatch.setattr(status_report, "collect", github_fixture)
    monkeypatch.delenv("OLLAMA_MODEL", raising=False)
    admin = sign_in(client, "admin")
    student = sign_up(client, "student")
    coach = sign_in(client, "coach")
    assert response_query(client, {}).status_code == 401
    assert response_query(client, student).status_code == 403
    assert client.get(URL + "/plan", headers=coach).status_code == 403
    assert response_query(client, admin, start="today").status_code == 422
    assert response_query(client, admin, start=(END + timedelta(days=1)).isoformat()).status_code == 422
    response = response_query(client, admin, ai="true")
    assert response.status_code == 200, response.text
    data = response.json()
    assert data["kpi"] == {"closed": 1, "open": 1, "commits": 2, "risks": 1}
    assert data["opened"] == [2] and data["closed"] == [2]
    assert [item["count"] for item in data["commit_daily"]] == [1, 0, 0, 0, 0, 0, 1]
    assert sum(item["count"] for item in data["commit_weekly"]) == 2
    assert data["sprint"] is None
    assert data["summary"]["source"] == "python" and data["summary"]["error"]
    from reporting.planning import portfolio
    plan = client.get(URL + "/plan", headers=admin).json()
    assert plan == data["plan"]
    assert len(plan["directions"]) == len(portfolio["directions"]) == 8
    assert len(plan["packages"]) == len(portfolio["wbs"]) == 24
    assert plan["capacity"]["planned"] == sum(row["hours"] for row in portfolio["wbs"]) == 161
    assert plan["capacity"]["available"] == 119 and plan["capacity"]["gap"] == 42
    assert len(plan["releases"]) == 3 and not plan["capacity"]["accepted"]
    assert data["risk_counts"] == {"risk": 0, "blocked": 1}
    route = f'{URL}/{data.pop("id")}'
    assert client.get(f"{route}/pdf", headers=student).status_code == 403
    assert client.get(f"{route}/json", headers=admin).json() == data
    pdf = client.get(f"{route}/pdf", headers=admin)
    assert pdf.headers["content-type"] == "application/pdf" and pdf.content.startswith(b"%PDF-")
    assert b"/ToUnicode" in pdf.content
    (tmp_path / "report.pdf").write_bytes(pdf.content)
    workbook = client.get(f"{route}/xlsx", headers=admin)
    with ZipFile(BytesIO(workbook.content)) as archive:
        assert archive.testzip() is None
        assert all(name in archive.read("xl/workbook.xml") for name in [b"KPI", b"Issues", b"Commits", b"Risks"])
        assert b"<f" not in archive.read("xl/worksheets/sheet2.xml")
        assert b"{=1+2}" in archive.read("xl/sharedStrings.xml")


def test_refresh_retries_github_and_verified_ollama_falls_back(client, monkeypatch):
    calls = []

    def collect(resource, params, token):
        calls.append(resource)
        if len(calls) == 1:
            raise URLError("private diagnostic")
        return github_fixture(resource, params, token)

    monkeypatch.setattr(status_report, "collect", collect)
    admin = sign_in(client, "admin")
    response = response_query(client, admin)
    assert response.status_code == 502
    assert "Деректер алынбады" in response.json()["detail"]
    assert "private diagnostic" not in response.text
    monkeypatch.setenv("OLLAMA_MODEL", "test-model")
    monkeypatch.setattr(pm_assistant, "generate", lambda *args, **kwargs: '["Invented statistic: 99"]')
    assert response_query(client, admin, ai="true").json()["summary"]["source"] == "python"
    assert len(calls) == 3

    def approved(model, prompt, statements, *, timeout):
        import json
        assert "{=1+2}" not in statements
        return json.dumps(statements[::-1])

    monkeypatch.setattr(pm_assistant, "generate", approved)
    assert response_query(client, admin, ai="true").json()["summary"]["source"] == "ollama"


def test_projects_uses_only_configured_iteration_and_repository(monkeypatch):
    monkeypatch.setenv("SPORT_PROJECT_ID", "project")
    monkeypatch.setenv("SPORT_ITERATION_ID", "selected")

    def item(repo, iteration, status):
        return {"content": {"repository": {"nameWithOwner": repo}}, "iteration": {"iterationId": iteration, "title": "Sprint"},
                "status": {"name": status}}

    repo = status_report.DEFAULT_REPOSITORY
    monkeypatch.setattr(projects, "github", lambda *args, **kwargs: {"data": {"node": {
        "url": "https://github.com/example/projects/1",
        "items": {"pageInfo": {"hasNextPage": False}, "nodes": [
            item(repo, "selected", "Done"), item(repo, "selected", "Ready"),
            item(repo, "another", "Done"), item("other/repo", "selected", "Done"),
        ]},
    }}})
    result = projects.sprint(repo, "test-token")
    assert (result["planned"], result["completed"], result["remaining"], result["percent"]) == (2, 1, 1, 50)


def test_risk_counts_ignore_closed_and_unlabelled_issues(monkeypatch):
    def source(resource, params, token):
        if resource.endswith('/commits'):
            return []
        base = github_fixture(resource, params, token)[0]
        return [
            {**base, 'number': 10, 'labels': [{'name': 'Risk'}]},
            {**base, 'number': 11, 'state': 'closed', 'labels': [{'name': 'Risk'}]},
            {**base, 'number': 12, 'labels': []},
            {**base, 'number': 13, 'labels': [{'name': 'Risk'}, {'name': 'Blocked'}]},
        ]
    monkeypatch.setattr(status_report, 'collect', source)
    report = status_report.facts(status_report.DEFAULT_REPOSITORY, 'main', END + timedelta(days=1), None, START)
    assert report['risk_flags'] == [10, 13]
    assert report['risk_counts'] == {'risk': 2, 'blocked': 1}
