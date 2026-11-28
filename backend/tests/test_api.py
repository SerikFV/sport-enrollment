import os
from concurrent.futures import ThreadPoolExecutor
from datetime import date
from threading import Barrier

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import text

from app import models as m
from app.db import Session, engine
from app.main import app, hash_token, passwords

PASSWORD = "workflow-test-only"


@pytest.fixture
def client():
    if os.environ.get("SPORT_TEST_DB") != "1":
        pytest.fail("Set SPORT_TEST_DB=1 only for a disposable migrated PostgreSQL database.")
    if engine.url.database != "sport_test":
        pytest.fail("Integration tests require the dedicated sport_test database.")
    tables = ", ".join(table.name for table in m.Base.metadata.sorted_tables if table.name != "roles")
    with engine.begin() as connection:
        connection.execute(text(f"TRUNCATE {tables} RESTART IDENTITY CASCADE"))
    with Session.begin() as db:
        for role in ("admin", "coach", "other"):
            db.add(m.User(email=f"{role}@example.test", name=role, password=passwords.hash(PASSWORD),
                          role="coach" if role == "other" else role))
    with TestClient(app) as test:
        yield test


def sign_in(client, person):
    response = client.post("/api/auth/login", json={"email": f"{person}@example.test", "password": PASSWORD})
    assert response.status_code == 200, response.text
    return {"Authorization": "Bearer " + response.json()["token"]}


def sign_up(client, person):
    response = client.post("/api/auth/register", json={
        "email": f"{person}@example.test", "password": PASSWORD, "name": person,
    })
    assert response.status_code == 201, response.text
    assert response.json()["role"] == "student"
    return sign_in(client, person)


def setup_group(client, capacity=1):
    admin = sign_in(client, "admin")
    coaches = client.get("/api/coaches", headers=admin).json()
    coach_id = next(row["id"] for row in coaches if row["name"] == "coach")
    sport = client.post("/api/sports", headers=admin, json={"name": "Волейбол", "description": "Демо"})
    assert sport.status_code == 201, sport.text
    payload = {"name": "А тобы", "sport_id": sport.json()["id"], "coach_id": coach_id, "capacity": capacity}
    group = client.post("/api/groups", headers=admin, json=payload)
    assert group.status_code == 201, group.text
    return admin, group.json()["id"], payload


def test_registration_auth_and_invalidation(client):
    assert client.get("/api/health").json() == {"status": "ok"}
    assert client.get("/api/groups").status_code == 401
    assert client.get("/openapi.json").status_code == 200
    invalid = client.post("/api/auth/register", json={
        "email": "bad", "password": "short", "name": "", "role": "admin",
    })
    assert invalid.status_code == 422
    assert all("input" not in issue for issue in invalid.json()["detail"])
    student = sign_up(client, "student")
    assert client.post("/api/auth/login", json={
        "email": "student@example.test", "password": "incorrect-password",
    }).status_code == 401
    token = student["Authorization"].split()[1]
    with Session() as db:
        assert db.get(m.Login, token) is None
        assert db.get(m.Login, hash_token(token)) is not None
    assert client.get("/api/auth/me", headers=student).json()["role"] == "student"
    assert client.post("/api/auth/logout", headers=student).status_code == 204
    assert client.get("/api/auth/me", headers=student).status_code == 401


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


def test_coach_provisioning_and_self_service_profile(client):
    admin = sign_in(client, "admin")
    student = sign_up(client, "student")
    coach = {"name": "New Coach", "email": "new-coach@example.test", "username": "New.Coach", "password": "1234"}
    assert client.post("/api/coaches", headers=student, json=coach).status_code == 403
    assert client.post("/api/coaches", headers=admin, json={**coach, "password": "123"}).status_code == 422
    created = client.post("/api/coaches", headers=admin, json=coach)
    assert created.status_code == 201, created.text
    assert created.json()["role"] == "coach"
    assert created.json()["username"] == "new.coach"
    assert "password" not in created.json()
    assert client.post("/api/coaches", headers=admin, json={
        **coach, "email": "other-coach@example.test",
    }).status_code == 409

    def login_with(identifier, password):
        return client.post("/api/auth/login", json={"identifier": identifier, "password": password})

    session = login_with(" NEW.COACH ", "1234")
    assert session.status_code == 200
    headers = {"Authorization": "Bearer " + session.json()["token"]}
    profile = {"name": "Updated Coach", "username": "coach.updated", "email": "updated@example.test"}
    assert client.put("/api/auth/me", headers=headers, json={
        **profile, "current_password": "wrong",
    }).status_code == 400
    assert client.put("/api/auth/me", headers=headers, json={
        **profile, "current_password": "1234", "role": "admin",
    }).status_code == 422
    updated = client.put("/api/auth/me", headers=headers, json={**profile, "current_password": "1234"})
    assert updated.status_code == 200 and updated.json()["name"] == profile["name"]
    assert login_with("new.coach", "1234").status_code == 401
    old_session = login_with("updated@example.test", "1234")
    assert old_session.status_code == 200
    change = client.put("/api/auth/me/password", headers=headers, json={
        "current_password": "1234", "new_password": " a  ",
    })
    assert change.status_code == 204
    assert client.get("/api/auth/me", headers=headers).status_code == 200
    assert client.get("/api/auth/me", headers={
        "Authorization": "Bearer " + old_session.json()["token"],
    }).status_code == 401
    assert login_with("coach.updated", "1234").status_code == 401
    assert login_with("coach.updated", " a  ").status_code == 200
    assert client.get("/api/auth/me", headers=student).json()["role"] == "student"


def test_student_registration_accepts_four_characters(client):
    payload = {"name": "Student", "email": "short-pass@example.test", "username": "оқушы", "password": "1234"}
    assert client.post("/api/auth/register", json={**payload, "password": "123"}).status_code == 422
    assert client.post("/api/auth/register", json=payload).status_code == 201
    assert client.post("/api/auth/login", json={"identifier": "ОҚУШЫ", "password": "1234"}).status_code == 200
