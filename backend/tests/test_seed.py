from sqlalchemy import delete, func, select

from app import models as m
from app.db import Session
from app.seed import seed


def test_seed_preserves_existing_demo_after_admin_email_changes(client, monkeypatch):
    monkeypatch.setenv("ENABLE_DEMO_SEED", "1")
    monkeypatch.setenv("DEMO_PASSWORD", "test-demo-password")

    with Session.begin() as db:
        db.execute(delete(m.User))

    seed()

    with Session.begin() as db:
        admin = db.scalar(select(m.User).where(m.User.role == "admin"))
        admin.email = "renamed-admin@example.test"
        original_hash = admin.password
        enrollment_id = db.scalar(select(m.Enrollment.id).limit(1))

    seed()

    with Session() as db:
        admin = db.scalar(select(m.User).where(m.User.role == "admin"))
        assert admin.email == "renamed-admin@example.test"
        assert admin.password == original_hash
        assert db.get(m.Enrollment, enrollment_id) is not None
        assert db.scalar(select(func.count()).select_from(m.User)) == 5
