from datetime import date

from .helpers import setup_group, sign_in, sign_up


def test_schedule_attendance_and_permissions(client):
    admin, group_id, group_payload = setup_group(client, capacity=2)
    student = sign_up(client, "student")
    other = sign_in(client, "other")
    coach = sign_in(client, "coach")
    assert client.post("/api/groups", headers=student, json=group_payload).status_code == 403
    assert client.get("/api/admin/dashboard", headers=coach).status_code == 403
    data = {"group_id": group_id, "weekday": 1, "starts": "16:00", "ends": "17:00", "venue": "А залы"}
    response = client.post("/api/schedules", headers=admin, json=data)
    assert response.status_code == 201, response.text
    schedule_id = response.json()["id"]
    assert client.post("/api/schedules", headers=admin, json=data).status_code == 409
    assert client.post("/api/schedules", headers=admin, json={**data, "ends": "15:00"}).status_code == 422
    response = client.post("/api/enrollments", headers=student, json={"group_id": group_id})
    entry = response.json()["id"]
    decision = {"status": "accepted", "reason": "Құжаттары тексерілді"}
    assert client.patch(f"/api/enrollments/{entry}", headers=student, json=decision).status_code == 403
    assert client.patch(f"/api/enrollments/{entry}", headers=admin, json=decision).status_code == 200
    assert client.get("/api/schedules?mine=true", headers=student).json()[0]["id"] == schedule_id
    assert client.get("/api/groups", headers=other).json() == []
    data = {"enrollment_id": entry, "schedule_id": schedule_id, "day": date(2026, 11, 23).isoformat(),
            "present": True}
    assert client.put("/api/attendance", headers=other, json=data).status_code == 403
    assert client.put("/api/attendance", headers=coach, json={**data, "day": "2026-11-24"}).status_code == 422
    assert client.put("/api/attendance", headers=coach, json=data).status_code == 200
    assert client.get("/api/attendance/stats", headers=student).json() == {
        "present": 1, "absent": 0, "percentage": 100.0,
    }
    stranger = sign_up(client, "stranger")
    assert client.get("/api/attendance", headers=stranger).json() == []
    assert client.get("/api/enrollments", headers=stranger).json() == []
    assert client.get("/api/notifications", headers=stranger).json() == []


def test_schedule_venue_conflict_and_sport_edits(client):
    admin, group_id, payload = setup_group(client)
    coach = sign_in(client, "coach")
    sport_id = payload["sport_id"]
    sport = {"name": "Жаңа атау", "description": "Демо өзгеріс"}
    assert client.put(f"/api/sports/{sport_id}", headers=coach, json=sport).status_code == 403
    assert client.put(f"/api/sports/{sport_id}", headers=admin, json=sport).json()["name"] == sport["name"]
    other_coach = next(item["id"] for item in client.get("/api/coaches", headers=admin).json() if item["name"] == "other")
    other_group = client.post("/api/groups", headers=admin, json={**payload, "coach_id": other_coach}).json()["id"]
    slot = {"group_id": group_id, "weekday": 1, "starts": "16:00", "ends": "17:00", "venue": "ҚАЗАҚ ЗАЛЫ"}
    saved = client.post("/api/schedules", headers=admin, json=slot)
    assert saved.status_code == 201
    conflict = {**slot, "group_id": other_group, "venue": "қазақ залы"}
    assert client.post("/api/schedules", headers=admin, json=conflict).status_code == 409
    route = f'/api/schedules/{saved.json()["id"]}'
    assert client.put(route, headers=coach, json=slot).status_code == 403
    assert client.put(route, headers=admin, json={**slot, "starts": "15:00"}).status_code == 200
