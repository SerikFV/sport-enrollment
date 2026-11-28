import os

from sqlalchemy import create_engine, event
from sqlalchemy.orm import DeclarativeBase, sessionmaker


class Base(DeclarativeBase):
    pass


engine = create_engine(
    os.getenv("DATABASE_URL", "postgresql+psycopg://sport@localhost/sport"),
    pool_pre_ping=True,
    hide_parameters=True,
)
if engine.dialect.name == "sqlite":
    @event.listens_for(engine, "connect")
    def configure_sqlite(connection, _):
        connection.isolation_level = None
        connection.execute("PRAGMA foreign_keys=ON")
        connection.execute("PRAGMA busy_timeout=15000")

    @event.listens_for(engine, "begin")
    def begin_sqlite(connection):
        # SQLite has no row or advisory locks. Serialize this local demo's transactions.
        connection.exec_driver_sql("BEGIN IMMEDIATE")


Session = sessionmaker(engine)


def database():
    with Session() as session:
        yield session
