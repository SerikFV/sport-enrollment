import os
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import text

from app import models as m
from app.db import Session, engine
from app.main import app, passwords

from .helpers import PASSWORD


@pytest.fixture
def client():
    if os.environ.get("SPORT_TEST_DB") != "1":
        pytest.fail("Set SPORT_TEST_DB=1 only for a disposable migrated PostgreSQL database.")
    tables = [table for table in m.Base.metadata.sorted_tables if table.name != "roles"]
    with engine.begin() as connection:
        if engine.dialect.name == "sqlite" and Path(engine.url.database).name == "sport_test.db":
            for table in reversed(tables):
                connection.execute(table.delete())
        elif engine.dialect.name == "postgresql" and engine.url.database == "sport_test":
            table_names = ", ".join(table.name for table in tables)
            connection.execute(text(f"TRUNCATE {table_names} RESTART IDENTITY CASCADE"))
        else:
            pytest.fail("Integration tests require the dedicated sport_test database.")
    with Session.begin() as db:
        for role in ("admin", "coach", "other"):
            db.add(m.User(email=f"{role}@example.test", name=role, password=passwords.hash(PASSWORD),
                          role="coach" if role == "other" else role))
    with TestClient(app) as test:
        yield test
