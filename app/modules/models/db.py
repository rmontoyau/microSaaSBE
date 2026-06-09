"""
Engine, session factory and helpers.

Required environment variables:

    DB_HOST      - MySQL server hostname             (default: localhost)
    DB_PORT      - MySQL port                        (default: 3306)
    DB_NAME      - Database name                     (default: micro_saas)
    DB_USER      - Database user                     (default: root)
    DB_PASSWORD  - Database password                 (required)

You can also provide DATABASE_URL to override all variables above:

    DATABASE_URL=mysql+mysqlconnector://user:password@host:port/dbname
"""

import os
from contextlib import contextmanager
from typing import Generator
from urllib.parse import quote_plus
from dotenv import load_dotenv
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker

from .db_models import Base

load_dotenv()  # Load environment variables from .env
# ---------------------------------------------------------------------------
# Build DATABASE_URL from individual environment variables.
# If DATABASE_URL is already defined, use it directly.
# ---------------------------------------------------------------------------
def _build_database_url() -> str:
    if url := os.getenv("DATABASE_URL"):
        return url

    host     = os.getenv("DB_HOST",     "localhost")
    port     = os.getenv("DB_PORT",     "3306")
    name     = os.getenv("DB_NAME",     "micro_saas")
    user     = os.getenv("DB_USER",     "root")
    password = os.getenv("DB_PASSWORD", "")

    if not password:
        raise EnvironmentError(
            "Environment variable DB_PASSWORD is required and not set."
        )

    return (
        f"mysql+mysqlconnector://{quote_plus(user)}:{quote_plus(password)}"
        f"@{host}:{port}/{name}"
    )


DATABASE_URL: str = _build_database_url()

engine = create_engine(
    DATABASE_URL,
    echo=False,
    pool_pre_ping=True,   # verify the connection is alive before using it
    pool_recycle=3600,
)

SessionLocal = sessionmaker(bind=engine, expire_on_commit=False)


def init_db() -> None:
    """Create all database tables (idempotent)."""
    # Import models so Base.metadata registers them before
    # calling create_all.
    from . import db_models  # noqa: F401
    Base.metadata.create_all(bind=engine)


@contextmanager
def get_session() -> Generator[Session, None, None]:
    """Context manager that provides a session with automatic commit/rollback."""
    session: Session = SessionLocal()
    try:
        yield session
        session.commit()
    except Exception:
        session.rollback()
        raise
    finally:
        session.close()