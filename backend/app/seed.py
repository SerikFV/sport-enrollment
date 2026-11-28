import os
from datetime import date, time

from sqlalchemy import select, text

from . import models as m
from .db import Session
from .main import passwords


def seed():
    password = os.environ.get("DEMO_PASSWORD", "")
    if os.environ.get("ENABLE_DEMO_SEED") != "1" or len(password) < 12:
        raise SystemExit("Set ENABLE_DEMO_SEED=1 and DEMO_PASSWORD (12+ characters) in a test environment.")
    with Session.begin() as db:
        if db.get_bind().dialect.name == "postgresql":
            db.execute(text("SELECT pg_advisory_xact_lock(302012)"))
        # Demo records are initial data. Account identifiers can change in the profile.
        if db.scalar(select(m.User.id).limit(1)) is not None or db.scalar(select(m.Sport.id).limit(1)) is not None:
            return
        hashed = passwords.hash(password)
        admin = m.User(email="admin@example.test", name="Демо әкімші", password=hashed, role="admin")
        coach = m.User(email="coach@example.test", name="Демо жаттықтырушы", password=hashed, role="coach")
        students = [m.User(email=f"student{i}@example.test", name=f"Демо студент {i}", password=hashed,
                           role="student") for i in (1, 2, 3)]
        db.add_all([admin, coach, *students])
        db.flush()
        for index, (name, venue) in enumerate([("Волейбол", "А залы"), ("Баскетбол", "Б залы"),
                                              ("Үстел теннисі", "В залы")]):
            sport = m.Sport(name=name, description="Оқу демонстрациясына арналған спорт секциясы.")
            db.add(sport)
            db.flush()
            group = m.Group(name=f"{name} · А тобы", sport_id=sport.id, coach_id=coach.id,
                            capacity=12, occupied=int(index == 0))
            db.add(group)
            db.flush()
            slot = m.Schedule(group_id=group.id, weekday=index + 1,
                              starts=time(16), ends=time(17, 30), venue=venue)
            db.add(slot)
            if index < 2:
                entry = m.Enrollment(student_id=students[index].id, sport_id=sport.id, group_id=group.id,
                                     status="accepted" if index == 0 else "pending",
                                     reason="Демо өтініш бекітілді" if index == 0 else None)
                db.add(entry)
                if index == 0:
                    db.flush()
                    db.add(m.Attendance(enrollment_id=entry.id, schedule_id=slot.id,
                                        day=date(2026, 11, 23), present=True))
                    db.add(m.Notification(user_id=students[0].id, message="Волейбол өтініші қабылданды."))


if __name__ == "__main__":
    seed()
