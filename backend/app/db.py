import os

from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, sessionmaker


class Base(DeclarativeBase):
    pass


engine = create_engine(os.getenv("DATABASE_URL", "postgresql+psycopg://sport@localhost/sport"), pool_pre_ping=True)
Session = sessionmaker(engine)


def database():
    with Session() as session:
        yield session
