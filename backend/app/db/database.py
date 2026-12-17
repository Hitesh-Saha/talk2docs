from collections.abc import Generator

from sqlalchemy import create_engine, text
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from app.core.config import settings

engine = create_engine(
    settings.DATABASE_URL,
    pool_pre_ping=True,
    echo=settings.DEBUG,
)

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


class Base(DeclarativeBase):
    """Base class for all SQLAlchemy ORM models."""


def get_db() -> Generator[Session, None, None]:
    """Yield a scoped SQLAlchemy session for FastAPI route dependencies."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def init_db() -> None:
    """Ensure all ORM tables and newer metric columns exist in PostgreSQL."""
    # Import ORM models so they register on Base.metadata before create_all.
    import app.models.orm  # noqa: F401

    Base.metadata.create_all(bind=engine)

    chat_metric_columns = (
        "ALTER TABLE chats ADD COLUMN IF NOT EXISTS prompt_tokens INTEGER",
        "ALTER TABLE chats ADD COLUMN IF NOT EXISTS completion_tokens INTEGER",
        "ALTER TABLE chats ADD COLUMN IF NOT EXISTS total_tokens INTEGER",
        "ALTER TABLE chats ADD COLUMN IF NOT EXISTS latency_ms INTEGER",
        "ALTER TABLE chats ADD COLUMN IF NOT EXISTS model VARCHAR",
        "ALTER TABLE chats ADD COLUMN IF NOT EXISTS provider VARCHAR",
    )
    with engine.begin() as conn:
        for ddl in chat_metric_columns:
            conn.execute(text(ddl))
