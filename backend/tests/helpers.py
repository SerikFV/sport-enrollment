PASSWORD = "workflow-test-only"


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

