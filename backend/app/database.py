from __future__ import annotations

import logging
from urllib.parse import quote_plus

from sqlalchemy import create_engine, text
from sqlalchemy.orm import DeclarativeBase, sessionmaker

from .config import settings

logger = logging.getLogger(__name__)


class Base(DeclarativeBase):
    pass


def _build_mysql_url() -> str:
    if settings.DATABASE_URL:
        return settings.DATABASE_URL
    pwd = quote_plus(settings.DB_PASSWORD) if settings.DB_PASSWORD else ""
    auth = f"{settings.DB_USER}:{pwd}" if pwd else settings.DB_USER
    return (
        f"mysql+pymysql://{auth}@{settings.DB_HOST}:{settings.DB_PORT}/{settings.DB_NAME}"
        f"?charset=utf8mb4"
    )


def _create_engine_with_fallback():
    mysql_url = _build_mysql_url()
    if mysql_url.startswith("sqlite"):
        eng = create_engine(
            mysql_url, connect_args={"check_same_thread": False}, pool_pre_ping=True
        )
        return eng, "sqlite"

    try:
        eng = create_engine(mysql_url, pool_pre_ping=True, connect_args={"connect_timeout": 2})
        with eng.connect() as conn:
            conn.execute(text("SELECT 1"))
        logger.info("Connected to MySQL database: %s", settings.DB_NAME)
        return eng, "mysql"
    except Exception as exc:
        if not settings.USE_SQLITE_FALLBACK:
            raise
        logger.warning(
            "MySQL unavailable (%s); falling back to persistent local SQLite at %s",
            exc,
            settings.SQLITE_PATH,
        )
        sqlite_url = f"sqlite:///{settings.SQLITE_PATH.as_posix()}"
        eng = create_engine(
            sqlite_url, connect_args={"check_same_thread": False}, pool_pre_ping=True
        )
        return eng, "sqlite"


engine, DB_BACKEND = _create_engine_with_fallback()
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


def init_db() -> None:
    from . import models  # noqa: F401

    Base.metadata.create_all(bind=engine)


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
