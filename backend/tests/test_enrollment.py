from concurrent.futures import ThreadPoolExecutor
from threading import Barrier

from fastapi.testclient import TestClient

from app.main import app

from .helpers import setup_group, sign_up


def test_concurrent_acceptance_never_overfills(client):
    admin, group_id, _ = setup_group(client)
    enrollment_ids = []
    for person in ("first", "second"):
        headers = sign_up(client, person)
        response = client.post("/api/enrollments", headers=headers, json={"group_id": group_id})
        assert response.status_code == 201, response.text
        enrollment_ids.append(response.json()["id"])
        assert client.post("/api/enrollments", headers=headers, json={"group_id": group_id}).status_code == 409
        assert len(client.get("/api/enrollments", headers=headers).json()) == 1
    barrier = Barrier(2, timeout=5)

    def accept(key):
        with TestClient(app) as worker:
            barrier.wait()
            return worker.patch(f"/api/enrollments/{key}", headers=admin, json={
                "status": "accepted", "reason": "Тексерілді",
            }).status_code

    with ThreadPoolExecutor(max_workers=2) as workers:
        assert sorted(workers.map(accept, enrollment_ids)) == [200, 409]
    group = client.get("/api/groups", headers=admin).json()[0]
    assert (group["occupied"], group["available"]) == (1, 0)
    third = sign_up(client, "third")
    assert client.post("/api/enrollments", headers=third, json={"group_id": group_id}).status_code == 409
    assert len(client.get("/api/notifications", headers=third).json()) == 1


def test_group_capacity_and_final_decisions(client):
    admin, group_id, payload = setup_group(client, capacity=2)
    students = [sign_up(client, person) for person in ("first", "second", "third")]
    entries = [client.post("/api/enrollments", headers=student, json={"group_id": group_id}) for student in students]
    assert all(entry.status_code == 201 for entry in entries)
    for entry, status in zip(entries, ("accepted", "accepted", "rejected"), strict=True):
        decision = {"status": status, "reason": "Оқу тесті"}
        route = f'/api/enrollments/{entry.json()["id"]}'
        assert client.patch(route, headers=admin, json=decision).status_code == 200
        assert client.patch(route, headers=admin, json=decision).status_code == 409
    assert client.put(f"/api/groups/{group_id}", headers=admin, json={**payload, "capacity": 1}).status_code == 409
    changed = client.put(f"/api/groups/{group_id}", headers=admin, json={**payload, "capacity": 3})
    assert changed.json()["available"] == 1
    assert "қабылданбады" in client.get("/api/notifications", headers=students[-1]).json()[0]["message"]

