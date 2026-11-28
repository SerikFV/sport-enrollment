from datetime import timedelta

from app import models as m
from app.db import Session
from app.main import hash_token, now, passwords

from .helpers import PASSWORD, sign_in, sign_up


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


def test_coach_provisioning_and_self_service_profile(client):
    admin = sign_in(client, "admin")
    student = sign_up(client, "student")
    coach = {"name": "New Coach", "email": "new-coach@example.test", "username": "New.Coach", "password": "compatibility-demo"}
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

    session = login_with(" NEW.COACH ", "compatibility-demo")
    assert session.status_code == 200
    headers = {"Authorization": "Bearer " + session.json()["token"]}
    profile = {"name": "Updated Coach", "username": "coach.updated", "email": "updated@example.test"}
    assert client.put("/api/auth/me", headers=headers, json={
        **profile, "current_password": "wrong",
    }).status_code == 400
    assert client.put("/api/auth/me", headers=headers, json={
        **profile, "current_password": "compatibility-demo", "role": "admin",
    }).status_code == 422
    updated = client.put("/api/auth/me", headers=headers, json={**profile, "current_password": "compatibility-demo"})
    assert updated.status_code == 200 and updated.json()["name"] == profile["name"]
    assert login_with("new.coach", "compatibility-demo").status_code == 401
    old_session = login_with("updated@example.test", "compatibility-demo")
    assert old_session.status_code == 200
    change = client.put("/api/auth/me/password", headers=headers, json={
        "current_password": "compatibility-demo", "new_password": " new secret ",
    })
    assert change.status_code == 204
    assert client.get("/api/auth/me", headers=headers).status_code == 200
    assert client.get("/api/auth/me", headers={
        "Authorization": "Bearer " + old_session.json()["token"],
    }).status_code == 401
    assert login_with("coach.updated", "compatibility-demo").status_code == 401
    assert login_with("coach.updated", " new secret ").status_code == 200
    assert client.get("/api/auth/me", headers=student).json()["role"] == "student"


def test_student_registration_requires_twelve_characters(client):
    payload = {"name": "Student", "email": "short-pass@example.test", "username": "оқушы", "password": "compatibility-demo"}
    assert client.post("/api/auth/register", json={**payload, "password": "12345678901"}).status_code == 422
    assert client.post("/api/auth/register", json=payload).status_code == 201
    assert client.post("/api/auth/login", json={"identifier": "ОҚУШЫ", "password": "compatibility-demo"}).status_code == 200


def test_legacy_password_and_session_expiry(client):
    with Session.begin() as db:
        db.add(m.User(name="Legacy", username="legacy", email="legacy@example.test",
                      password=passwords.hash("1234"), role="student"))
    response = client.post("/api/auth/login", json={"identifier": "legacy", "password": "1234"})
    assert response.status_code == 200
    token = response.json()["token"]
    headers = {"Authorization": "Bearer " + token}
    with Session.begin() as db:
        session = db.get(m.Login, hash_token(token))
        remaining = session.expires - now()
        assert 7 * 3600 + 3595 <= remaining.total_seconds() <= 8 * 3600
        session.expires = now()
    assert client.get("/api/auth/me", headers=headers).status_code == 401
    assert client.put("/api/auth/me/password", headers=headers, json={
        "current_password": "1234", "new_password": "migration-password",
    }).status_code == 401
    response = client.post("/api/auth/login", json={"identifier": "legacy", "password": "1234"})
    headers = {"Authorization": "Bearer " + response.json()["token"]}
    assert client.put("/api/auth/me/password", headers=headers, json={
        "current_password": "1234", "new_password": "too short",
    }).status_code == 422
    assert client.put("/api/auth/me/password", headers=headers, json={
        "current_password": "1234", "new_password": "migration-password",
    }).status_code == 204


def test_login_limit_combines_login_and_email(client, monkeypatch):
    with Session.begin() as db:
        db.add(m.User(name="Limited", username="limited", email="limited@example.test",
                      password=passwords.hash(PASSWORD), role="student"))
    instant = now()
    monkeypatch.setattr("app.main.now", lambda: instant)
    for attempt in range(8):
        identifier = "limited" if attempt % 2 else "limited@example.test"
        response = client.post("/api/auth/login", json={"identifier": identifier, "password": "wrong"})
        assert response.status_code == 401
    response = client.post("/api/auth/login", json={"identifier": "limited", "password": PASSWORD})
    assert response.status_code == 429 and response.headers["retry-after"] == "60"
    monkeypatch.setattr("app.main.now", lambda: instant + timedelta(seconds=60))
    assert client.post("/api/auth/login", json={"identifier": "limited", "password": PASSWORD}).status_code == 200

