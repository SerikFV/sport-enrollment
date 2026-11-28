from datetime import timedelta
from hashlib import sha256
from math import ceil

from fastapi import HTTPException
from sqlalchemy import case, delete, or_
from sqlalchemy.dialects.postgresql import insert as postgres_insert
from sqlalchemy.dialects.sqlite import insert as sqlite_insert

from .models import AuthAttempt


def limit_attempt(db, scope, identity, current_time, *, limit):
    table = AuthAttempt.__table__
    insert = sqlite_insert if db.get_bind().dialect.name == "sqlite" else postgres_insert
    key = sha256(f"{scope}:{identity}".encode()).hexdigest()
    deadline = current_time + timedelta(minutes=1)
    stale = table.c.resets_at <= current_time
    statement = insert(table).values(key=key, resets_at=deadline, count=1)
    statement = statement.on_conflict_do_update(
        index_elements=[table.c.key],
        set_={
            "count": case((stale, 1), else_=table.c.count + 1),
            "resets_at": case((stale, deadline), else_=table.c.resets_at),
        },
        where=or_(stale, table.c.count < limit),
    ).returning(table.c.count)
    if db.scalar(statement) is None:
        row = db.get(AuthAttempt, key)
        seconds = max(1, ceil((row.resets_at - current_time).total_seconds()))
        db.commit()
        raise HTTPException(429, "Сұрау тым көп. Біраз күтіп, қайталап көріңіз.",
                            headers={"Retry-After": str(seconds)})


def client_identity(request):
    return request.client.host if request.client else "unknown"


def prune_attempts(db, current_time):
    db.execute(delete(AuthAttempt).where(AuthAttempt.resets_at < current_time - timedelta(days=1)))
