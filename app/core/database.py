"""Database engine and sessions. SQLite locally; any SQLAlchemy URL (e.g. free Neon/Supabase Postgres) in production."""
from sqlmodel import Session, SQLModel, create_engine

from .config import settings

connect_args = {"check_same_thread": False} if settings.DATABASE_URL.startswith("sqlite") else {}
engine = create_engine(settings.DATABASE_URL, connect_args=connect_args)


def init_db() -> None:
    from .. import models  # noqa: F401  (registers the tables)
    SQLModel.metadata.create_all(engine)


def get_session() -> Session:
    return Session(engine, expire_on_commit=False)
