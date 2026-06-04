"""
Engine, session factory and helpers.

Variables de entorno requeridas:

    DB_HOST      – hostname del servidor MySQL       (default: localhost)
    DB_PORT      – puerto                            (default: 3306)
    DB_NAME      – nombre de la base de datos        (default: micro_saas)
    DB_USER      – usuario                           (default: root)
    DB_PASSWORD  – contraseña                        (requerida)

También se puede pasar DATABASE_URL completa para sobreescribir todo lo anterior:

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

load_dotenv()  # Carga variables de entorno desde .env
# ---------------------------------------------------------------------------
# Construcción de la URL a partir de variables de entorno individuales.
# Si DATABASE_URL ya está definida se usa directamente.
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
            "La variable de entorno DB_PASSWORD es requerida y no está definida."
        )

    return (
        f"mysql+mysqlconnector://{quote_plus(user)}:{quote_plus(password)}"
        f"@{host}:{port}/{name}"
    )


DATABASE_URL: str = _build_database_url()

engine = create_engine(
    DATABASE_URL,
    echo=False,
    pool_pre_ping=True,   # verifica que la conexión sigue viva antes de usarla
    pool_recycle=3600,
)

SessionLocal = sessionmaker(bind=engine, expire_on_commit=False)


def init_db() -> None:
    """Crea todas las tablas en la base de datos (idempotente)."""
    # Importa los modelos para que Base.metadata los registre antes de
    # llamar a create_all.
    from . import db_models  # noqa: F401
    Base.metadata.create_all(bind=engine)


@contextmanager
def get_session() -> Generator[Session, None, None]:
    """Context manager que entrega una sesión con commit / rollback automático."""
    session: Session = SessionLocal()
    try:
        yield session
        session.commit()
    except Exception:
        session.rollback()
        raise
    finally:
        session.close()