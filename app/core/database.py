"""Database engine and sessions. SQLite locally; any SQLAlchemy URL (e.g. free Neon/Supabase Postgres) in production."""
from sqlmodel import Session, SQLModel, create_engine

from .config import settings

def _url(raw: str) -> str:
    """Neon/Render/Heroku hand out postgres:// or postgresql:// URLs; SQLAlchemy needs the psycopg 3 driver named."""
    for prefix in ("postgres://", "postgresql://"):
        if raw.startswith(prefix):
            return "postgresql+psycopg://" + raw[len(prefix):]
    return raw


URL = _url(settings.DATABASE_URL)
if URL.startswith("sqlite"):
    engine = create_engine(URL, connect_args={"check_same_thread": False})
else:
    # free Postgres tiers close idle connections: test each one before use instead of failing a request
    engine = create_engine(URL, pool_pre_ping=True, pool_recycle=300)


def init_db() -> None:
    from .. import models  # noqa: F401  (registers the tables)
    SQLModel.metadata.create_all(engine)


def get_session() -> Session:
    return Session(engine, expire_on_commit=False)
